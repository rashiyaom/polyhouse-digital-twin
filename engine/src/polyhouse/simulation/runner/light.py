"""Independent V0.3 light runs and offline SI source checks. No airflow or thermal solver."""

import csv
import json
import math
import platform
import shutil
import time
from collections.abc import Callable
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from typing import Any

import meshio
import numpy as np
from numpy.typing import NDArray

from polyhouse.core.models.contracts import validate_document
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.core.models.light import Light
from polyhouse.physics.radiation.solar_position import forcing
from polyhouse.storage.runs import create_run, load_case, run_case, validate_run, write_json

Fields = dict[str, NDArray[Any]]
Solve = Callable[[Path, GeometryCase, Light, dict[str, Any]], tuple[Fields, dict[str, Any]]]
Profile = Callable[[GeometryCase, Light], list[dict[str, Any]]]
_RES = Path(__file__).resolve().parents[2] / "resources"


def _hashes(run: Path) -> dict[str, str]:
    paths = [run / "summary.json"]
    for folder in ("inputs", "mesh", "fields", "diagnostics"):
        paths.extend(sorted(f for f in (run / folder).iterdir() if f.is_file()))
    return {str(f.relative_to(run)): sha256(f.read_bytes()).hexdigest() for f in paths}


def _describe(name: str) -> dict[str, str]:
    if name in ("area_m2", "face_region") or name.endswith("_flux_w_m2"):
        loc = "face_center"
    elif name.startswith(("plane_", "crop_", "top_", "ground_")):
        loc = "plane"
    elif name == "triangle_index":
        loc = "index"
    else:
        loc = "cell_center"
    units = {
        "area_m2": "m^2",
        "volume_m3": "m^3",
        "source_w_m3": "W/m^3",
        "plane_x_m": "m",
        "plane_y_m": "m",
    }
    unit = units.get(
        name,
        "W/m^2" if name.endswith("_w_m2") else "umol/m^2/s" if name.endswith("umol_m2_s") else "1",
    )
    return {"units": unit, "location": loc, "artifact_path": "fields/light.npz"}


def _check(run: Path, c: Light, f: Fields, report: dict[str, Any]) -> None:
    mesh = meshio.read(run / "mesh/mesh.vtu")
    groups = json.loads((run / "mesh/groups.json").read_text())
    ids = mesh.cell_data_dict["physical_id"]
    ext = [
        v["physical_id"]
        for k, v in groups.items()
        if v["dimension"] == 2 and not k.endswith("_interface")
    ]
    ind = np.flatnonzero(np.isin(ids["triangle"], ext))
    if not (
        np.array_equal(ind, f["triangle_index"])
        and np.array_equal(ids["triangle"][ind], f["face_region"])
        and np.array_equal(ids["tetra"], f["cell_region"])
    ):
        raise ValueError("mesh index mismatch")
    shapes = {
        "face_center": ind.shape,
        "index": ind.shape,
        "cell_center": ids["tetra"].shape,
        "plane": f["plane_x_m"].shape,
    }
    if report["fields"] != {k: _describe(k) for k in f}:
        raise ValueError("field inventory mismatch")
    for k, v in f.items():
        if v.shape != shapes[_describe(k)["location"]] or not np.isfinite(v).all() or np.any(v < 0):
            raise ValueError(f"invalid field {k}")
    for prefix in ("", "crop_", "top_", "ground_"):
        if not np.array_equal(
            f[prefix + "total_w_m2"], f[prefix + "direct_w_m2"] + f[prefix + "diffuse_w_m2"]
        ):
            raise ValueError("irradiance components do not add up")
    power = report["power_w"]
    s = c.sampling

    def check(actual: float, expected: float) -> None:
        if not math.isclose(
            actual, expected, rel_tol=s.balance_relative, abs_tol=s.balance_absolute_w
        ):
            raise ValueError(f"power mismatch {actual} vs {expected} W")

    surface = ("ground", "roof", "walls", "structure", "net")
    for key in surface:
        check(float(f[key + "_flux_w_m2"] @ f["area_m2"]), power[key])
    absorbed = math.fsum(power[k] for k in surface)
    check(float(f["surface_flux_w_m2"] @ f["area_m2"]), absorbed)
    check(float(f["source_w_m3"] @ f["volume_m3"]), power["canopy"])
    air = f["cell_region"] == groups["air_domain"]["physical_id"]
    if np.any(f["source_w_m3"][air]):
        raise ValueError("air cannot absorb shortwave in V0.3")
    for name, expected in report["row_absorbed_w"].items():
        mask = f["cell_region"] == groups[name]["physical_id"]
        check(float(f["source_w_m3"][mask] @ f["volume_m3"][mask]), expected)
    check(sum(report["row_absorbed_w"].values()), power["canopy"])
    outputs = absorbed + sum(
        power[k] for k in ("canopy", "escaped", "reflected", "unresolved_reflection")
    )
    check(power["incident"], outputs)
    check(power["incident"] - outputs, power["residual"])


