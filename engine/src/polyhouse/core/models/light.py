"""Strict instantaneous SI inputs. See docs/assumptions/phase_03_radiation.md."""

from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from polyhouse.core.models.geometry import Nonnegative, Positive, StrictModel

Fraction = Annotated[float, Field(ge=0, le=1)]
Label = Annotated[str, Field(min_length=1, pattern=r"\S")]


class Site(StrictModel):
    """SPA inputs in degrees, m, Pa, K and s. Invalid domains raise ValueError."""

    latitude_deg: Annotated[float, Field(ge=-90, le=90)]
    longitude_deg: Annotated[float, Field(ge=-180, le=180)]
    elevation_m: float
    pressure_pa: Positive
    temperature_k: Positive
    delta_t_s: float


class Clear(StrictModel):
    """Theoretical Ineichen inputs. Invalid turbidity raises ValueError."""

    mode: Literal["clear_sky"]
    source: Label
    linke_turbidity: Annotated[float, Field(ge=1)]


class Measured(StrictModel):
    """Contemporaneous components and stated closure allowance in W/m². Reject negatives."""

    mode: Literal["measured"]
    source: Label
    ghi_w_m2: Nonnegative
    dni_w_m2: Nonnegative
    dhi_w_m2: Nonnegative
    uncertainty_w_m2: Nonnegative


class Layer(StrictModel):
    """Broadband normal-incidence fractions and IAM slope. Reject non-conserving input."""

    tau: Fraction
    rho: Fraction
    alpha: Fraction
    b: Nonnegative

    @model_validator(mode="after")
    def closes(self) -> Self:
        """Check dimensionless optical closure to input roundoff. Raise ValueError on mismatch."""
        if abs(self.tau + self.rho + self.alpha - 1) > 1e-12:
            raise ValueError("tau + rho + alpha must equal one")
        return self


class Crop(StrictModel):
    """Uniform row optics. LAI and leaf projection are dimensionless. Reject negative values."""

    species: Label
    stage: Literal["seedling", "growing", "mature"]
    lai: Nonnegative
    projection: Fraction
    intercepted_absorptance: Fraction


class Sampling(StrictModel):
    """Spatial and sky quadrature counts. Invalid counts raise ValueError."""

    across: Annotated[int, Field(ge=2)]
    sky_rings: Annotated[int, Field(ge=1)]
    sky_sectors: Annotated[int, Field(ge=4, multiple_of=4)]
    face_order: Annotated[int, Field(ge=1)]
    balance_relative: Annotated[float, Field(gt=0, le=1e-10)]
    balance_absolute_w: Annotated[float, Field(gt=0, le=1e-8)]


class Light(StrictModel):
    """Snapshot inputs. Reject missing provenance, invalid layers and ambiguous selections."""

    schema_version: Literal["1.0.0-light"]
    timestamp: Label
    site: Site
    weather: Annotated[Measured | Clear, Field(discriminator="mode")]
    cover: Literal["polyethylene", "polycarbonate"]
    materials: dict[str, Layer]
    shade_percent: Annotated[int, Field(ge=0, le=100)]
    shade_layers: dict[str, Layer]
    shade_placement: Literal["roof", "walls", "all"]
    structure_x_m: list[float] | None
    crop: Crop
    crop_plane_m: Positive
    par_fraction: Fraction | None
    photons_umol_per_j_par: Positive | None
    sampling: Sampling
    units: Literal[
        "SI; angles at input in deg; irradiance W/m^2; LAI, projection and optics dimensionless"
    ]
    source: Label
    notes: Label

    @model_validator(mode="after")
    def consistent(self) -> Self:
        """Validate opaque ground/strip and optical selections. Raise ValueError for missing data."""
        if not {self.cover, "ground", "structure"} <= self.materials.keys():
            raise ValueError("missing cover, ground or structure")
        if any(self.materials[k].tau for k in ("ground", "structure")):
            raise ValueError("ground and structure must be opaque")
        if str(self.shade_percent) not in self.shade_layers:
            raise ValueError("supply explicit net coefficients for nominal rating")
        if self.structure_x_m is not None and (
            len(self.structure_x_m) != 2 or not 0 <= self.structure_x_m[0] < self.structure_x_m[1]
        ):
            raise ValueError("expected ordered roof strip x bounds in m")
        if self.photons_umol_per_j_par is not None and self.par_fraction is None:
            raise ValueError("PPFD conversion requires PAR fraction")
        return self
