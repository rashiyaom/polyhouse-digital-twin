"""SI ventilation accounting; see docs/mathematical_models/phase_02_airflow.md."""

import math
from pathlib import Path


def exchange_rates(
    fluxes_m3_s: list[float], volume_m3: float, density_kg_m3: float
) -> dict[str, float]:
    """Integrate outward face fluxes once; return exchange, ACH and mass error.

    Inputs may be signed face fluxes or separately resolved inflow/outflow sums.
    Net patch flux alone is insufficient for patches with mixed-direction flow.
    Raise ValueError for empty/nonfinite data or nonpositive volume/density.
    """
    if (
        not fluxes_m3_s
        or not all(math.isfinite(v) for v in [*fluxes_m3_s, volume_m3, density_kg_m3])
        or min(volume_m3, density_kg_m3) <= 0
    ):
        raise ValueError("finite fluxes and positive volume/density required")
    inflow = math.fsum(max(-value, 0.0) for value in fluxes_m3_s)
    outflow = math.fsum(max(value, 0.0) for value in fluxes_m3_s)
    scale = max(inflow, outflow)
    exchange = (inflow + outflow) / 2
    return {
        "inflow_m3_s": inflow,
        "outflow_m3_s": outflow,
        "exchange_m3_s": exchange,
        "air_changes_per_hour": 3600 * exchange / volume_m3,
        "mass_imbalance_kg_s": density_kg_m3 * abs(outflow - inflow),
        "mass_imbalance_relative": abs(outflow - inflow) / scale if scale else 0.0,
    }


def crop_metrics(field: Path, height_m: float) -> dict[str, float]:
    """Return area-weighted horizontal speed statistics in m/s and domain gauge pressure range in Pa."""
    import numpy as np
    import pyvista as pv

    mesh = pv.read(field)
    section = mesh.slice(normal="z", origin=(0, 0, height_m)).compute_cell_sizes()
    weights = np.asarray(section.cell_data["Area"])
    speed = np.asarray(section.cell_data["speed_m_s"])
    mean = float(np.average(speed, weights=weights))
    sd = float(np.sqrt(np.average((speed - mean) ** 2, weights=weights)))
    return {
        "crop_mean_m_s": mean,
        "crop_std_m_s": sd,
        "crop_area_m2": float(np.sum(weights)),
        "pressure_range_pa": float(np.ptp(mesh.cell_data["pressure_gauge_pa"])),
    }
