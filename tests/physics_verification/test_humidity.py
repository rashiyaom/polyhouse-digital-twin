"""Independent wet-surface and leaf-resistance limits under controlled conditions."""

from pathlib import Path

import numpy as np
import pytest
from polyhouse.canopy.transpiration.penman import transpiration
from polyhouse.core.models.humidity import Humidity
from polyhouse.core.models.thermal import Thermal
from polyhouse.physics.humidity.psychrometrics import (
    EPSILON,
    latent_heat,
    saturation_pa,
    specific_humidity,
)
from polyhouse.physics.humidity.surfaces import water_rates

CONFIG = Path(__file__).resolve().parents[2] / "configs"


def test_condensation_and_soil() -> None:
    """Cold cover deposits water. Dry cover does not evaporate. Wet soil evaporates."""
    q = np.full(3, float(specific_humidity(saturation_pa(293.15), 101325.0)))
    surface = specific_humidity(saturation_pa([283.15, 303.15, 303.15]), 101325.0)
    evap, cond = water_rates(q, surface, np.array([0.0, 0.0, 1.0]), np.ones(3), 0.25)
    assert cond[0] > 0 and evap[2] > 0
    np.testing.assert_allclose(cond, [q[0] - surface[0], 0, 0])
    np.testing.assert_allclose(evap, [0, 0, (surface[2] - q[2]) / 4])


def test_condensing_control_volume() -> None:
    """Exact steady mass fraction for one inlet, outlet and cold wet wall."""
    inlet, transfer, q_in, q_sat = 0.8, 0.2, 0.018, 0.008
    q = (inlet * q_in + transfer * q_sat) / (inlet + transfer)
    evap, cond = water_rates(
        np.array([q]), np.array([q_sat]), np.zeros(1), np.array([transfer]), 0.0
    )
    assert cond[0] == pytest.approx(0.0016)
    assert inlet * q_in + evap[0] == pytest.approx(inlet * q + cond[0], abs=1e-15)


def test_leaf_response() -> None:
    """Check against resistance form using a centred numerical derivative at 25 °C."""
    c = Humidity.model_validate_json((CONFIG / "humidity/baseline.json").read_bytes())
    t = Thermal.model_validate_json((CONFIG / "thermal/baseline.json").read_bytes())
    air = np.full(3, 298.15)
    pressure = 101325.0
    q = specific_humidity(saturation_pa(air) - c.vpd_half_pa, pressure)
    rates = transpiration(
        air,
        q,
        pressure,
        np.array([0.0, c.par_half_w_m2, c.par_half_w_m2]),
        np.full(3, 200.0),
        np.array([1.0, 1.0, 0.25]),
        c,
        t,
    )
    slope = float(saturation_pa(298.151) - saturation_pa(298.149)) / 0.002
    heat = float(latent_heat(298.15))
    gamma = t.cp_j_kg_k * pressure / (EPSILON * heat)
    assert rates[0] == 0
    for actual, ra in zip(rates[1:], (c.leaf_boundary_s_m, 2 * c.leaf_boundary_s_m), strict=True):
        expected = (200 * slope + t.density_kg_m3 * t.cp_j_kg_k * c.vpd_half_pa / ra) / (
            slope + gamma * (1 + 4 * c.stomatal_min_s_m / ra)
        )
        assert actual * heat == pytest.approx(expected, rel=1e-8)
