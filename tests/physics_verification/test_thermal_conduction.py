"""Manufactured slab benchmarks in SI. No greenhouse material or weather data."""

import math

import pytest
from polyhouse.physics.thermal.heat_transfer.conduction import Layer, slab


def test_resistances_in_series() -> None:
    """Independent R = 0.5/1 + 1/4 = 0.75 m² K/W. Heat flows toward +x."""
    result = slab([Layer(0.5, 1), Layer(1, 4)], 330, 300)
    assert result.temperature_k == (330, 310, 300)
    assert result.flux_w_m2 == (40, 40, 40)
    assert result.residual_w_m2 == 0


def test_uniform_generation() -> None:
    """T(x) = 300 + 8 x (2 - x) / (2 * 2), outward losses of 8 W/m² per side."""
    result = slab([Layer(1, 2, 8), Layer(1, 2, 8)], 300, 300)
    assert result.temperature_k == (300, 302, 300)
    assert result.flux_w_m2 == (-8, 0, 8)
    assert result.residual_w_m2 == 0


def test_interface_heat_generation() -> None:
    """A 60 W/m² absorbed sheet splits between two parallel escape paths."""
    result = slab([Layer(1, 1), Layer(1, 2)], 300, 300, interface_w_m2=(60,))
    assert result.temperature_k == (300, 320, 300)
    assert result.flux_w_m2 == (-20, 40, 40)
    assert result.residual_w_m2 == 0


def test_invalid_slab() -> None:
    with pytest.raises(ValueError):
        slab([], 300, 300)
    for value in (0, -1, math.nan, math.inf):
        with pytest.raises(ValueError):
            Layer(1, value)
        with pytest.raises(ValueError):
            slab([Layer(1, 1)], value, 300)
    with pytest.raises(ValueError):
        slab([Layer(1, 1)], 300, 300, interface_w_m2=(10,))
