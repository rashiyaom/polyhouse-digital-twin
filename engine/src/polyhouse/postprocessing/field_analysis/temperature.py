"""Spatial diagnostics for tetrahedron-centred dry air temperature."""

import numpy as np
from numpy.typing import NDArray


def hotspots(
    temperature: NDArray[np.float64], volume: NDArray[np.float64], centres: NDArray[np.float64]
) -> dict[str, float | int]:
    """Return K and global m for hottest cell (first VTU index on ties). Reject bad arrays."""
    if (
        temperature.ndim != 1
        or not temperature.size
        or temperature.shape != volume.shape
        or centres.shape != (temperature.size, 3)
        or np.any(volume <= 0)
        or np.any(temperature <= 0)
        or not all(np.all(np.isfinite(v)) for v in (temperature, volume, centres))
    ):
        raise ValueError("invalid cell temperatures, volumes or coordinates")
    i = int(np.argmax(temperature))
    x, y, z = centres[i]
    return {
        "min_k": float(np.min(temperature)),
        "mean_k": float(np.average(temperature, weights=volume)),
        "max_k": float(temperature[i]),
        "cell_index": i,
        "x_m": float(x),
        "y_m": float(y),
        "z_m": float(z),
    }
