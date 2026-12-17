"""Isolated one-way moisture verification from validated dry archives."""

import csv
import json
import platform
import shutil
import time
from collections.abc import Callable
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import meshio
import numpy as np
from numpy.typing import NDArray

from polyhouse.core.models.contracts import validate_document
from polyhouse.core.models.humidity import Humidity
from polyhouse.core.models.light import Light
from polyhouse.core.models.thermal import Thermal
from polyhouse.physics.humidity.psychrometrics import (
    latent_heat,
    relative_humidity,
    saturation_pa,
    specific_humidity,
    vapor_pa,
)
from polyhouse.simulation.runner.airflow import validate_airflow
from polyhouse.simulation.runner.light import _hashes
from polyhouse.simulation.runner.thermal import validate_thermal
from polyhouse.storage.runs import create_run, write_json

Fields = dict[str, NDArray[Any]]
Solver = Callable[[Path, Humidity, list[dict[str, float]]], Fields]


def _check(run: Path, f: Fields, b: dict[str, float], c: Humidity) -> dict[str, float]:
    inp = run / "inputs"
    t = Thermal.model_validate_json((inp / "thermal.json").read_bytes())
    p = Light.model_validate_json((inp / "solver_config.json").read_bytes()).site.pressure_pa
    m = meshio.read(run / "mesh/mesh.vtu")
    if any(not np.isfinite(v).all() or np.any(v < 0) for v in f.values()):
        raise ValueError("invalid humidity fields")
    q = f["node_q_kg_kg"]
    with np.load(inp / "light.npz") as light, np.load(inp / "thermal.npz") as thermal:
        vol = light["volume_m3"]
        tri = m.cells_dict["triangle"][light["triangle_index"][thermal["vent_index"]]]
        flow = thermal["outward_kg_s"]
        face = thermal["face_index"]
        leaf = thermal["leaf_index"]
        partial = vapor_pa(f["q_kg_kg"], p)
        rh = relative_humidity(thermal["air_k"], f["q_kg_kg"], p)
        if not (
            np.array_equal(rh, f["rh"])
            and q.shape == (len(m.points),)
            and np.all(relative_humidity(thermal["air_node_k"], q, p) <= 1)
            and np.array_equal(partial, f["vapor_pa"])
            and np.array_equal(saturation_pa(thermal["air_k"]) - partial, f["vpd_pa"])
            and f["evaporation_kg_s"].shape == f["condensation_kg_s"].shape == face.shape
            and f["transpiration_kg_s"].shape == leaf.shape
            and np.array_equal(
                f["latent_leaf_w"], f["transpiration_kg_s"] * latent_heat(thermal["air_k"][leaf])
            )
            and np.array_equal(f["q_kg_kg"], q[m.cells_dict["tetra"]].mean(axis=1))
            and all(np.array_equal(f[k], thermal[k]) for k in ("face_index", "leaf_index"))
        ):
            raise ValueError("invalid cell, surface or humidity mapping")
    inlet = float(specific_humidity(c.outdoor_rh * saturation_pa(t.outside_k), p)) * float(
        np.maximum(-flow, 0).sum()
    )
    outlet = float(np.maximum(flow, 0) @ q[tri].mean(axis=1))
    rates = {"inlet_kg_s": inlet, "outlet_kg_s": outlet}
    for name in ("transpiration_kg_s", "evaporation_kg_s", "condensation_kg_s"):
        rates[name] = float(f[name].sum())
    error = (
        inlet
        + rates["evaporation_kg_s"]
        + rates["transpiration_kg_s"]
        - rates["condensation_kg_s"]
        - outlet
    )
    if (
        max(
            abs(error),
            abs(b["residual_kg_s"]),
            abs(b["max_nodal_kg_s"]),
            *(abs(v - b[k]) for k, v in rates.items()),
        )
        > c.mass_limit_kg_s
    ):
        raise ValueError("water balance mismatch")
    return {
        "min": float(np.min(rh)),
        "mean": float(np.average(rh, weights=vol)),
        "max": float(np.max(rh)),
    }


