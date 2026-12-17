"""Liquid-water relations. See docs/{mathematical_models,assumptions}/phase_05_humidity.md."""

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import brentq

Values = NDArray[np.float64]
EPSILON = 0.621945  # ASHRAE ratio of water and dry-air molar masses


def _warm(k: ArrayLike) -> Values:
    t = np.asarray(k, dtype=float)
    if not np.all((t >= 273.15) & (t <= 373.15)):
        raise ValueError("liquid-water model requires 273.15 to 373.15 K")
    return t


def saturation_pa(k: ArrayLike) -> Values:
    """Return liquid saturation pressure in Pa. Raise ValueError outside the warm range."""
    t = _warm(k)
    return np.asarray(
        np.exp(
            -5800.2206 / t
            + 1.3914993
            - 0.048640239 * t
            + 4.1764768e-5 * t**2
            - 1.4452093e-8 * t**3
            + 6.5459673 * np.log(t)
        )
    )


def slope_pa_k(k: ArrayLike) -> Values:
    """Return analytic saturation derivative in Pa/K. Raise ValueError outside warm range."""
    t = _warm(k)
    return np.asarray(
        saturation_pa(t)
        * (
            5800.2206 / t**2
            - 0.048640239
            + 2 * 4.1764768e-5 * t
            - 3 * 1.4452093e-8 * t**2
            + 6.5459673 / t
        )
    )


def specific_humidity(partial_pa: ArrayLike, pressure_pa: float) -> Values:
    """Water mass per moist mass in kg/kg. Require finite 0 ≤ vapor < total Pa."""
    e = np.asarray(partial_pa, dtype=float)
    if not np.isfinite(pressure_pa) or not np.all((e >= 0) & (e < pressure_pa)):
        raise ValueError("invalid partial or total pressure")
    return np.asarray(EPSILON * e / (pressure_pa - (1 - EPSILON) * e))


def vapor_pa(q: ArrayLike, pressure_pa: float) -> Values:
    """Pa from specific humidity in kg/kg. Reject invalid fractions and pressures."""
    x = np.asarray(q, dtype=float)
    if not np.isfinite(pressure_pa) or pressure_pa <= 0 or not np.all((x >= 0) & (x < 1)):
        raise ValueError("invalid specific humidity or pressure")
    return np.asarray(pressure_pa * x / (EPSILON + (1 - EPSILON) * x))


def relative_humidity(k: ArrayLike, q: ArrayLike, pressure_pa: float) -> Values:
    """Unclipped RH fraction. Raise ValueError on invalid K, mass fraction or pressure."""
    return np.asarray(vapor_pa(q, pressure_pa) / saturation_pa(k))


def dew_point_k(partial_pa: float) -> float:
    """Invert liquid saturation in K. Raise ValueError if no warm dew point exists."""
    return float(brentq(lambda t: float(saturation_pa(t)) - partial_pa, 273.15, 373.15))


def latent_heat(k: ArrayLike) -> Values:
    """FAO latent heat in J/kg. Raise ValueError outside the warm range."""
    return np.asarray(2.501e6 - 2361 * (_warm(k) - 273.15))
