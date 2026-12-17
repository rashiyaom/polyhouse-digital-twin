# Phase 01 decision record · 2026-12-16

The project owner confirmed Phase 00 completion and directed implementation.
This checkout still marks it pending and lacks the signed solver evaluation,
reference datasets and finalized simulation interfaces. This decision records
only the V0.1 geometry choices. It does not approve a CFD or radiation solver.
No separate Greenzy problem statement was found in the checkout. The supplied
V0.1 brief and README define this milestone.

1. Validate the SI case with JSON Schema and Pydantic before calling Gmsh.
   Use the existing case, mesh and run contracts with a geometry variant so an
   interior design can be checked without invented weather or solver output.
   Keep the original simulation branches provisional. Canonical schemas and
   profile settings are linked into package resources and bundled in wheels.
2. Extrude an even-span gable in OpenCASCADE. Rotate the house and tools before
   Boolean fragmentation. The fragment map identifies surface patches and
   porous fluid rows even when Gmsh renumbers CAD entities. Keep roof generation
   separate from vent layout. Unsupported roof types fail at the case boundary.
3. Use Gmsh's single-threaded tetrahedral generation and integrated Netgen
   optimization. Store group names, dimensions, physical IDs and CAD entities.
   Numeric IDs are local to a run. A meshio VTU travels with its groups sidecar.
4. Verify the imported tessellation independently with NumPy. Preserve all
   errors and generation logs. Keep plotting in postprocessing. Geometry runs
   have no solver workspace, fields, convergence history or conservation results.

Additional roof families, exterior fetch, far-field boundaries and device-specific
flap mechanics require separate scope and evidence. The [Gmsh reference
manual](https://gmsh.info/doc/texinfo/) documents the mesher and OCC APIs.
