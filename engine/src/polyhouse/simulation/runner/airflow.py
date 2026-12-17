"""Isolated airflow execution and offline verification through a solver-neutral contract."""

import csv
import json
import math
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Any

from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.core.models.contracts import validate_document
from polyhouse.solvers.base import AirflowAdapter
from polyhouse.storage.runs import load_case, run_case, validate_run, write_json

_OUTPUTS = (
    "summary.json",
    "mesh/mesh.msh",
    "mesh/metadata.json",
    "fields/airflow.npz",
    "fields/airflow.vtu",
    "diagnostics/residuals.csv",
    "diagnostics/mass_balance.csv",
    "diagnostics/solver_mesh.json",
    "diagnostics/airflow.json",
    "inputs/case.json",
    "inputs/solver_config.json",
    "inputs/mesh_config.json",
)


def evidence_hashes(run: Path, *, channel: bool = False) -> dict[str, str]:
    """Hash required SI artifacts for later verification. Raise on missing data."""
    excluded = (
        {
            "mesh/mesh.msh",
            "fields/airflow.vtu",
            "diagnostics/solver_mesh.json",
            "inputs/mesh_config.json",
        }
        if channel
        else set()
    )
    return {
        key: sha256((run / key).read_bytes()).hexdigest() for key in _OUTPUTS if key not in excluded
    }


def simulate(
    case: Path,
    profile: str,
    config: Path,
    root: Path,
    adapter: AirflowAdapter,
    *,
    mesh_config: Path | None = None,
) -> Path:
    """Generate and solve one SI case. Retain partial logs and propagate any failure."""
    raw = config.read_bytes()
    settings = AirflowSettings.model_validate_json(raw)
    run = run_case(
        case,
        mesh_config or Path(__file__).resolve().parents[2] / "resources/profiles.json",
        profile,
        root,
        previews=False,
    )
    validate_run(run)
    design = load_case(run / "inputs/case.json")
    path = run / "manifest.json"
    manifest = json.loads(path.read_text())
    write_json(run / "inputs/mesh_manifest.json", manifest)
    (run / "inputs/solver_config.json").write_bytes(raw)
    manifest.update(
        kind="airflow", schema_version="1.0.0-airflow", solver=adapter.name, status="pending"
    )
    manifest["inputs"].update(
        solver_config_path="inputs/solver_config.json", solver_config_sha256=sha256(raw).hexdigest()
    )
    manifest["boundary_forcing"] = settings.purpose
    if settings.wind:
        manifest["wind_local_m_s"] = settings.wind.local_velocity(design.azimuth_rad)
    validate_document(manifest, "run_manifest")
    write_json(path, manifest)
    try:
        settings = settings.resolve_pressures(manifest["inputs"]["case_sha256"], design.azimuth_rad)
        manifest["reservoir_gauge_pa"] = settings.vent_pressures_pa
        manifest["status"] = "running"
        write_json(path, manifest)
        if settings.crop_height_m >= design.structure.ridge_height_m:
            raise ValueError("crop slice outside house")
        report = adapter.solve(run, settings)
        from polyhouse.postprocessing.airflow import crop_metrics

        report["metrics"].update(crop_metrics(run / "fields/airflow.vtu", settings.crop_height_m))
        report["metrics"]["mass_in_kg_s"] = (
            report["metrics"]["inflow_m3_s"] * settings.density_kg_m3
        )
        report["metrics"]["mass_out_kg_s"] = (
            report["metrics"]["outflow_m3_s"] * settings.density_kg_m3
        )
        write_json(run / "diagnostics/airflow.json", report)
        fields = {
            key: {
                "units": units,
                "location": "cell_center",
                "artifact_path": "fields/airflow.vtu",
                "array": array,
            }
            for key, units, array in [
                ("velocity", "m/s", "velocity_m_s"),
                ("pressure", "Pa", "pressure_gauge_pa"),
                ("speed", "m/s", "speed_m_s"),
                ("direction", "1", "direction"),
            ]
        }
        if settings.model == "kEpsilon":
            for field, unit in [
                ("k_m2_s2", "m^2/s^2"),
                ("epsilon_m2_s3", "m^2/s^3"),
                ("nut_m2_s", "m^2/s"),
            ]:
                fields[field] = {
                    "units": unit,
                    "location": "cell_center",
                    "artifact_path": "fields/airflow.vtu",
                    "array": field,
                }
        summary = {
            "schema_version": "1.0.0-airflow",
            "run_id": run.name,
            "case_id": design.case_id,
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "fields": fields,
            "diagnostics": report,
        }
        validate_document(summary, "results")
        write_json(run / "summary.json", summary)
        manifest["sha256"] = evidence_hashes(run)
        manifest["status"] = "converged" if report["converged"] else "not_converged"
    except (Exception, KeyboardInterrupt) as exc:
        manifest.update(
            status="cancelled" if isinstance(exc, KeyboardInterrupt) else "failed", error=str(exc)
        )
        raise
    finally:
        manifest["completed_at_utc"] = datetime.now(UTC).isoformat()
        validate_document(manifest, "run_manifest")
        write_json(path, manifest)
        write_json(
            run / "diagnostics/validation.json",
            {"status": manifest["status"], "error": manifest.get("error")},
        )
    return run


