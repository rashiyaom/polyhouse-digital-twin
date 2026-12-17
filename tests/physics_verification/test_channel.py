"""Native plane Poiseuille comparison using an independent analytical reference."""

import os
from pathlib import Path

import pytest


@pytest.mark.skipif(not os.getenv("POLYHOUSE_OPENFOAM"), reason="native OpenFOAM launcher required")
def test_poiseuille(tmp_path: Path) -> None:
    from polyhouse.solvers.adapters.openfoam_channel import channel

    report = channel(tmp_path, Path(os.environ["POLYHOUSE_OPENFOAM"]))
    assert report["converged"]
    assert report["metrics"]["relative_l2"] < 0.01
    metrics = report["metrics"]
    assert metrics["exchange_m3_s"] == pytest.approx(metrics["expected_m3_s"], rel=0.01)
    from polyhouse.simulation.runner.airflow import validate_airflow

    assert validate_airflow(tmp_path / "run_000001")["converged"]
