"""Thermal boundary inputs in SI. See docs/assumptions/phase_04_thermal.md."""

from typing import Annotated

from pydantic import Field

from polyhouse.core.models.geometry import Positive, StrictModel

Fraction = Annotated[float, Field(gt=0, le=1)]
Text = Annotated[str, Field(min_length=1, pattern=r"\S")]


class Thermal(StrictModel):
    """Positive SI properties and absolute K. Invalid inputs raise ValueError."""

    outside_k: Positive
    sky_k: Positive
    soil_k: Positive
    density_kg_m3: Positive
    cp_j_kg_k: Positive
    diffusivity_m2_s: Positive
    gravity_m_s2: Positive
    discharge_coefficient: Fraction
    inside_w_m2_k: Positive
    outside_w_m2_k: Positive
    leaf_w_m2_k: Positive
    cover_resistance_m2_k_w: Positive
    soil_resistance_m2_k_w: Positive
    emissivity: Fraction
    sigma_w_m2_k4: Positive
    relaxation: Fraction
    max_iterations: Annotated[int, Field(ge=1)]
    temperature_limit_k: Annotated[float, Field(gt=0, le=1e-7)]
    power_relative: Annotated[float, Field(gt=0, le=1e-8)]
    power_absolute_w: Annotated[float, Field(gt=0, le=1e-8)]
    mass_limit_kg_s: Annotated[float, Field(gt=0, le=1e-10)]
    units: Text
    source: Text
    notes: Text
