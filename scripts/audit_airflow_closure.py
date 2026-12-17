"""Read archived Phase 02 evidence without running CFD or modifying run directories.

Print JSON to stdout. SI units appear in keys; y-plus and relative errors are
dimensionless. Missing, changed or inconsistent evidence raises an exception.
This audit verifies numerical evidence, never experimental accuracy.
"""

import csv
import json
import math
import re
import sys
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np
from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.simulation.runner.airflow import validate_airflow
from polyhouse.solvers.adapters.openfoam import read_boundary
from polyhouse.solvers.adapters.openfoam_fields import read_patch_fluxes


def audit(run: Path) -> dict[str, Any]:
    """Recalculate native SI fluxes, stability and channel errors; raise on inconsistent evidence."""
    report = validate_airflow(run)
    cfg = AirflowSettings.model_validate_json((run / "inputs/solver_config.json").read_bytes())
    case = json.loads((run / "inputs/case.json").read_bytes())
    workspace = run / "solver_workspace"
    boundary = read_boundary(workspace / "constant/polyMesh/boundary")
    flux_path = workspace / str(report["iterations"]) / "phi"
    fluxes = read_patch_fluxes(flux_path, {k: n for k, (_, n, _) in boundary.items() if n})
    inflow = math.fsum(max(-v, 0) for values in fluxes.values() for v in values)
    outflow = math.fsum(max(v, 0) for values in fluxes.values() for v in values)
    exchange = (inflow + outflow) / 2
    absolute = cfg.density_kg_m3 * abs(outflow - inflow)
    relative = abs(outflow - inflow) / max(inflow, outflow) if max(inflow, outflow) else 0.0
    for key, value in (("inflow_m3_s", inflow), ("outflow_m3_s", outflow)):
        if not math.isclose(
            value,
            report["metrics"][key],
            rel_tol=0,
            abs_tol=cfg.stability_absolute_tolerance_m3_s,
        ):
            raise ValueError(f"{run}: native flux disagrees with {key}")
    mass_ok = (
        absolute <= cfg.mass_absolute_tolerance_kg_s and relative <= cfg.mass_relative_tolerance
    )
    if mass_ok != (report["checks"]["mass_absolute"] and report["checks"]["mass_relative"]):
        raise ValueError(f"{run}: native mass check disagrees")

    stable = True
    max_stability_ratio = 0.0
    for name in report["patch_rates"]:
        histories = []
        for operation in ("sum", "sumMag"):
            paths = list(
                (workspace / "postProcessing" / f"{name}_{operation}").glob(
                    "*/surfaceFieldValue.dat"
                )
            )
            if len(paths) != 1:
                raise ValueError(f"{run}: missing/ambiguous history for {name}")
            rows = [
                line.split()
                for line in paths[0].read_text().splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            ]
            if len(rows) != report["iterations"] or any(
                len(row) != 2 or float(row[0]) != i or not math.isfinite(float(row[1]))
                for i, row in enumerate(rows, 1)
            ):
                raise ValueError(f"{run}: invalid native history for {name}")
            histories.append([float(row[1]) for row in rows[-cfg.stability_window :]])
        net, magnitude = histories
        for sign in (-1, 1):
            values = [(a + sign * n) / 2 for n, a in zip(net, magnitude, strict=True)]
            limit = cfg.stability_absolute_tolerance_m3_s + cfg.stability_relative_tolerance * max(
                abs(v) for v in values
            )
            change = max(values) - min(values)
            stable &= len(values) == cfg.stability_window and change <= limit
            max_stability_ratio = max(max_stability_ratio, change / limit)
    if stable != report["checks"]["flow_stability"]:
        raise ValueError(f"{run}: native stability check disagrees")
    with (run / "diagnostics/residuals.csv").open() as stream:
        rows_csv = list(csv.DictReader(stream))[-cfg.stability_window :]
    equations = ["p", "Ux", "Uy", "Uz"] + (["k", "epsilon"] if cfg.model == "kEpsilon" else [])
    result: dict[str, Any] = {
        "run": run.as_posix(),
        "manifest_sha256": sha256((run / "manifest.json").read_bytes()).hexdigest(),
        "native_phi_sha256": sha256(flux_path.read_bytes()).hexdigest(),
        "archive_validation": "passed",
        "converged": report["converged"],
        "checks": report["checks"],
        "iterations": report["iterations"],
        "final_window_max_residual": max(float(row[k]) for row in rows_csv for k in equations),
        "native_flow_stability_passed": stable,
        "max_directional_range_over_existing_limit": max_stability_ratio,
        "exchange_m3_s": exchange,
        "native_mass_imbalance_kg_s": absolute,
        "native_mass_imbalance_relative": relative,
        "reported_metrics": report["metrics"],
    }
    with np.load(run / "fields/airflow.npz", allow_pickle=False) as data:
        if not all(np.isfinite(data[key]).all() for key in data.files):
            raise ValueError(f"{run}: nonfinite field")
        if case["case_id"] == "plane_channel":
            axes = np.asarray(case["basis"])
            h = data["centers_m"] @ axes[2]
            drop = cfg.vent_pressures_pa["vent_left"] - cfg.vent_pressures_pa["vent_right"]
            reference = (
                drop
                * h
                * (case["height_m"] - h)
                / (2 * cfg.dynamic_viscosity_pa_s * case["length_m"])
            )
            error = data["velocity_m_s"] - reference[:, None] * axes[0]
            norm_error = np.linalg.norm(error, axis=1)
            expected = (
                drop
                * case["span_m"]
                * case["height_m"] ** 3
                / (12 * cfg.dynamic_viscosity_pa_s * case["length_m"])
            )
            result["analytical_channel"] = {
                "sample_count": len(h),
                "excluded_samples": 0,
                "reference": "exact plane Poiseuille velocity at all cell centres",
                "relative_vector_l2": float(np.linalg.norm(error) / np.linalg.norm(reference)),
                "vector_rmse_m_s": float(np.sqrt(np.mean(norm_error**2))),
                "mean_vector_error_m_s": float(np.mean(norm_error)),
                "axial_bias_m_s": float(np.mean(error @ axes[0])),
                "expected_exchange_m3_s": expected,
                "relative_discharge_error": (exchange - expected) / expected,
                "measurement_uncertainty": None,
                "uncertainty_note": "analytical reference, not experimental measurements",
            }
            if result["analytical_channel"]["relative_vector_l2"] > case["max_relative_l2"]:
                raise ValueError(f"{run}: analytical profile exceeds existing criterion")
        else:
            volume = data["volumes_m3"]
            speed = np.linalg.norm(data["velocity_m_s"], axis=1)
            result["recomputed_stagnant_volume_fraction"] = float(
                np.sum(volume[speed < cfg.stagnant_threshold_m_s]) / np.sum(volume)
            )
            result["effective_cell_size_m"] = float((np.sum(volume) / len(volume)) ** (1 / 3))
    wall_log = run / "logs/yPlus.log"
    if wall_log.exists():
        result["wall_log_sha256"] = sha256(wall_log.read_bytes()).hexdigest()
        result["wall_y_plus"] = {
            name: {"min": float(lo), "max": float(hi), "average": float(avg)}
            for name, lo, hi, avg in re.findall(
                r"patch (\S+) y\+ : min = (\S+), max = (\S+), average = (\S+)", wall_log.read_text()
            )
        }
        if not result["wall_y_plus"]:
            raise ValueError(f"{run}: no wall statistics")
    result["bounding_messages"] = (run / "logs/simpleFoam.log").read_text().count("bounding ")
    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: audit_airflow_closure.py RUN [RUN ...]")
    print(
        json.dumps(
            {
                "kind": "archived_numerical_verification",
                "runs": [audit(Path(arg)) for arg in sys.argv[1:]],
            },
            indent=2,
            allow_nan=False,
        )
    )
