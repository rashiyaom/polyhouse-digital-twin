"""Cold, humid end-to-end regression on real coarse-mesh archives."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from polyhouse.cli.__main__ import main
from polyhouse.simulation.runner.airflow import simulate
from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(
    not os.environ.get("POLYHOUSE_OPENFOAM"), reason="requires native airflow archive"
)
def test_cold_night(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Check transport, positive cladding deposition and tamper detection."""

    def call(*args: str) -> int:
        monkeypatch.setattr(sys, "argv", ["polyhouse", *args])
        return main()

    case = ROOT / "cases/baseline/case.json"
    cfg = ROOT / "configs"
    # Closed stomata in darkness allow the fast zero-wind reference for leaf resistance.
    airflow = json.loads((cfg / "solvers/airflow_verification.json").read_bytes())
    airflow.update(
        max_iterations=8,
        stability_window=3,
        vent_pressures_pa={"vent_side_1": 0.0, "vent_roof_1": 0.0},
    )
    path = tmp_path / "zero.json"
    path.write_text(json.dumps(airflow))
    adapter = OpenFOAMAdapter(Path(os.environ["POLYHOUSE_OPENFOAM"]), 120.0)
    wind = simulate(case, "coarse", path, tmp_path, adapter)
    opts = ("--artifacts", str(tmp_path))
    assert (
        call(
            "simulate-light",
            "--case",
            str(case),
            "--profile",
            "coarse",
            "--light-config",
            str(cfg / "radiation/cold_night.json"),
            "--no-previews",
            *opts,
        )
        == 0
    )
    assert (
        call(
            "simulate-thermal",
            "--light-run",
            "run_000002",
            "--config",
            str(cfg / "thermal/cold_night.json"),
            *opts,
        )
        == 0
    )
    assert (
        call(
            "simulate-humidity",
            "--thermal-run",
            "run_000003",
            "--airflow-run",
            str(wind),
            "--config",
            str(cfg / "humidity/cold_night.json"),
            *opts,
        )
        == 0
    )
    run = tmp_path / "run_000004"
    assert call("validate-humidity", "--run", str(run)) == 0
    b = json.loads((run / "summary.json").read_bytes())["balance"]
    assert b["inlet_kg_s"] > 0 and b["outlet_kg_s"] > 0 and b["evaporation_kg_s"] > 0
    assert b["transpiration_kg_s"] == 0
    limit = json.loads((run / "inputs/humidity.json").read_bytes())["mass_limit_kg_s"]
    assert (
        abs(b["inlet_kg_s"] + b["evaporation_kg_s"] - b["outlet_kg_s"] - b["condensation_kg_s"])
        <= limit
    )
    with np.load(run / "fields/humidity.npz") as fields, np.load(run / "inputs/thermal.npz") as dry:
        cover = np.isin(fields["face_index"], dry["cover_index"])
        assert fields["condensation_kg_s"][cover].sum() > 0
        assert not fields["evaporation_kg_s"][cover].any()
    (run / "diagnostics/moisture_balance.csv").write_text("altered")
    assert call("validate-humidity", "--run", str(run)) == 1
