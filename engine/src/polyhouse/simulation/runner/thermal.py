"""Isolated steady thermal runs driven by a validated radiation archive."""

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
from polyhouse.core.models.light import Light
from polyhouse.core.models.thermal import Thermal
from polyhouse.postprocessing.field_analysis.temperature import hotspots
from polyhouse.simulation.runner.light import _hashes, validate_light
from polyhouse.storage.runs import create_run, load_case, write_json

Fields = dict[str, NDArray[Any]]
Solve = Callable[[Path, Thermal, float, list[dict[str, float]]], Fields]


def _metrics(run: Path, fields: Fields) -> dict[str, float | int]:
    mesh = meshio.read(run / "mesh/mesh.vtu")
    tet = mesh.cells_dict["tetra"]
    with np.load(run / "inputs/light.npz", allow_pickle=False) as source:
        volume = source["volume_m3"]
    if not np.allclose(fields["air_node_k"][tet].mean(axis=1), fields["air_k"], rtol=0, atol=1e-10):
        raise ValueError("cell and nodal temperature mismatch")
    return hotspots(fields["air_k"], volume, mesh.points[tet].mean(axis=1))


def _check(run: Path, report: dict[str, Any], fields: Fields) -> None:
    validate_document(report, "results")
    cfg = Thermal.model_validate_json((run / "inputs/thermal.json").read_bytes())
    if report["hotspot"] != _metrics(run, fields):
        raise ValueError("hotspot mismatch")
    if set(fields) != set(report["fields"]) or any(
        not np.isfinite(v).all() or (k.endswith("_k") and np.any(v <= 0)) for k, v in fields.items()
    ):
        raise ValueError("invalid thermal fields")
    b = report["balance"]
    with np.load(run / "inputs/light.npz", allow_pickle=False) as f:
        power = float(f["surface_flux_w_m2"] @ f["area_m2"] + f["source_w_m3"] @ f["volume_m3"])
        count = len(f["area_m2"])
        if not np.array_equal(
            np.sort(np.r_[fields["face_index"], fields["vent_index"]]), np.arange(count)
        ):
            raise ValueError("thermal boundary coverage mismatch")
        mesh = meshio.read(run / "mesh/mesh.vtu")
        tri = mesh.cells_dict["triangle"][f["triangle_index"]]
        groups = json.loads((run / "mesh/groups.json").read_bytes())
        region = f["face_region"]
        vent_ids = [
            v["physical_id"]
            for k, v in groups.items()
            if k.startswith("vent_") and not k.endswith("_closed")
        ]
        openings = np.isin(region, vent_ids)
        soil = region == groups["ground"]["physical_id"]
        wall = ~(openings | soil)
        area = f["area_m2"]
        light = Light.model_validate_json((run / "inputs/solver_config.json").read_bytes())
        leaf = (f["cell_region"] != groups["air_domain"]["physical_id"]) & (light.crop.lai > 0)
        if not (
            np.array_equal(fields["leaf_index"], np.flatnonzero(leaf))
            and report["timestamp"] == light.timestamp
            and np.array_equal(fields["vent_index"], np.flatnonzero(openings))
            and np.array_equal(fields["cover_index"], np.flatnonzero(wall))
            and np.array_equal(
                fields["face_index"], np.r_[np.flatnonzero(soil), np.flatnonzero(wall)]
            )
        ):
            raise ValueError("thermal patch mismatch")
    for loc, values in [
        ("face_index", "inner_face_k"),
        ("cover_index", "outer_cover_k"),
        ("leaf_index", "leaf_k"),
        ("vent_index", "outward_kg_s"),
    ]:
        if fields[loc].shape != fields[values].shape:
            raise ValueError("thermal field mapping mismatch")
    flow = fields["outward_kg_s"]
    t = fields["air_node_k"][tri[fields["vent_index"]]].mean(axis=1)
    vent = cfg.cp_j_kg_k * float(np.maximum(flow, 0) @ (t - cfg.outside_k))
    losses = [
        b[k] for k in ("soil_w", "outside_convection_w", "sky_w", "surroundings_w", "ventilation_w")
    ]
    limit = max(cfg.power_absolute_w, cfg.power_relative * (power + sum(map(abs, losses))))
    # Rebuild external losses directly from face temperatures and fourth powers.
    points = mesh.points[tri[wall]]
    cross = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    sky_view = (1 + np.abs(cross[:, 2]) / np.linalg.norm(cross, axis=1)) / 2
    outer = fields["outer_cover_k"]
    emissive = cfg.emissivity * cfg.sigma_w_m2_k4 * area[wall]
    recovered = [
        area[soil]
        @ (fields["inner_face_k"][: soil.sum()] - cfg.soil_k)
        / cfg.soil_resistance_m2_k_w,
        cfg.outside_w_m2_k * (area[wall] @ (outer - cfg.outside_k)),
        (emissive * sky_view) @ (outer**4 - cfg.sky_k**4),
        (emissive * (1 - sky_view)) @ (outer**4 - cfg.outside_k**4),
        vent,
    ]
    if (
        max(
            abs(b["solar_w"] - power),
            float(np.max(np.abs(np.subtract(recovered, losses)))),
            abs(power - sum(recovered)),
            abs(power - sum(losses)),
            abs(b["residual_w"]),
            abs(b["max_equation_w"]),
        )
        > limit
        or max(
            abs(float(flow.sum())),
            b["mass_defect_kg_s"],
            abs(float(np.maximum(flow, 0).sum()) - b["exchange_kg_s"]),
        )
        > cfg.mass_limit_kg_s
        or b["change_k"] > cfg.temperature_limit_k
    ):
        raise ValueError("thermal conservation or convergence failure")


