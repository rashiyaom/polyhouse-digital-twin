"""Isothermal verification inputs; docs/assumptions/phase_02_airflow.md defines scope."""

import math
import re
from typing import Annotated, Literal, Self

import numpy as np
from pydantic import Field, model_validator

from polyhouse.core.models.geometry import Positive, StrictModel
from polyhouse.geometry.orientation.transform import to_local


class Wind(StrictModel):
    """Meteorological wind metadata. Speed in m/s, north-clockwise FROM angle in rad."""

    speed_m_s: Annotated[float, Field(ge=0)]
    from_rad: Annotated[float, Field(ge=0, lt=2 * math.pi)]
    reference_height_m: Positive

    def local_velocity(self, azimuth_rad: float) -> list[float]:
        """Transform to Phase 01 axes in m/s. Reject nonfinite orientation."""
        vector = -self.speed_m_s * np.array([math.sin(self.from_rad), math.cos(self.from_rad), 0.0])
        return [float(v) for v in to_local(vector, azimuth_rad)]


class ReservoirCoefficients(StrictModel):
    """User-supplied effective pressure coefficients for one design, bearing and height."""

    case_sha256: Annotated[str, Field(pattern="^[a-f0-9]{64}$")]
    local_from_rad: Annotated[float, Field(ge=0, lt=2 * math.pi)]
    reference_height_m: Positive
    values: dict[str, float]


class AirflowSettings(StrictModel):
    """Explicit SI flow verification parameters; invalid inputs raise ValueError.

    Reservoir gauge pressures in Pa require prescribed values or matching supplied coefficients.
    Every parameter's units and rationale are carried in the source configuration.
    """

    schema_version: Literal["1.0.0-airflow-verification"]
    purpose: Literal["prescribed_pressure_numerical_verification", "supplied_pressure_coefficients"]
    coefficients: ReservoirCoefficients | None = None
    wind: Wind | None = None
    model: Literal["laminar", "kEpsilon"]
    turbulence_intensity: Annotated[float, Field(gt=0, lt=1)] | None = None
    turbulence_length_m: Positive | None = None
    turbulence_relaxation: Annotated[float, Field(gt=0, le=1)] | None = None
    density_kg_m3: Positive
    dynamic_viscosity_pa_s: Positive
    reference_pressure_pa: Positive
    vent_pressures_pa: dict[str, float]
    max_iterations: Annotated[int, Field(ge=2)]
    timeout_s: Positive
    linear_tolerance: Positive
    pressure_relaxation: Annotated[float, Field(gt=0, le=1)]
    velocity_relaxation: Annotated[float, Field(gt=0, le=1)]
    nonorthogonal_limiter: Annotated[float, Field(gt=0, le=1)] | None = None
    nonorthogonal_correctors: Annotated[int, Field(ge=0)]
    residual_tolerance: Positive
    mass_absolute_tolerance_kg_s: Positive
    mass_relative_tolerance: Annotated[float, Field(gt=0, lt=1)]
    stability_window: Annotated[int, Field(ge=2)]
    stability_relative_tolerance: Annotated[float, Field(gt=0, lt=1)]
    stability_absolute_tolerance_m3_s: Positive
    stagnant_threshold_m_s: Positive
    crop_height_m: Positive
    laminar_reynolds_limit: Positive
    provenance: dict[str, dict[str, str]]

    @property
    def kinematic_viscosity_m2_s(self) -> float:
        """Return nu=mu/rho in m²/s."""
        return self.dynamic_viscosity_pa_s / self.density_kg_m3

    def resolve_pressures(self, case_sha256: str, azimuth_rad: float) -> "AirflowSettings":
        """Return imposed reservoir gauge pressures (Pa). Reject mismatched wind data."""
        cp = self.coefficients
        if cp is None:
            return self
        wind = self.wind
        if wind is None or case_sha256 != cp.case_sha256:
            raise ValueError("coefficients require matching geometry and wind")
        if wind.reference_height_m != cp.reference_height_m:
            raise ValueError("wind and coefficient reference height differ")
        difference = math.remainder(wind.from_rad - azimuth_rad - cp.local_from_rad, 2 * math.pi)
        if abs(difference) > 8 * math.ulp(2 * math.pi):
            raise ValueError("no coefficients for this local wind direction")
        q = 0.5 * self.density_kg_m3 * wind.speed_m_s * wind.speed_m_s
        data = self.model_dump()
        data.update(
            purpose="prescribed_pressure_numerical_verification",
            coefficients=None,
            vent_pressures_pa={name: q * v for name, v in cp.values.items()},
        )
        return AirflowSettings.model_validate(data)

    @model_validator(mode="after")
    def coherent(self) -> Self:
        """Require complete provenance, safe patch names and an attainable history window."""
        if self.purpose == "supplied_pressure_coefficients":
            if not self.coefficients or not self.wind or self.vent_pressures_pa:
                raise ValueError("provide wind and coefficients without prescribed pressures")
            forcing = self.coefficients.values
        else:
            if self.coefficients:
                raise ValueError("unexpected coefficients for prescribed pressures")
            forcing = self.vent_pressures_pa
        if not forcing or any(
            not re.fullmatch(r"vent_[A-Za-z][A-Za-z0-9_]*", name)
            or name.endswith(("_closed", "_interface"))
            for name in forcing
        ):
            raise ValueError("explicit valid open-vent pressure names are required")
        if self.stability_window > self.max_iterations:
            raise ValueError("stability window exceeds maximum iterations")
        turbulence = (
            self.turbulence_intensity,
            self.turbulence_length_m,
            self.turbulence_relaxation,
        )
        if any((v is not None) != (self.model == "kEpsilon") for v in turbulence):
            raise ValueError("specify intensity, length and relaxation only for kEpsilon")
        if self.model == "kEpsilon" and len(set(forcing.values())) < 2:
            raise ValueError("RANS requires a nonzero pressure scale")
        units = {
            "wind": "m/s, rad, m",
            "coefficients": "1, rad, m",
            "density_kg_m3": "kg/m^3",
            "dynamic_viscosity_pa_s": "Pa s",
            "vent_pressures_pa": "Pa",
            "reference_pressure_pa": "Pa",
            "timeout_s": "s",
            "mass_absolute_tolerance_kg_s": "kg/s",
            "stability_absolute_tolerance_m3_s": "m^3/s",
            "stagnant_threshold_m_s": "m/s",
            "crop_height_m": "m",
            "turbulence_length_m": "m",
        }
        excluded = {"schema_version", "purpose", "model", "provenance"}
        for name in type(self).model_fields.keys() - excluded:
            if getattr(self, name) is None:
                continue
            record = self.provenance.get(name, {})
            if record.get("units") != units.get(name, "1"):
                raise ValueError(f"unexpected units for {name}")
            if not all(record.get(key) for key in ("units", "source", "notes")):
                raise ValueError(f"missing units/source/notes for {name}")
        return self
