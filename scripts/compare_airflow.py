"""Audit final face fluxes and print comparable pressure, crop and ventilation measures."""

import json
import math
import sys
from pathlib import Path

import numpy as np
from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.geometry.orientation.transform import to_local
from polyhouse.postprocessing.airflow import exchange_rates
from polyhouse.simulation.runner.airflow import validate_airflow
from polyhouse.solvers.adapters.openfoam import read_boundary
from polyhouse.solvers.adapters.openfoam_fields import read_patch_fluxes
from polyhouse.storage.runs import load_case


def measure(run: Path) -> dict[str, float]:
    """Audit SI flows and compare mean west/east local sixths of the house. Raise on disagreement."""
    report = validate_airflow(run)
    cfg = AirflowSettings.model_validate_json((run / "inputs/solver_config.json").read_bytes())
    case = load_case(run / "inputs/case.json")
    workspace = run / "solver_workspace"
    boundary = read_boundary(workspace / "constant/polyMesh/boundary")
    phi = read_patch_fluxes(
        workspace / str(report["iterations"]) / "phi",
        {name: n for name, (_, n, _) in boundary.items() if n},
    )
    rates = exchange_rates(
        [v for patch in phi.values() for v in patch], case.structure.volume_m3, cfg.density_kg_m3
    )
    metrics = report["metrics"]
    for key in ("inflow_m3_s", "outflow_m3_s"):
        if not math.isclose(
            metrics[key], rates[key], abs_tol=cfg.stability_absolute_tolerance_m3_s, rel_tol=0
        ):
            raise ValueError(f"{run}: inconsistent {key}")
    with np.load(run / "fields/airflow.npz") as data:
        x = to_local(data["centers_m"], case.azimuth_rad)[:, 0] / case.structure.width_m
        p = data["pressure_gauge_pa"]
        volume = data["volumes_m3"]
        left, right = [
            float(np.average(p[mask], weights=volume[mask])) for mask in (x < 1 / 6, x > 5 / 6)
        ]
    return {
        "exchange_m3_s": rates["exchange_m3_s"],
        "crop_mean_m_s": metrics["crop_mean_m_s"],
        "left_minus_right_pa": left - right,
    }


def main(paths: list[Path]) -> None:
    """Print relative changes only for matched converged profile sequences."""
    previous = None
    basis = None
    for run in paths:
        config = json.loads((run / "inputs/solver_config.json").read_text())
        signature = (
            (run / "inputs/case.json").read_bytes(),
            {
                k: v
                for k, v in config.items()
                if k not in {"max_iterations", "timeout_s", "provenance"}
            },
        )
        if basis is not None and signature != basis:
            raise ValueError("use matching case and physical/numerical settings")
        basis = signature
        current = measure(run)
        converged = validate_airflow(run)["converged"]
        print(run.name, "converged" if converged else "not converged", current)
        if converged and previous:
            print(
                "change (%)",
                {
                    k: round(100 * (value - previous[k]) / abs(previous[k]), 3)
                    if previous[k]
                    else None
                    for k, value in current.items()
                },
            )
        previous = current if converged else None


if __name__ == "__main__":
    main([Path(arg) for arg in sys.argv[1:]])
