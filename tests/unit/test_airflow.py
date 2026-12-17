"""Analytical accounting and input tests; fixture numbers are not CFD output."""

from pathlib import Path

import numpy as np
import pytest
from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.postprocessing.airflow import exchange_rates
from polyhouse.solvers.adapters.openfoam_fields import read_internal


def test_exchange_does_not_double_count() -> None:
    rates = exchange_rates([-2.0, 1.0, 1.0], 10.0, 1.2)
    assert rates["exchange_m3_s"] == 2.0
    assert rates["air_changes_per_hour"] == 720.0
    assert rates["mass_imbalance_kg_s"] == 0.0
    assert exchange_rates([0.0], 10.0, 1.2)["mass_imbalance_relative"] == 0.0


@pytest.mark.parametrize("values", [[float("nan")], [float("inf")]])
def test_invalid_flux_rejected(values: list[float]) -> None:
    with pytest.raises(ValueError):
        exchange_rates(values, 10.0, 1.2)


def test_settings_validate_units_and_pressure_model() -> None:
    path = Path(__file__).resolve().parents[2] / "configs/solvers/airflow_verification.json"
    config = AirflowSettings.model_validate_json(path.read_text())
    assert config.kinematic_viscosity_m2_s == pytest.approx(1.5e-5)
    data = config.model_dump()
    data["density_kg_m3"] = -1
    with pytest.raises(ValueError):
        AirflowSettings.model_validate(data)
    data = config.model_dump()
    data["vent_pressures_pa"] = {"bad;dictionary": 0.0}
    with pytest.raises(ValueError):
        AirflowSettings.model_validate(data)


def test_internal_parser_uniform_and_nonuniform(tmp_path: Path) -> None:
    path = tmp_path / "U"
    path.write_text(
        "FoamFile { format ascii; } dimensions [0 1 -1 0 0 0 0]; internalField nonuniform List<vector> 2((1 2 3)(4 5 6)); boundaryField {}"
    )
    np.testing.assert_array_equal(
        read_internal(path, 2, 3, [0, 1, -1, 0, 0, 0, 0]), [[1, 2, 3], [4, 5, 6]]
    )
    path.write_text(
        "FoamFile { format ascii; } dimensions [0 2 -2 0 0 0 0]; internalField uniform 0; boundaryField {}"
    )
    np.testing.assert_array_equal(read_internal(path, 2, 1, [0, 2, -2, 0, 0, 0, 0]), [0, 0])
    with pytest.raises(ValueError, match="dimensions"):
        read_internal(path, 2, 1, [1, -1, -2, 0, 0, 0, 0])


def test_geographic_wind() -> None:
    from polyhouse.core.models.airflow import Wind

    wind = Wind(speed_m_s=2.0, from_rad=0.0, reference_height_m=10.0)
    np.testing.assert_allclose(wind.local_velocity(np.pi / 2), [2, 0, 0], atol=1e-14)


def test_airflow_run_failure_is_recorded(tmp_path: Path) -> None:
    import json

    from polyhouse.simulation.runner.airflow import simulate
    from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter
    from polyhouse.solvers.base import SolverExecutionError

    with pytest.raises(SolverExecutionError):
        simulate(
            Path("cases/baseline/case.json"),
            "coarse",
            Path("configs/solvers/airflow_verification.json"),
            tmp_path,
            OpenFOAMAdapter(tmp_path / "absent", 120.0),
        )
    assert json.loads((tmp_path / "run_000001/manifest.json").read_text())["status"] == "failed"


def test_rans_and_reversed_vent_boundary(tmp_path: Path) -> None:
    from polyhouse.solvers.adapters.openfoam_airflow import prepare_airflow

    cfg = AirflowSettings.model_validate_json(
        Path("configs/solvers/airflow_rans.json").read_bytes()
    )
    for folder in ("system", "constant/polyMesh"):
        (tmp_path / folder).mkdir(parents=True)
    boundary = tmp_path / "constant/polyMesh/boundary"
    boundary.write_text(
        "3(ground {type patch; nFaces 1; startFace 0;} vent_roof_1 {type patch; nFaces 1; startFace 1;} vent_side_1 {type patch; nFaces 1; startFace 2;})"
    )
    prepare_airflow(tmp_path, cfg)
    assert "epsilonWallFunction" in (tmp_path / "0/epsilon").read_text()
    assert (tmp_path / "0/k").read_text().count("inletOutlet") == 2
    assert (tmp_path / "0/U").read_text().count("pressureInletOutletVelocity") == 2
    assert "wall" in boundary.read_text()


