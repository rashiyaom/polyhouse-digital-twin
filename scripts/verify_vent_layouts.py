"""Run the controlled side, roof, opening and reduced-area studies from repository root."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from polyhouse.simulation.runner.airflow import simulate, validate_airflow
from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter


def main() -> int:
    """Reassign the same imposed reservoir pair to each layout. Return 2 on any nonconverged case."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", action="store_true", help="Repeat the original RANS study")
    args = parser.parse_args()
    launcher = os.environ.get("POLYHOUSE_OPENFOAM")
    filename = "airflow_rans.json" if args.original else "airflow_side_limited.json"
    template = json.loads((Path("configs/solvers") / filename).read_text())
    adapter = OpenFOAMAdapter(Path(launcher) if launcher else None, template["timeout_s"])
    reservoirs = template["vent_pressures_pa"]
    pressures = (
        reservoirs["vent_side_1"],
        reservoirs["vent_roof_1" if args.original else "vent_return_side"],
    )
    if not args.original:
        for key in (
            "pressure_relaxation",
            "velocity_relaxation",
            "max_iterations",
            "nonorthogonal_limiter",
        ):
            template["provenance"][key]["notes"] = (
                "Matched coarse layout comparison using the converged side-only run 025 settings. "
                "Damp pressure and velocity and limit nonorthogonal corrections after epsilon bounding."
            )
    status = 0
    cases = {
        name: Path("cases/benchmarks/airflow") / (name + ".json")
        for name in ("opening", "side", "roof", "partial")
    }
    if not args.original:
        cases["combined"] = Path("cases/baseline/case.json")
    for name, case in cases.items():
        vents = json.loads(case.read_text())["vents"]
        with TemporaryDirectory() as directory:
            cfg = Path(directory) / "solver.json"
            mapping = {"vent_" + v["vent_id"]: p for v, p in zip(vents, pressures, strict=True)}
            cfg.write_text(json.dumps(dict(template, vent_pressures_pa=mapping), indent=2))
            run = simulate(case, "coarse", cfg, Path("artifacts/runs"), adapter)
            report = validate_airflow(run)
            print(name, run, report["checks"], flush=True)
            if not report["converged"]:
                status = 2
    return status


if __name__ == "__main__":
    raise SystemExit(main())
