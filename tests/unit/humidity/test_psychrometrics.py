"""ASHRAE Handbook Fundamentals 2025, SI chapter 1, table 2."""

import pytest
from polyhouse.physics.humidity.psychrometrics import (
    dew_point_k,
    latent_heat,
    relative_humidity,
    saturation_pa,
    specific_humidity,
    vapor_pa,
)


@pytest.mark.parametrize(
    ("kelvin", "ratio"),
    [
        (283.15, 0.0076627),
        (293.15, 0.014761),
        (298.15, 0.020173),
        (303.15, 0.027333),
        (313.15, 0.049145),
    ],
)
def test_saturated_air(kelvin: float, ratio: float) -> None:
    q = specific_humidity(saturation_pa(kelvin), 101325.0)
    # Table is kg/kg dry air. ASHRAE section 1 gives 0.7% perfect gas accuracy.
    assert q / (1 - q) == pytest.approx(ratio, rel=0.007)


def test_dew_and_pressure() -> None:
    pv = float(saturation_pa(293.15))
    q = specific_humidity(pv, 94800.0)
    assert vapor_pa(q, 94800.0) == pytest.approx(pv)
    assert dew_point_k(pv) == pytest.approx(293.15, abs=1e-9)
    assert relative_humidity(298.15, q, 94800.0) == pytest.approx(pv / saturation_pa(298.15))
    assert latent_heat(298.15) == pytest.approx(2441975.0)
    assert relative_humidity(298.15, 0.0, 94800.0) == 0.0
    with pytest.raises(ValueError):
        saturation_pa(240.0)
    with pytest.raises(ValueError):
        specific_humidity(100.0, 100.0)
    with pytest.raises(ValueError):
        vapor_pa(-1.0, 101325.0)
    with pytest.raises(ValueError):
        dew_point_k(0.0)