def test_limiter_is_bounded() -> None:
    c = AirflowSettings.model_validate_json(
        Path("configs/solvers/airflow_side_limited.json").read_text()
    )
    with pytest.raises(ValueError):
        AirflowSettings.model_validate(dict(c.model_dump(), nonorthogonal_limiter=2.0))


def test_wrong_unit_is_rejected() -> None:
    import json

    data = json.loads(Path("configs/solvers/airflow_verification.json").read_bytes())
    data["provenance"]["vent_pressures_pa"]["units"] = "kPa"
    with pytest.raises(ValueError, match="units"):
        AirflowSettings.model_validate(data)


def test_residual_history_requires_every_iteration(tmp_path: Path) -> None:
    from polyhouse.solvers.adapters.openfoam_fields import read_residuals

    log = tmp_path / "invalid.log"
    block = (
        "".join(
            f"Solving for {v}, Initial residual = 0, Final residual = 0, No Iterations 0\n"
            for v in ("p", "Ux", "Uy", "Uz")
        )
        + "time step continuity errors : sum local = 0, global = 0, cumulative = 0\n"
    )
    log.write_text("Time = 1\n" + block + "Time = 3\n" + block + "End\n")
    with pytest.raises(ValueError):
        read_residuals(log)


def test_mixed_patch_flux_check(tmp_path: Path) -> None:
    from polyhouse.solvers.adapters.openfoam_fields import read_patch_fluxes

    path = tmp_path / "phi"
    path.write_text(
        "dimensions [0 3 -1 0 0 0 0]; boundaryField { vent_open { value nonuniform List<scalar> 3(-1 0.2 0.8); } wall { value uniform 0; } }"
    )
    assert read_patch_fluxes(path, {"vent_open": 3, "wall": 2}) == {
        "vent_open": [-1.0, 0.2, 0.8],
        "wall": [0.0, 0.0],
    }
    with pytest.raises(ValueError):
        read_patch_fluxes(path, {"vent_open": 2, "wall": 2})


def test_pressure_coefficients_require_matching_geometry_and_wind() -> None:
    """Dimensionless arithmetic fixture only, no greenhouse Cp data implied."""
    import json

    cfg = json.loads(Path("configs/solvers/airflow_rans.json").read_text())
    cfg.update(
        purpose="supplied_pressure_coefficients",
        wind={"speed_m_s": 2.0, "from_rad": 1.0, "reference_height_m": 10.0},
        vent_pressures_pa={},
        coefficients={
            "case_sha256": "a" * 64,
            "local_from_rad": 0.25,
            "reference_height_m": 10.0,
            "values": {"vent_side_1": 0.5, "vent_roof_1": -0.5},
        },
    )
    for key, unit in (("wind", "m/s, rad, m"), ("coefficients", "1, rad, m")):
        cfg["provenance"][key] = {
            "source": "arithmetic test only",
            "units": unit,
            "notes": "fixture",
        }
    model = AirflowSettings.model_validate(cfg)
    assert model.resolve_pressures("a" * 64, 0.75).vent_pressures_pa == pytest.approx(
        {"vent_side_1": 1.2, "vent_roof_1": -1.2}
    )
    with pytest.raises(ValueError, match="direction"):
        model.resolve_pressures("a" * 64, 0.76)
    with pytest.raises(ValueError, match="geometry"):
        model.resolve_pressures("b" * 64, 0.75)
    with pytest.raises(ValueError, match="height"):
        model.model_copy(
            update={"wind": model.wind.model_copy(update={"reference_height_m": 2.0})}
        ).resolve_pressures("a" * 64, 0.75)
