"""Leaf-area exchange. See docs/{mathematical_models,assumptions}/phase_05_humidity.md."""

import numpy as np

from polyhouse.core.models.humidity import Humidity
from polyhouse.core.models.thermal import Thermal
from polyhouse.physics.humidity.psychrometrics import (
    EPSILON,
    Values,
    latent_heat,
    saturation_pa,
    slope_pa_k,
    vapor_pa,
)


def transpiration(
    air_k: Values,
    q: Values,
    pressure_pa: float,
    par: Values,
    net: Values,
    speed: Values,
    c: Humidity,
    t: Thermal,
) -> Values:
    """Return kg/(m² leaf s) from PAR and net W/m², m/s and kg/kg. Reject invalid inputs."""
    if (
        np.any(par < 0)
        or np.any(speed < 0)
        or not all(np.all(np.isfinite(v)) for v in (par, net, speed))
    ):
        raise ValueError("invalid leaf inputs")
    deficit = np.maximum(saturation_pa(air_k) - vapor_pa(q, pressure_pa), 0.0)
    slope = slope_pa_k(air_k)
    heat = latent_heat(air_k)
    gamma = t.cp_j_kg_k * pressure_pa / (EPSILON * heat)
    ra = c.leaf_boundary_s_m / np.sqrt(np.maximum(speed, c.speed_floor_m_s))
    conductance = par / (par + c.par_half_w_m2) / (1 + deficit / c.vpd_half_pa) / c.stomatal_min_s_m
    # Conductance form stays defined in darkness (closed stomata).
    numerator = (slope * net + t.density_kg_m3 * t.cp_j_kg_k * deficit / ra) * conductance
    return np.asarray(
        np.maximum(0.0, numerator) / ((slope * conductance + gamma * (conductance + 1 / ra)) * heat)
    )
