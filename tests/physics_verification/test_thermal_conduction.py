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


def test_asymmetric_generated_slab() -> None:
    """T(x) = 320 - 6x - 2x² K, flux = 12 + 8x W/m². Reverse the coordinate."""
    layers = [Layer(0.5, 2, 8), Layer(1.5, 2, 8)]
    forward = slab(layers, 320, 300)
    reverse = slab(layers[::-1], 300, 320)
    assert forward.temperature_k == (320, 316.5, 300)
    assert forward.flux_w_m2 == (12, 16, 28)
    assert reverse.temperature_k == forward.temperature_k[::-1]
    assert reverse.flux_w_m2 == (-28, -16, -12)
    assert forward.residual_w_m2 == reverse.residual_w_m2 == 0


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
