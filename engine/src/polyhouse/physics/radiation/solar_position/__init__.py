"""SPA and forcing. See docs/{mathematical_models,assumptions}/phase_03_radiation.md."""

import math
from datetime import UTC, datetime
from typing import Any

import numpy as np
import pandas as pd
import pvlib

from polyhouse.core.models.light import Clear, Light, Site
from polyhouse.geometry.orientation.transform import to_local


def _instant(timestamp: str) -> pd.DatetimeIndex:
    dt = datetime.fromisoformat(timestamp)
    if dt.tzinfo is None or "T" not in timestamp:
        raise ValueError("ISO timestamp with UTC offset required")
    return pd.DatetimeIndex([dt.astimezone(UTC)])


def position(site: Site, timestamp: str, azimuth_rad: float) -> dict[str, Any]:
    """Return apparent SPA angles in rad and unit vectors toward the sun. Reject naive time."""
    row = pvlib.solarposition.spa_python(
        _instant(timestamp),
        site.latitude_deg,
        site.longitude_deg,
        altitude=site.elevation_m,
        pressure=site.pressure_pa,
        temperature=site.temperature_k - 273.15,
        delta_t=site.delta_t_s,
    ).iloc[0]
    az = math.radians(row.azimuth)
    z = math.radians(row.apparent_zenith)
    v = np.array([math.sin(z) * math.sin(az), math.sin(z) * math.cos(az), math.cos(z)])
    return {
        "azimuth_rad": az,
        "zenith_rad": z,
        "elevation_rad": math.pi / 2 - z,
        "global_vector": v.tolist(),
        "local_vector": to_local(v, azimuth_rad).tolist(),
    }


def forcing(c: Light, azimuth_rad: float, timestamp: str | None = None) -> dict[str, Any]:
    """Resolve W/m² components. Reject inconsistent measurements or time substitution."""
    w = c.weather
    time = timestamp or c.timestamp
    r = position(c.site, time, azimuth_rad)
    mu = max(0.0, r["global_vector"][2]) if r["elevation_rad"] > 0 else 0.0
    if isinstance(w, Clear):
        ghi = dni = dhi = 0.0
        if mu > 0:
            zen = math.degrees(r["zenith_rad"])
            air = pvlib.atmosphere.get_absolute_airmass(
                pvlib.atmosphere.get_relative_airmass(zen), c.site.pressure_pa
            )
            extra = float(pvlib.irradiance.get_extra_radiation(_instant(time)).iloc[0])
            sky = pvlib.clearsky.ineichen(
                zen, air, w.linke_turbidity, c.site.elevation_m, dni_extra=extra
            )
            ghi, dni, dhi = (float(sky[k]) for k in ("ghi", "dni", "dhi"))
    else:
        if time != c.timestamp:
            raise ValueError("cannot shift a measured sample")
        ghi, dni, dhi = w.ghi_w_m2, w.dni_w_m2, w.dhi_w_m2
        if not mu and any((ghi, dni, dhi)):
            raise ValueError("night inputs must be zero")
        if abs(ghi - dhi - dni * mu) > w.uncertainty_w_m2:
            raise ValueError("GHI closure exceeds supplied uncertainty")
    if not all(math.isfinite(x) and x >= 0 for x in (ghi, dni, dhi)):
        raise ValueError("invalid irradiance")
    return dict(
        **r,
        mode=w.mode,
        source=w.source,
        ghi_w_m2=ghi,
        dni_w_m2=dni,
        dhi_w_m2=dhi,
        closure_w_m2=ghi - dhi - dni * mu,
    )
