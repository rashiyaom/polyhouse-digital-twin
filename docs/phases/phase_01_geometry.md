# Phase 01 — Geometry & Meshing

**Status:** Reserved (Not Started)

## Objectives
1. Implement parametric 3D polyhouse geometry generation (`polyhouse.geometry`).
2. Implement computational domain meshing, local refinement, boundary tagging, and mesh quality checks (`polyhouse.meshing`).

## Scope
- Structural shapes (Quonset, Gothic, Even-span Gable, Sawtooth, Multispan) and roof profiles.
- Vent geometries (side roll-up, roof ridge, gable, screened flaps) with parameterized opening percentages.
- Geographic orientation and azimuth rotation transforms.
- Exterior wind-tunnel domain sizing (fetch, lateral, and height clearances per CFD best practices).
- Mesh refinement zones near vents, cladding, ground, and crop canopy volume.

## Acceptance Criteria
- Watertight geometry and consistent named boundary patches (`ground`, `cladding_roof`, `vent_opening`, `canopy_zone`, `inlet_farfield`, etc.).
- Mesh metadata conforms to `contracts/mesh.schema.json`.
- Quality metrics (skewness, non-orthogonality, aspect ratio) verified by unit tests in `tests/unit/geometry/` and `tests/unit/meshing/`.
