"""Actual native zero-force verification; skipped only when runtime is unavailable."""

import json
import os
from pathlib import Path

import numpy as np
import pytest
from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter
from polyhouse.storage.runs import run_case

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(
    not os.environ.get("POLYHOUSE_OPENFOAM"), reason="native OpenFOAM launcher required"
)
def test_real_zero_force_solution(tmp_path: Path) -> None:
    from polyhouse.solvers.adapters.openfoam_airflow import solve_airflow

    run = run_case(
        ROOT / "cases/baseline/case.json",
        ROOT / "configs/meshing/profiles.json",
        "coarse",
        tmp_path,
        previews=False,
    )
    data = json.loads((ROOT / "configs/solvers/airflow_verification.json").read_text())
    data.update(
        max_iterations=8,
        stability_window=3,
        vent_pressures_pa={"vent_side_1": 0.0, "vent_roof_1": 0.0},
    )
    settings = AirflowSettings.model_validate(data)
    adapter = OpenFOAMAdapter(Path(os.environ["POLYHOUSE_OPENFOAM"]), 120.0)
    report = solve_airflow(adapter, run / "mesh/mesh.msh", run / "solver_workspace", run, settings)
    assert report["converged"]
    assert report["metrics"]["mass_imbalance_kg_s"] == 0
    assert report["metrics"]["air_changes_per_hour"] == 0
    assert report["metrics"]["stagnant_volume_fraction"] == pytest.approx(1.0)
    import meshio

    cells = meshio.read(run / "fields/airflow.vtu").cell_data_dict
    np.testing.assert_array_equal(cells["direction_defined"]["tetra"], 0)
    fields = np.load(run / "fields/airflow.npz")
    np.testing.assert_array_equal(fields["velocity_m_s"], 0)
    np.testing.assert_array_equal(fields["pressure_gauge_pa"], 0)


@pytest.mark.skipif(
    not os.environ.get("POLYHOUSE_OPENFOAM"), reason="native OpenFOAM launcher required"
)
def test_pressure_run_validation_and_figures(tmp_path: Path) -> None:
    from polyhouse.postprocessing.airflow_views import render
    from polyhouse.simulation.runner.airflow import simulate, validate_airflow

    adapter = OpenFOAMAdapter(Path(os.environ["POLYHOUSE_OPENFOAM"]), 120.0)
    config = ROOT / "configs/solvers/airflow_verification.json"
    data = json.loads(config.read_text())
    data.update(max_iterations=8, stability_window=3)
    path = tmp_path / "short.json"
    path.write_text(json.dumps(data))
    run = simulate(ROOT / "cases/baseline/case.json", "coarse", path, tmp_path, adapter)
    report = validate_airflow(run)
    assert not report["converged"]
    assert report["metrics"]["exchange_m3_s"] > 0
    render([run])
    assert (run / "visualizations/sections.png").stat().st_size > 0
    (run / "fields/airflow.vtu").write_bytes(b"invalid")
    with pytest.raises(ValueError, match="changed"):
        validate_airflow(run)


@pytest.mark.skipif(
    not os.environ.get("POLYHOUSE_OPENFOAM"), reason="native OpenFOAM launcher required"
)
@pytest.mark.parametrize("custom", [False, True])
def test_rans_cli_and_reverse_pressure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, custom: bool
) -> None:
    """A higher roof pressure must reverse the vent flux without changing patch roles."""
    import sys

    from polyhouse.cli.__main__ import main
    from polyhouse.simulation.runner.airflow import validate_airflow

    cfg = json.loads((ROOT / "configs/solvers/airflow_rans.json").read_bytes())
    cfg.update(
        max_iterations=12,
        stability_window=4,
        vent_pressures_pa={"vent_side_1": 0.0, "vent_roof_1": 1.0},
    )
    mesh_config = ROOT / "configs/meshing/airflow_walls.json"
    config = tmp_path / "reverse.json"
    config.write_text(json.dumps(cfg))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "polyhouse",
            "simulate-airflow",
            "--case",
            str(ROOT / "cases/baseline/case.json"),
            "--profile",
            "custom" if custom else "coarse",
            *(["--mesh-config", str(mesh_config)] if custom else []),
            "--solver-config",
            str(config),
            "--artifacts",
            str(tmp_path),
            "--no-previews",
        ],
    )
    assert main() == 2
    run = tmp_path / "run_000001"
    report = validate_airflow(run)
    expected = mesh_config if custom else ROOT / "configs/meshing/profiles.json"
    assert (run / "inputs/mesh_config.json").read_bytes() == expected.read_bytes()
    assert report["patch_rates"]["vent_roof_1"]["inflow_m3_s"] > 0
    assert report["patch_rates"]["vent_side_1"]["outflow_m3_s"] > 0
    with np.load(run / "fields/airflow.npz") as fields:
        assert set(fields.files) >= {"k_m2_s2", "epsilon_m2_s3", "nut_m2_s"}
    monkeypatch.setattr(sys, "argv", ["polyhouse", "validate-airflow", "--run", str(run)])
    assert main() == 2
