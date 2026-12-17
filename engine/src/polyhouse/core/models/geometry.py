"""Validated SI geometry inputs; see docs/assumptions/phase_01_geometry.md."""

from math import hypot, isfinite
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Positive = Annotated[float, Field(gt=0)]
Nonnegative = Annotated[float, Field(ge=0)]


class StrictModel(BaseModel):
    """Reject unknown parameters and nonfinite quantities (SI unless suffixed)."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)


class Structure(StrictModel):
    """Even-span gable dimensions in m; invalid dimensions raise ValueError."""

    roof_type: Literal["gable"] = "gable"
    length_m: Positive
    width_m: Positive
    eave_height_m: Positive
    ridge_height_m: Positive

    @model_validator(mode="after")
    def valid_ridge(self) -> Self:
        """Require a nondegenerate sloped roof, in m."""
        if self.ridge_height_m <= self.eave_height_m:
            raise ValueError("ridge_height_m must exceed eave_height_m")
        if not isfinite(self.volume_m3) or self.volume_m3 <= 0:
            raise ValueError("unrepresentable enclosed volume")
        return self

    @property
    def volume_m3(self) -> float:
        """Analytical enclosed volume in m³, including canopy fluid."""
        return self.length_m * self.width_m * (self.eave_height_m + self.ridge_height_m) / 2


class Vent(StrictModel):
    """Rectangular area-controlled patch; u along ridge, v up wall/slope, in m."""

    vent_id: Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]*$")]
    parent_surface: Literal["side_left", "side_right", "roof_left", "roof_right"]
    vent_type: Literal["area_controlled"] = "area_controlled"
    u_m: Nonnegative
    v_m: Nonnegative
    width_m: Positive
    height_m: Positive
    opening_fraction: Annotated[float, Field(ge=0, le=1)]


class Canopy(StrictModel):
    """Parallel porous row boxes in m; spacing is clear gap, stage is metadata."""

    number_of_rows: Annotated[int, Field(gt=0, strict=True)]
    row_width_m: Positive
    row_length_m: Positive
    row_spacing_m: Positive
    canopy_height_m: Positive
    stage: Annotated[str, Field(min_length=1)]
    x_m: Nonnegative
    y_m: Nonnegative

    def boxes(self) -> list[tuple[float, float, float, float, float, float]]:
        """Return OCC box origin and extents, all in m."""
        return [
            (
                self.x_m + i * (self.row_width_m + self.row_spacing_m),
                self.y_m,
                0.0,
                self.row_width_m,
                self.row_length_m,
                self.canopy_height_m,
            )
            for i in range(self.number_of_rows)
        ]


class GeometryCase(StrictModel):
    """Geometry-only SI case. Cross-field violations raise ValueError."""

    schema_version: Literal["1.0.0-geometry"] = "1.0.0-geometry"
    case_id: Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")]
    units_system: Literal["SI"] = "SI"
    coordinate_system: Literal["cartesian_3d_right_handed_z_up"] = "cartesian_3d_right_handed_z_up"
    structure: Structure
    azimuth_rad: float = 0.0
    canopy: Canopy | None = None
    vents: list[Vent] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_layout(self) -> Self:
        """Reject duplicate, overlapping and out-of-parent vent rectangles (m)."""
        s = self.structure
        if any(v.vent_id.endswith(("_closed", "_interface")) for v in self.vents):
            raise ValueError("reserved vent identifier suffix: _closed or _interface")
        if self.canopy:
            rows = self.canopy
            if (
                rows.x_m
                + rows.number_of_rows * rows.row_width_m
                + (rows.number_of_rows - 1) * rows.row_spacing_m
                >= s.width_m
            ):
                raise ValueError("canopy rows exceed house width")

            def roof(px: float) -> float:
                return s.eave_height_m + (s.ridge_height_m - s.eave_height_m) * (
                    1 - abs(2 * px / s.width_m - 1)
                )

            for x, y, z, w, l, h in self.canopy.boxes():
                if (
                    x + w >= s.width_m
                    or x <= 0
                    or y <= 0
                    or y + l >= s.length_m
                    or h >= min(roof(x), roof(x + w))
                ):
                    raise ValueError("canopy must lie strictly inside walls and roof")
        if len({v.vent_id for v in self.vents}) != len(self.vents):
            raise ValueError("vent identifiers must be unique")
        for i, v in enumerate(self.vents):
            height = (
                s.eave_height_m
                if v.parent_surface.startswith("side")
                else hypot(s.width_m / 2, s.ridge_height_m - s.eave_height_m)
            )
            if v.u_m + v.width_m > s.length_m or v.v_m + v.height_m > height:
                raise ValueError(f"vent {v.vent_id} outside parent surface")
            for b in self.vents[:i]:
                if (
                    v.parent_surface == b.parent_surface
                    and v.u_m < b.u_m + b.width_m
                    and b.u_m < v.u_m + v.width_m
                    and v.v_m < b.v_m + b.height_m
                    and b.v_m < v.v_m + v.height_m
                ):
                    raise ValueError("vent rectangles overlap")
        return self
