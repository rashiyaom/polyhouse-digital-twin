"""Local x across width/y along ridge to global east/north/up; angles in rad."""

import math

import numpy as np
from numpy.typing import NDArray


def to_global(points: NDArray[np.float64], azimuth_rad: float) -> NDArray[np.float64]:
    """Rotate SI coordinates clockwise from north; reject nonfinite/malformed input."""
    p = np.asarray(points, dtype=float)
    if p.shape[-1:] != (3,) or not np.all(np.isfinite(p)) or not math.isfinite(azimuth_rad):
        raise ValueError("finite (...,3) coordinates and azimuth required")
    c, s = math.cos(azimuth_rad), math.sin(azimuth_rad)
    return np.asarray(
        p @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float), dtype=np.float64
    )


def to_local(points: NDArray[np.float64], azimuth_rad: float) -> NDArray[np.float64]:
    """Invert geographic rotation, retaining SI m; invalid inputs raise ValueError."""
    return to_global(points, -azimuth_rad)
