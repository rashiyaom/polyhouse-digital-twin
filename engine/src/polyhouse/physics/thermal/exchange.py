"""Dry thermal physics. See docs/{assumptions,mathematical_models}/phase_04_thermal.md."""

import numpy as np
from numpy.typing import NDArray

from polyhouse.core.models.thermal import Thermal

Vector = NDArray[np.float64]


def radiation_coefficient(a: Vector, b: float, c: Thermal) -> Vector:
    """Secant conductance W/(m² K) between gray surfaces at positive K. Raise on invalid K."""
    if np.any(a <= 0) or b <= 0:
        raise ValueError("absolute temperatures required")
    return np.asarray(c.emissivity * c.sigma_w_m2_k4 * (a + b) * (a * a + b * b), dtype=float)


def stack_flux(z: Vector, area: Vector, mean_k: float, neutral_m: float, c: Thermal) -> Vector:
    """Outward Boussinesq vent mass rates in kg/s for face heights m and areas m²."""
    head = c.gravity_m_s2 * (mean_k - c.outside_k) / c.outside_k * (z - neutral_m)
    return np.asarray(
        c.density_kg_m3
        * c.discharge_coefficient
        * area
        * np.sign(head)
        * np.sqrt(2 * np.abs(head)),
        dtype=float,
    )