def validate_airflow(run: Path) -> dict[str, Any]:
    """Check archived SI evidence and return diagnostics including nonconvergence. Raise on change."""
    m = json.loads((run / "manifest.json").read_text())
    validate_document(m, "run_manifest")
    if m.get("kind") != "airflow" or m["status"] not in ("converged", "not_converged"):
        raise ValueError("an executed airflow run is required")
    if m.get("sha256") != evidence_hashes(run, channel=m["profile"] == "channel"):
        raise ValueError("changed airflow artifact or input")
    summary = json.loads((run / "summary.json").read_text())
    validate_document(summary, "results")
    d: dict[str, Any] = summary["diagnostics"]
    if (
        summary["run_id"] != m["run_id"]
        or summary["case_id"] != m["case_id"]
        or d["converged"] != (m["status"] == "converged")
        or d["converged"] != all(d["checks"].values())
    ):
        raise ValueError("inconsistent airflow status or identity")
    cfg = AirflowSettings.model_validate_json((run / "inputs/solver_config.json").read_bytes())
    validate_document(json.loads((run / "inputs/case.json").read_bytes()), "case")
    validate_document(json.loads((run / "mesh/metadata.json").read_bytes()), "mesh")
    if d != json.loads((run / "diagnostics/airflow.json").read_bytes()):
        raise ValueError("diagnostics and summary disagree")
    with (run / "diagnostics/residuals.csv").open() as file:
        history = list(csv.DictReader(file))
    with (run / "diagnostics/mass_balance.csv").open() as file:
        mass = list(csv.DictReader(file))
    if not len(history) == len(mass) == d["iterations"] == cfg.max_iterations:
        raise ValueError("incomplete solver histories")
    for rows in (mass, history):
        if any(
            float(row["iteration"]) != i or not all(math.isfinite(float(v)) for v in row.values())
            for i, row in enumerate(rows, 1)
        ):
            raise ValueError("invalid solver history")
    keys = ["Ux", "Uy", "Uz", "p"]
    if cfg.model == "kEpsilon":
        keys.extend(["k", "epsilon"])
    residual_ok = all(
        0 <= float(row[k]) <= cfg.residual_tolerance
        for row in history[-cfg.stability_window :]
        for k in keys
    )
    if residual_ok != d["checks"]["residuals"]:
        raise ValueError("residual history contradicts convergence report")
    for key, limit in [
        ("absolute", cfg.mass_absolute_tolerance_kg_s),
        ("relative", cfg.mass_relative_tolerance),
    ]:
        metric = "mass_imbalance_" + ("kg_s" if key == "absolute" else "relative")
        value = float(mass[-1][metric])
        if value != d["metrics"][metric] or (value <= limit) != d["checks"]["mass_" + key]:
            raise ValueError("mass balance contradicts convergence report")
    return d
