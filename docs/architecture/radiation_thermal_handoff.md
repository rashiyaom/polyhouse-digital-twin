# V0.3 radiation to thermal interface

Consume only a completed `1.0.0-light` run after `polyhouse validate-light --run RUN`.
Match the case, UTC instant and mesh to the receiving model. Keep the original
global east/north/up coordinates and physical IDs in `mesh/groups.json`.
A changed mesh needs conservative remapping and another integral check.

Read the units and locations in `summary.json` and arrays in `fields/light.npz`
with pickle disabled. The corresponding `fields/triangle.vtu` and
`fields/tetra.vtu` carry the same spatial data for inspection.

| Array | Mapping and use |
|---|---|
| triangle_index, face_region, area_m2 | Zero-based indices into the triangle block of mesh/mesh.vtu, physical ID and true area. Internal canopy interfaces excluded. |
| roof_flux_w_m2, walls_flux_w_m2, ground_flux_w_m2, net_flux_w_m2, structure_flux_w_m2 | First-pass absorbed power per face area, positive into that material. Net and strip share parent geometry. |
| surface_flux_w_m2 | Sum of the five channels. Use once if lumping all layers on each face. |
| cell_region, volume_m3, source_w_m3 | Tetrahedron block order, physical ID, cell volume and positive canopy absorption per volume. Air source is zero. |
| plane_x_m, plane_y_m and crop_, top_, ground_ irradiances | Local horizontal diagnostic grids. Exclude from source terms. |

Use either individual face channels or the total. For separate thermal
nodes assign absorption to the corresponding material. Leaf absorption
belongs to the crop budget. Its sensible and latent partition remains open.
Do not add incident light, transmitted power, PPFD, row totals, reflected
or escaped power as heat. Future time integration of power in W over
seconds gives J. This export represents a single instant.

Check Σ flux × area against each component and Σ source × volume against
each row and total canopy in `power_w` and `row_absorbed_w`. Compare watts
using max(10⁻⁸ W, 10⁻¹⁰ × larger absolute power), or stricter configured
values, for floating-point accumulation. Validation also checks hashes,
schema, field shapes, finite nonnegative values, component sums, physical
IDs and the [global balance](../mathematical_models/phase_03_radiation.md).
Local sampling limits remain in the [report](../../validation/reports/phase_03_verification.md).
