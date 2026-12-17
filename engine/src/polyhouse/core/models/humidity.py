"""Strict dry-to-moist snapshot inputs. See docs/assumptions/phase_05_humidity.md."""

from typing import Annotated

from pydantic import Field

from polyhouse.core.models.geometry import Positive, StrictModel
from polyhouse.core.models.thermal import Fraction, Text


class Humidity(StrictModel):
    """SI exchange controls. Raise ValueError for invalid intervals and provenance."""

    outdoor_rh: Annotated[float, Field(ge=0, le=1)]
    soil_wet_fraction: Annotated[float, Field(ge=0, le=1)]
    leaf_boundary_s_m: Positive
    speed_floor_m_s: Positive
    stomatal_min_s_m: Positive
    par_half_w_m2: Positive
    vpd_half_pa: Positive
    max_iterations: Annotated[int, Field(ge=1)]
    relaxation: Fraction
    mass_limit_kg_s: Annotated[float, Field(gt=0, le=1e-10)]
    units: Text
    source: Text
    notes: Text