def validate_humidity(run: Path) -> dict[str, Any]:
    """Check archive identity, RH and integrated water rates in kg/s. Raise on mismatch."""
    manifest = json.loads((run / "manifest.json").read_bytes())
    validate_document(manifest, "run_manifest")
    if (
        manifest["kind"] != "humidity"
        or manifest["status"] != "completed"
        or manifest["sha256"] != _hashes(run)
    ):
        raise ValueError("invalid humidity archive")
    report: dict[str, Any] = json.loads((run / "summary.json").read_bytes())
    validate_document(report, "results")
    c = Humidity.model_validate_json((run / "inputs/humidity.json").read_bytes())
    validate_document(json.loads((run / "mesh/metadata.json").read_bytes()), "mesh")
    for kind, status in (("thermal", "completed"), ("airflow", "converged")):
        parent = json.loads((run / f"inputs/{kind}_manifest.json").read_bytes())
        validate_document(parent, "run_manifest")
        if (
            parent["kind"] != kind
            or parent["status"] != status
            or parent["run_id"] != report[kind + "_run"]
            or parent["case_id"] != report["case_id"]
            or parent["sha256"][f"fields/{kind}.npz"] != manifest["sha256"][f"inputs/{kind}.npz"]
            or parent["sha256"]["inputs/case.json"] != manifest["sha256"]["inputs/case.json"]
        ):
            raise ValueError("humidity parent mismatch")
        if kind == "thermal" and any(
            parent["sha256"][key] != manifest["sha256"][key]
            for key in (
                "mesh/mesh.vtu",
                "inputs/light.npz",
                "inputs/thermal.json",
                "inputs/solver_config.json",
            )
        ):
            raise ValueError("thermal handoff mismatch")
    light = Light.model_validate_json((run / "inputs/solver_config.json").read_bytes())
    if (
        report["timestamp"] != light.timestamp
        or manifest["run_id"] != run.name
        or report["run_id"] != run.name
        or report["case_id"] != manifest["case_id"]
    ):
        raise ValueError("humidity identity mismatch")
    with np.load(run / "fields/humidity.npz", allow_pickle=False) as f:
        if report["rh"] != _check(run, dict(f), report["balance"], c):
            raise ValueError("RH mismatch")
    return report


def simulate(thermal: Path, flow: Path, config: Path, root: Path, solver: Solver) -> Path:
    """Execute a steady SI snapshot. Reject unverified or mismatched inputs and archive failures."""
    src = validate_thermal(thermal)
    if not validate_airflow(flow)["converged"] or any(
        (thermal / k).read_bytes() != (flow / k).read_bytes()
        for k in ("inputs/case.json", "mesh/mesh.vtu")
    ):
        raise ValueError("require converged same-case airflow on identical mesh")
    raw = config.read_bytes()
    cfg = Humidity.model_validate_json(raw)
    run = create_run(root)
    for name in ("fields", "logs", "diagnostics", "solver_workspace", "visualizations"):
        (run / name).mkdir()
    parent = json.loads((thermal / "manifest.json").read_bytes())
    manifest: dict[str, Any] = {
        "kind": "humidity",
        "schema_version": "1.0.0-humidity",
        "run_id": run.name,
        "case_id": src["case_id"],
        "profile": parent["profile"],
        "status": "running",
        "created_at_utc": datetime.now(UTC).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "dependencies": {k: version(k) for k in ("scipy", "numpy", "pydantic", "meshio")},
        },
    }
    validate_document(manifest, "run_manifest")
    write_json(run / "manifest.json", manifest)
    start = time.perf_counter()
    history: list[dict[str, float]] = []
    try:
        for name in ("inputs", "mesh"):
            shutil.copytree(thermal / name, run / name)
        for key, path in (("thermal", thermal), ("airflow", flow)):
            shutil.copyfile(path / "manifest.json", run / f"inputs/{key}_manifest.json")
            shutil.copyfile(path / f"fields/{key}.npz", run / f"inputs/{key}.npz")
        (run / "inputs/humidity.json").write_bytes(raw)
        try:
            fields = solver(run, cfg, history)
        finally:
            if history:
                with (run / "diagnostics/moisture_balance.csv").open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(history[0]))
                    writer.writeheader()
                    writer.writerows(history)
        units = {
            k: "kg/s"
            if k.endswith("_kg_s")
            else "Pa"
            if k.endswith("_pa")
            else "W"
            if k.endswith("_w")
            else "kg/kg"
            if k.endswith("_kg_kg")
            else "1"
            for k in fields
        }
        report = {
            "schema_version": manifest["schema_version"],
            "case_id": src["case_id"],
            "run_id": run.name,
            "thermal_run": thermal.name,
            "airflow_run": flow.name,
            "timestamp": src["timestamp"],
            "fields": units,
            "balance": history[-1],
            "rh": _check(run, fields, history[-1], cfg),
        }
        validate_document(report, "results")
        write_json(run / "summary.json", report)
        np.savez_compressed(run / "fields/humidity.npz", allow_pickle=False, **fields)
        manifest.update(status="completed", sha256=_hashes(run))
    except Exception as exc:
        manifest.update(status="failed", error=str(exc))
        raise
    finally:
        manifest["runtime_s"] = time.perf_counter() - start
        (run / "logs/humidity.log").write_text(
            f"{manifest['status']} {manifest.get('error', '')}\n"
        )
        validate_document(manifest, "run_manifest")
        write_json(run / "manifest.json", manifest)
    return run
