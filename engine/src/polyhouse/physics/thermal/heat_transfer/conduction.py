"""Analytical reference. See docs/{mathematical_models,assumptions}/phase_04_conduction.md."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import fsum, isfinite


@dataclass(frozen=True)
class Layer:
    """Uniform solid in m, W/(m K) and W/m³. Invalid SI inputs raise ValueError."""

    thickness_m: float
    conductivity_w_m_k: float
    generation_w_m3: float = 0.0

    def __post_init__(self) -> None:
        for value in (self.thickness_m, self.conductivity_w_m_k):
            if not isfinite(value) or value <= 0:
                raise ValueError("positive finite thickness and conductivity required")
        if not isfinite(self.generation_w_m3):
            raise ValueError("finite volumetric heat source required")


@dataclass(frozen=True)
class SlabResult:
    """Face K, right-sided +x fluxes and net heat surplus in W/m². No validation."""

    temperature_k: tuple[float, ...]
    flux_w_m2: tuple[float, ...]
    residual_w_m2: float


def slab(
    layers: Sequence[Layer],
    left_k: float,
    right_k: float,
    *,
    interface_w_m2: Sequence[float] | None = None,
) -> SlabResult:
    """Solve steady 1D conduction with fixed end K and internal sheet loads in W/m².

    Flux at an internal interface includes its sheet load. The last value is
    the exiting flux. Raise ValueError for invalid inputs or nonphysical face K.
    """
    if not layers or any(not isfinite(t) or t <= 0 for t in (left_k, right_k)):
        raise ValueError("require layers and positive finite boundary temperatures in K")
    sheets = (0.0,) * (len(layers) - 1) if interface_w_m2 is None else tuple(interface_w_m2)
    if len(sheets) != len(layers) - 1 or not all(map(isfinite, sheets)):
        raise ValueError("one finite heat load per internal interface required")

    resistance = [s.thickness_m / s.conductivity_w_m_k for s in layers]
    heat = [s.thickness_m * s.generation_w_m3 for s in layers]
    # Flux rises linearly across a generating layer and jumps at a sheet.
    offsets = [0.0]
    for generated, sheet in zip(heat, (*sheets, 0.0), strict=True):
        offsets.append(offsets[-1] + generated + sheet)
    extra_drop = fsum(r * (offsets[i] + heat[i] / 2) for i, r in enumerate(resistance))
    inlet = (left_k - right_k - extra_drop) / fsum(resistance)
    flux = tuple(inlet + offset for offset in offsets)
    temperatures = [left_k]
    for i, r in enumerate(resistance[:-1]):
        temperatures.append(temperatures[-1] - r * (flux[i] + heat[i] / 2))
    temperatures.append(right_k)
    if any(not isfinite(t) or t <= 0 for t in temperatures):
        raise ValueError("invalid interface temperature")
    # Recover boundary fluxes independently from the prescribed end temperatures.
    left = (left_k - temperatures[1]) / resistance[0] - heat[0] / 2
    right = (temperatures[-2] - right_k) / resistance[-1] + heat[-1] / 2
    residual = fsum((left, *heat, *sheets, -right))
    return SlabResult(tuple(temperatures), flux, residual)
