# V0.3 shortwave equations

Use with the [input assumptions](../assumptions/phase_03_radiation.md),
[solver decision](../decisions/phase_00_radiation_solver.md) and
[verification results](../../validation/reports/phase_03_verification.md).

## Sun and incident light

Convert the offset-aware instant to UTC. Use [NREL SPA](https://docs.nrel.gov/docs/fy08osti/34302.pdf)
via [pvlib](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.solarposition.spa_python.html)
with site elevation, pressure, air temperature and ΔT. For apparent zenith Z
and clockwise azimuth A from true north, elevation is π/2 − Z. In east,
north, up coordinates the unit vector **toward** the sun is
`d = (sin Z sin A, sin Z cos A, cos Z)`. Apply the existing Phase 01
`to_local` rotation by the case azimuth. Rays propagate along −d.
The reverse trace from a receiver uses +d.

Use simultaneous measured components or the theoretical [Ineichen model](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.clearsky.ineichen.html)
with apparent zenith, pressure-corrected air mass, extraterrestrial
irradiance, elevation and Linke turbidity. Require
`GHI = DHI + DNI max(0,cos Z)` within the supplied measured closure allowance
in W/m². The beam uses DNI. No GHI decomposition or extra GHI source.
For a sun at or below the horizon use zero shortwave.

Assume sky radiance DHI/π in W/(m² sr). Midpoints in cos Z over [0,1]
and azimuth over [0,2π) give N equal solid angles 2π/N. Each direction
has normal weight w = 2 DHI/N in W/m². The sum of w times the vertical
cosine is DHI exactly in real arithmetic. For an unobstructed planar
receiver with outward normal n the continuous sky term is
`DHI (1 + n_z)/2`. This gives an independent envelope integral.

## Optical paths

The gable is a convex intersection of seven half spaces n·p ≤ b.
From position p, take the minimum (b − n·p)/(n·d) over outward-facing
planes. This vectorized intersection has constant plane count. Side vents
use local length and height, roof vents use length and slope distance from
the eave. The open fraction starts at the lower edge. Check exterior
subtriangle classifications against the mesh patches. Openings transmit
unity. A solid structural strip replaces the roof stack on its footprint.

For incidence cosine μ > 0 apply an [ASHRAE incident-angle modifier](https://pvlib-python.readthedocs.io/en/v0.11.1/reference/generated/pvlib.iam.ashrae.html)
to normal transmissivity τ. Use T = τ max(0, 1 − b(1/μ − 1)),
A = α, R = 1 − T − A, assigning angular losses to reflection.
Here b is the layer slope parameter. Normal τ + ρ + α must equal 1
within 10⁻¹² for input roundoff, with each fraction in [0,1].
For exterior net then cover, total T = TₙT꜀, net absorption = Aₙ,
cover absorption = TₙA꜀ and first-pass reflection = Rₙ + TₙR꜀.
Reverse the order on exit. Reflections terminate at their first event.

For uniform rows of height H, LAD = LAI/H in m² leaf per m³ canopy.
Use projected area factor G and extinction β = G LAD in m⁻¹.
Intersect the ray with each finite row box by clipping its parameter
interval against all three slabs. For path length ℓ the uncollided
fraction is exp(−βℓ), a [Beer–Lambert path model](https://capsis.cirad.fr/capsis/help_en/samsaralight).
The absorbed fraction is a[1 − exp(−βℓ)] for intercepted absorptance a.
Carry only the uncollided fraction to the next row in propagation order.

## Fields and conservative sources

At tetrahedron centres and horizontal plane midpoints, let tᵢ include
entry optics and all row lengths to the receiver. Horizontal irradiance
is Σ wᵢ dᵢ,z tᵢ in W/m², separated into direct and sky contributions.
Scalar irradiance Φ = Σ wᵢ tᵢ omits the projection. A binary shadow marks
direct structural occlusion. Plane statistics use equal-area points,
with uniformity minimum/mean undefined for zero mean. Optional gray
estimates are PAR = f × horizontal irradiance, PPFD = κ × PAR.

Independently subdivide each incoming triangle of area S into q²
equal-area triangles. Each centroid launches w S max(0,n·d)/q² W.
Accumulate entry, row and receiving-patch watts along each path.
Distribute inside absorption over receiving faces in proportion to
reverse-traced intercepted watts, normalized separately per patch and
component. Add external deposition and divide by face area. For each row
scale the cell shape s = β a Φ by P_row / Σ(s V) to obtain W/m³.
Fail on positive power without a resolved receiver. These projections
conserve integral power while retaining sampling error in local fields.

The budget in watts is

```text
incident = exterior reflection + escape + unresolved interior reflection
         + roof + walls + net + structure + ground + canopy absorption
```

Entry transmission is an intermediate subtotal. Interior reflections
include unabsorbed interception by leaves. The [thermal interface](../architecture/radiation_thermal_handoff.md)
specifies integration and the roundoff tests.