def validate_thermal(run: Path) -> dict[str, Any]:
    """Verify thermal hashes, identity, energy in W, flow in kg/s and hotspots in K. Raise on mismatch."""
    m = json.loads((run / "manifest.json").read_bytes())
    validate_document(m, "run_manifest")
    if m["kind"] != "thermal" or m["status"] != "completed" or _hashes(run) != m["sha256"]:
        raise ValueError("incomplete or changed thermal archive")
    r: dict[str, Any] = json.loads((run / "summary.json").read_bytes())
    parent = json.loads((run / "inputs/light_manifest.json").read_bytes())
    validate_document(parent, "run_manifest")
    if parent["kind"] != "light" or parent["status"] != "completed":
        raise ValueError("invalid source manifest")
    for key in (
        "inputs/case.json",
        "inputs/solver_config.json",
        "mesh/mesh.vtu",
        "mesh/groups.json",
        "fields/light.npz",
    ):
        local = "inputs/light.npz" if key == "fields/light.npz" else key
        if parent["sha256"][key] != m["sha256"][local]:
            raise ValueError("thermal input differs from archived light run")
    validate_document(json.loads((run / "mesh/metadata.json").read_bytes()), "mesh")
    if not (
        m["run_id"] == run.name == r["run_id"]
        and parent["run_id"] == r["light_run"]
        and m["case_id"]
        == r["case_id"]
        == parent["case_id"]
        == load_case(run / "inputs/case.json").case_id
    ):
        raise ValueError("thermal identity mismatch")
    with np.load(run / "fields/thermal.npz", allow_pickle=False) as f:
        _check(run, r, dict(f))
    return r


def simulate(light_run: Path, config: Path, root: Path, solver: Solve) -> Path:
    """Archive a steady solve using matched light inputs in SI. Raise and preserve failures."""
    src = validate_light(light_run)
    raw = config.read_bytes()
    cfg = Thermal.model_validate_json(raw)
    parent = json.loads((light_run / "manifest.json").read_bytes())
    run = create_run(root)
    for name in ("fields", "logs", "solver_workspace", "diagnostics", "visualizations"):
        (run / name).mkdir()
    m: dict[str, Any] = {
        "schema_version": "1.0.0-thermal",
        "kind": "thermal",
        "run_id": run.name,
        "status": "running",
        "case_id": src["case_id"],
        "profile": parent["profile"],
        "created_at_utc": datetime.now(UTC).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "dependencies": {k: version(k) for k in ("scipy", "meshio", "numpy", "pydantic")},
        },
    }
    validate_document(m, "run_manifest")
    write_json(run / "manifest.json", m)
    start = time.perf_counter()
    try:
        for folder in ("mesh", "inputs"):
            shutil.copytree(light_run / folder, run / folder)
        shutil.copyfile(light_run / "manifest.json", run / "inputs/light_manifest.json")
        shutil.copyfile(light_run / "fields/light.npz", run / "inputs/light.npz")
        (run / "inputs/thermal.json").write_bytes(raw)
        case = load_case(run / "inputs/case.json")
        light = Light.model_validate_json((run / "inputs/solver_config.json").read_bytes())
        lad = light.crop.lai / case.canopy.canopy_height_m if case.canopy else 0.0
        history: list[dict[str, float]] = []
        try:
            fields = solver(run, cfg, lad, history)
        finally:
            if history:
                with (run / "diagnostics/energy_balance.csv").open("w", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(history[0]))
                    writer.writeheader()
                    writer.writerows(history)
        units = {
            k: "K" if k.endswith("_k") else "kg/s" if k == "outward_kg_s" else "1" for k in fields
        }
        report = {
            "schema_version": m["schema_version"],
            "case_id": m["case_id"],
            "run_id": run.name,
            "timestamp": src["timestamp"],
            "light_run": light_run.name,
            "fields": units,
            "hotspot": _metrics(run, fields),
            "balance": history[-1],
        }
        _check(run, report, fields)
        write_json(run / "summary.json", report)
        np.savez_compressed(run / "fields/thermal.npz", allow_pickle=False, **fields)
        mesh = meshio.read(run / "mesh/mesh.vtu")
        meshio.write_points_cells(
            run / "fields/temperature.vtu",
            mesh.points,
            {"tetra": mesh.cells_dict["tetra"]},
            point_data={"air_node_k": fields["air_node_k"]},
            cell_data={"air_k": [fields["air_k"]]},
        )
        m.update(status="completed", sha256=_hashes(run))
    except Exception as exc:
        m.update(status="failed", error=str(exc))
        raise
    finally:
        m["runtime_s"] = time.perf_counter() - start
        (run / "logs/thermal.log").write_text(
            f"{m['status']} {m['runtime_s']} s {m.get('error', '')}\n"
        )
        validate_document(m, "run_manifest")
        write_json(run / "manifest.json", m)
    return run
