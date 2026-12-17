# Phase 01 — Geometry & Meshing

**Status** · V0.1 single-span interior verified. The broader phase remains open.
See the [evidence and exceptions](../../validation/reports/phase_01_verification.md).

## Final milestone and CFD handoff

Phase 01 delivers a functional, configurable virtual polyhouse with verified
geometry and computational mesh checks. Its exported volume cells, surface
patches and canopy regions provide the inputs for a CFD adapter. The
[CFD handoff](../architecture/geometry_mesh_handoff.md) defines that interface
and the limits of the verification evidence.

Airflow, heat, humidity and radiation accuracy belong to subsequent physics
phases. Solution convergence, conservation and solution-based mesh independence
cannot be established by geometric checks. A particular CFD solver must also
verify its import and its own mesh requirements before accepting the domain.

## Standalone use

Run from the repository root. The tested configuration uses Python 3.12 on Apple
Silicon, the project virtual environment and the committed uv dependency pins.
Python 3.11 uses a separate NumPy pin. A first install needs package access.
After installation the CLI uses local files. Gmsh needs its native shared library
and dependencies. The tested macOS wheels required no extra system packages.
On minimal Linux systems check for the GLU, OpenGL and X11 libraries required
by the Gmsh wheel. Interactive PyVista needs a display and OpenGL support.
Headless rendering uses Matplotlib Agg with PyVista mesh slicing.

```sh
uv sync --project engine --locked --inexact --extra dev
source engine/.venv/bin/activate
polyhouse validate-case --case cases/baseline/case.json
polyhouse generate-mesh --case cases/baseline/case.json --profile medium
polyhouse generate-mesh --case cases/baseline/case.json --profile coarse
polyhouse generate-mesh --case cases/baseline/case.json --profile fine
```

Use the printed directories. These examples assume an initially empty runs directory.

```sh
polyhouse inspect --run run_000001
polyhouse validate-mesh --run run_000001
polyhouse visualize --run run_000001 --mode mesh
polyhouse export --run run_000001 --output artifacts/runs/run_000001/mesh/export.vtu
polyhouse compare-profiles artifacts/runs/run_000002 artifacts/runs/run_000001 artifacts/runs/run_000003
polyhouse generate-geometry --case cases/baseline/case.json
polyhouse visualize --run run_000004 --mode geometry
python -m pytest -c engine/pyproject.toml tests -q
```

Add `--interactive` to visualize for a PyVista window. Use `--no-previews`
to skip figures at generation, or `--artifacts PATH` for an isolated test root.
Both generators export BREP, MSH, VTU and physical names. Geometry-only runs
use surface triangles and omit volume quality claims. Mesh runs export linear
tetrahedra, a measured quality report and a validation record. Export refuses
to overwrite an existing destination. The comparison writes `refinement.png`
in the medium run. CLI failures return a nonzero status. Inspect
`logs/execution.log`, `mesh/gmsh.log` and `diagnostics/validation.json`.

Start from [the case](../../cases/baseline/case.json) and
[mesh profiles](../../configs/meshing/profiles.json). For a custom profile,
copy the latter, edit `profiles.custom`, retain the units, source and notes,
and pass `--profile custom --mesh-config PATH`. Surface names in
`refine_groups` extend the automatic vent and canopy refinement. For input
semantics and limits see [assumptions](../assumptions/phase_01_geometry.md).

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