def validate_light(run: Path) -> dict[str, Any]:
    """Verify archived SI evidence and recompute source integrals. Raise on mismatch or failure."""
    m = json.loads((run / "manifest.json").read_text())
    validate_document(m, "run_manifest")
    if m["kind"] != "light" or m["status"] != "completed" or _hashes(run) != m["sha256"]:
        raise ValueError("incomplete or changed light archive")
    g = load_case(run / "inputs/case.json")
    c = Light.model_validate_json((run / "inputs/solver_config.json").read_bytes())
    meta = json.loads((run / "mesh/metadata.json").read_text())
    validate_document(meta, "mesh")
    report: dict[str, Any] = json.loads((run / "summary.json").read_text())
    validate_document(report, "results")
    if not (
        m["case_id"] == g.case_id == meta["case_id"] == report["case_id"]
        and report["run_id"] == m["run_id"] == run.name
        and report["timestamp"] == c.timestamp
    ):
        raise ValueError("inconsistent identity or timestamp")
    with np.load(run / "fields/light.npz", allow_pickle=False) as z:
        _check(run, c, dict(z), report)
    return report


def simulate(
    case_path: Path,
    profile: str,
    config: Path,
    root: Path,
    solver: Solve,
    *,
    mesh_run: Path | None = None,
    hourly: Profile | None = None,
) -> Path:
    """Execute a shortwave snapshot with SI config. Preserve diagnostic evidence on failure."""
    raw = config.read_bytes()
    c = Light.model_validate_json(raw)
    if mesh_run is None:
        run = run_case(case_path, _RES / "profiles.json", profile, root, previews=False)
        original = run / "manifest.json"
    else:
        validate_run(mesh_run)
        original = mesh_run / "manifest.json"
        if (
            json.loads(original.read_text())["profile"] != profile
            or (mesh_run / "inputs/case.json").read_bytes() != case_path.read_bytes()
        ):
            raise ValueError("reuse requires identical case and mesh profile")
        run = create_run(root)
        for name in ("inputs", "mesh"):
            shutil.copytree(mesh_run / name, run / name)
        for name in ("diagnostics", "visualizations", "logs"):
            (run / name).mkdir()
    g = load_case(run / "inputs/case.json")
    (run / "inputs/mesh_manifest.json").write_bytes(original.read_bytes())
    (run / "inputs/solver_config.json").write_bytes(raw)
    m: dict[str, Any] = {
        "kind": "light",
        "schema_version": "1.0.0-light",
        "status": "running",
        "profile": profile,
        "run_id": run.name,
        "case_id": g.case_id,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "dependencies": {
                k: version(k)
                for k in ("numpy", "meshio", "pvlib", "pandas", "pyvista", "matplotlib", "pydantic")
            },
        },
    }
    validate_document(m, "run_manifest")
    write_json(run / "manifest.json", m)
    started = time.perf_counter()
    try:
        (run / "fields").mkdir()
        (run / "solver_workspace").mkdir()
        sun = forcing(c, g.azimuth_rad)
        write_json(run / "inputs/solar.json", sun)
        fields, info = solver(run, g, c, sun)
        report = dict(
            schema_version=m["schema_version"],
            run_id=run.name,
            case_id=g.case_id,
            timestamp=c.timestamp,
            solar=sun,
            fields={k: _describe(k) for k in fields},
            **info,
        )
        validate_document(report, "results")
        _check(run, c, fields, report)
        np.savez_compressed(run / "fields/light.npz", allow_pickle=False, **fields)
        mesh = meshio.read(run / "mesh/mesh.vtu")
        for cell, loc in (("tetra", "cell_center"), ("triangle", "face_center")):
            cells = mesh.cells_dict[cell]
            if cell == "triangle":
                cells = cells[fields["triangle_index"]]
            data = {k: [v] for k, v in fields.items() if _describe(k)["location"] == loc}
            meshio.write_points_cells(
                run / f"fields/{cell}.vtu", mesh.points, {cell: cells}, cell_data=data
            )
        with (run / "diagnostics/energy_balance.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["term", "power_w"])
            writer.writerows(info["power_w"].items())
        if hourly:
            write_json(run / "diagnostics/hourly.json", hourly(g, c))
        write_json(run / "summary.json", report)
        write_json(
            run / "diagnostics/validation.json", {"status": "passed", "power_and_mapping": True}
        )
        m.update(status="completed", sha256=_hashes(run))
    except Exception as exc:
        m.update(status="failed", error=str(exc))
        write_json(run / "diagnostics/validation.json", {"status": "failed", "error": str(exc)})
        raise
    finally:
        m["runtime_s"] = time.perf_counter() - started
        (run / "logs/light.log").write_text(
            f"{m['status']} {m['runtime_s']} s {m.get('error', '')}\n"
        )
        validate_document(m, "run_manifest")
        write_json(run / "manifest.json", m)
    return run
