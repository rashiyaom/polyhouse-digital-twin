# Geometry and mesh handoff to CFD

The Phase 01 output is a verified single-span gable interior in SI metres,
with tetrahedral fluid cells and named triangular boundary patches. It is
available for CFD adapter integration through the exported contracts. A
solver-specific import has not yet been exercised in this repository.

## Acceptance before import

From the repository root, validate the selected completed volume run.

```sh
engine/.venv/bin/polyhouse validate-mesh --run run_000001
```

This command recomputes geometry and mesh checks, verifies input and native
mesh hashes, and compares the native and exported meshes. It rejects
geometry-only runs, failed runs, changed input snapshots, invalid topology
and failed configured quality limits. A zero exit status verifies the
recorded Phase 01 requirements for that run.

The three stored baseline runs were revalidated for this handoff. Each
has one connected fluid domain and a total mesh volume of 288 m³. The
coarse, medium and fine meshes contain 4,502, 10,388 and 31,363 tetrahedra.
The measured quality limits and their provisional rationale are documented
in [the assumptions](../assumptions/phase_01_geometry.md).

## Files and interpretation

Paths below are relative to the selected run directory.

| File | Consumer responsibility |
| --- | --- |
| `inputs/case.json` | Read the exact design and geographic orientation. Mesh coordinates already include the azimuth rotation. Do not rotate them again. |
| `mesh/mesh.msh` | Import the Gmsh volume mesh, its surface triangles and physical groups. Gmsh entity tags and physical IDs are distinct. |
| `mesh/mesh.vtu` and `mesh/mesh.groups.json` | Import the alternative interchange mesh with cell data `physical_id`. Preserve the sidecar mapping from names to dimension and ID. |
| `mesh/metadata.json` | Validate against the geometry branch of `contracts/mesh.schema.json`. Use the group dimension to distinguish surfaces from volumes. |
| `manifest.json` and `diagnostics/quality.json` | Retain provenance, exact versions and measured geometric quality when preparing solver inputs. |

Use physical group names as the semantic interface. Numeric IDs may differ
between designs. The volume group `air_domain` covers the surrounding fluid.
Each `canopy_row_N` is an additional fluid subdomain. Their union is the
complete interior. Importing only `air_domain` would exclude crop-row fluid.

The exterior surface groups are `ground`, `roof`, `sidewalls`, `endwalls`,
open `vent_ID` patches and closed `vent_ID_closed` patches. Zero-area patches
are absent. A fully closed vent has only its closed patch. The geometry does
not assign inlet or outlet flow directions. Those depend on later boundary
conditions and the flow solution.

Each `canopy_row_N_interface` is internal and shared by the corresponding
canopy volume and surrounding air. It must retain fluid continuity. Canopy
bottoms belong to the exterior ground. Surface triangle winding is not a
guarantee of the outward normal required by a CFD discretization. Determine
owner/neighbour relationships and orient face normals using adjacent cells.

## Scope of readiness

Phase 01 verifies enclosed geometry, analytical areas and volumes, conformal
interfaces, positive cell volumes, connected topology, boundary coverage,
configured quality screens and export integrity. The native MSH and VTU
round trip has been executed with meshio. A selected CFD adapter still needs
an import test that preserves coordinates, cells, regions and boundary names,
plus any mesh checks required by its numerical method.

The current interior has no external wind domain or far-field patches.
Its suitability for a specific ventilation model depends on how that model
supplies vent boundary conditions. No physical prediction accuracy, residual
convergence, conservation closure or solution-based mesh independence is
claimed. Those checks require the subsequent physics solvers.
