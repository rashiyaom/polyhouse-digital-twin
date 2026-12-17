# Geometry conventions and verification limits

The [baseline](../../cases/baseline/README.md) is a deliberately specified
verification fixture. No survey uncertainty or crop properties were supplied.
All dimensions are in metres. All comparisons concern numerical consistency.

## Interior and orientation

The origin is the ground corner at the start of the left eave. In a right-handed
frame, x spans the width W, y follows the ridge along length L and z points up.
The floor is z = 0. The gable rises linearly from eave height H to ridge height R
at x = W/2. Require finite positive dimensions and R > H. The envelope encloses
L W (H + R)/2 m³. Ground, both sidewalls, both endwalls and both roof slopes
before vent partitioning have areas LW, 2LH, W(H + R) and
2L hypot(W/2, R − H) in m².

The case field `azimuth_rad` measures the direction of local +y clockwise
from true north. For angle a the east, north and up coordinates are
(x cos a + y sin a, −x sin a + y cos a, z). Negating a inverts this rigid
rotation. Local +y points north at zero and east at π/2. No map projection or
geodetic translation is applied. Tests use an absolute round-trip tolerance of
1e−12 m at metre scale to allow floating-point trigonometry. Gmsh's active
`Geometry.Tolerance` controls planar face classification before meshing.

## Openings and crop rows

Each `area_controlled` vent has a unique `vent_id`. The suffixes `_closed`
and `_interface` are reserved. Select `side_left`, `side_right`,
`roof_left` or `roof_right`. The lower corner is at `u_m` along +y and
`v_m` above the floor or upslope from the eave. Width follows +y and height
follows the surface. Enter percentage divided by 100 as `opening_fraction` f.
The lower f × height is open. Its true surface area is f × width × height,
including on a pitched roof. The upper remainder is closed. At f = 0 or 1
only the positive-area patch exists. The full rectangular footprints must
fit and cannot overlap. Leave positive residual cladding in both the roof
and sidewall groups. These patches close the computational surface. Future
flow direction remains unspecified. There is no screen, hinge or solid thickness.

The optional `canopy` starts at (`x_m`, `y_m`, 0). Rows run along +y.
`number_of_rows`, `row_width_m`, `row_length_m`, positive clear gap
`row_spacing_m`, `canopy_height_m` and a descriptive `stage` define
identical boxes. Each box clears walls and the local roof. A row of dimensions
w, l, h contributes wlh m³ of fluid and wl + 2h(w + l) m² of internal interface.
Its bottom is part of the ground. The row volumes plus surrounding air equal
the envelope volume. No leaf, drag, transpiration or thermal model is active.

## Numerical verification

The [profile file](../../configs/meshing/profiles.json) sets global and local
size targets in m. Gmsh uses a surface distance field and a threshold transition
from 0.15 to 1.5 m. Automatic regions include both parts of vents and the canopy
interfaces. Custom surface names can select ground, cladding or endwalls.
The targets guide an unstructured tessellation. They do not bound every edge.

The following provisional limits screen this planar, first-order verification
case. They carry no claim of suitability for a particular flow discretization.

| Quantity | Test and rationale |
| --- | --- |
| CAD and imported areas, regional and total volumes | Relative error ≤ 1e−8 against independent formulas. Planar faces introduce no curvature approximation. This margin accommodates kernel and summation roundoff at the tested scale. |
| Signed tetrahedral volume | det([b−a, c−a, d−a])/6 > 0 m³ for every cell. Inverted or collapsed cells fail. |
| Aspect ratio | Longest divided by shortest edge ≤ 10. This limits edge disparity to one order of magnitude. It cannot detect every flat cell alone. |
| Volume skewness | 1 − V / [8r³/(9√3)] ≤ 0.999 where r is circumradius. Require at least 0.1% of the regular tetrahedron volume on the same sphere to screen near-flat slivers. |
| Internal face non-orthogonality | Acute angle between face normal and adjacent cell-centroid connector ≤ 85°. This leaves 5° clearance from a tangential connector. A mesh with no internal face reports zero. |
| Topology | Each exterior face has one owner and one label. Every subdomain transition has two owners and a matching canopy interface. Reject duplicates, same-side owners, missing tags, nonmanifold faces and disconnected fluid cells. |

Quality statistics include every tetrahedron. The quality plots use 30 equal-width
bins for each observed range. The comparison shows the global y mid-plane at equal
scale. Cost is one wall-clock observation per profile covering CAD, meshing and
native file writing. Generation time excludes verification and plotting. No
solution-based error estimate, mesh independence, or physical validation follows.
