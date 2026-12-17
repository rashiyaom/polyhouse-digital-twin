# Phase 01 verification · 16 December 2026

**V0.1 single-span interior passed the recorded geometric checks. Full Phase 01 remains open.**
The project owner confirmed Phase 00 and authorized coding. Its signed evidence
is unavailable here. The [decision record](../../docs/decisions/phase_01_geometry.md)
and [assumptions](../../docs/assumptions/phase_01_geometry.md) define the scope.
No airflow implementation or simulation fields were produced.

The final milestone concerns geometric correctness and computational mesh
suitability. [The CFD handoff](../../docs/architecture/geometry_mesh_handoff.md)
documents the exported interface. All three stored meshes passed a fresh
`validate_run` check during handoff review. Solver-specific import remains
unverified. Physical prediction accuracy is outside Phase 01 acceptance and
is not a reason to fail its geometry checks.

## Reproduction and measured results

Follow [the CLI sequence](../../docs/phases/phase_01_geometry.md) from the
repository root. The input was [baseline_gable](../../cases/baseline/case.json)
with [these profiles](../../configs/meshing/profiles.json). These are design inputs
for analytical verification. The house measures 12 × 6 m, with 3 m eaves, a 5 m
ridge and zero azimuth. The generated ground, remaining sidewalls, endwalls and
remaining roof measure 72, 69, 48 and 84.53323061 m². Open side and roof patches
measure 1.5 and 2 m², with another 1.5 m² closed on the side. Each canopy
interface measures 44 m².

Each native and reimported linear tetrahedral mesh summed to 288.0 m³ in the
reported precision, with 256 m³ of surrounding air and two 16 m³ canopy
regions. Relative volume discrepancy was 0.0 in double precision for each
stored mesh. Reopening each BREP in a fresh Gmsh session yielded
287.99999999999994 m³, about 5.7 × 10⁻¹⁴ m³ below the analytical value.

| Profile and run | Global / local target (m) | Nodes | Tetrahedra | Generation (s) | Minimum volume (m³) | Max skewness | Max non-orthogonality (°) | Max edge ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Coarse · run_000002 | 1.50 / 0.60 | 994 | 4,502 | 0.41442 | 0.00328557 | 0.95874 | 64.79 | 3.498 |
| Medium · run_000001 | 1.00 / 0.40 | 2,197 | 10,388 | 0.92708 | 0.00167940 | 0.89421 | 51.38 | 3.526 |
| Fine · run_000003 | 0.65 / 0.25 | 6,210 | 31,363 | 2.13992 | 0.00054683 | 0.93223 | 55.67 | 3.075 |

The consecutive target size ratios are 1.5 and about 1.54 globally, 1.5 and
1.6 locally. These are independently generated meshes. All cells entered the
checks. Each profile has one runtime observation on macOS arm64, Python
3.12.16, Gmsh 4.15.2, NumPy 2.5.3, meshio 5.3.5, Pydantic 2.14.4,
PyVista 0.49.3 and Matplotlib 3.11.2. The fine grid has higher maximum
skewness and non-orthogonality than medium. Neither CFD accuracy nor grid
independence can be inferred.

The original runs live under `artifacts/runs/` and are ignored by Git.
Each has `manifest.json`, exact `inputs/`, `mesh/geometry.brep`,
`mesh/mesh.msh`, `mesh/mesh.vtu`, `mesh/mesh.groups.json`,
`mesh/groups.json`, `mesh/metadata.json`, `mesh/generation.json`,
`mesh/gmsh.log`, `logs/execution.log`, `diagnostics/quality.json`,
`diagnostics/validation.json` and `visualizations/`. Inspect the medium
[refinement comparison](../../artifacts/runs/run_000001/visualizations/refinement.png)
for matched sections. Regeneration assigns new run IDs.

## Acceptance review

The initial pytest run collected zero tests. With the implementation,
`engine/.venv/bin/python -m pytest -c engine/pyproject.toml -q tests`
reported **71 passed in 14.99 s**. The five orientation tests also passed
with the relative tolerance disabled. Ruff and strict mypy passed, with
87 source files checked by mypy. The offline uv lock check resolved 65
packages. The wheel contained the four schemas and profile configuration.

| Criterion | Status | Direct evidence or outstanding requirement |
| --- | --- | --- |
| 01.1 positive dimensions, gable envelope, BREP | PASSED | `tests/unit/geometry/test_geometry.py`, three BREP reimports above |
| 01.2 side and roof areas, bounds, overlap, end states | PASSED | `tests/unit/geometry/test_vents.py` and rotated runs in `tests/integration/test_mesh_verification.py` |
| 01.3 conformal fluid rows and containment | PASSED | `tests/unit/geometry/test_canopy.py`, exact regional volumes and two-owner interface checks |
| 01.4 forward and inverse orientation | PASSED | `tests/unit/geometry/test_orientation.py` at 0°, 90°, 180°, 270° and 37.5°, plus rotated partition tests at 0.7 rad |
| 01.5 real mesh profiles, custom refinement and repeatability | PASSED | `tests/integration/test_mesh.py`, group equality and repeated counts on a second house size. Byte-for-byte cross-platform identity is untested. |
| 01.6 physical names, coverage, metadata, import | PASSED | `tests/unit/test_contracts.py`, `tests/integration/test_mesh_verification.py`, native and VTU checks on all three runs |
| 01.7 positive volumes, invalid cells, disconnection and quality | PASSED | `tests/unit/meshing/test_verification.py`, analytical tetrahedra and measured maxima above |
| Offline CLI, failure records, preview and export | PASSED | `tests/integration/test_cli.py`, `test_visualization.py`, 16 PNGs decoded across three runs, explicit medium export reopened with 10,388 tetrahedra |
| Interactive display | PENDING | PyVista window mode is implemented. This session exercised headless rendering only. |
| Broader Phase 01 shapes, devices and exterior domain | PENDING | Quonset, Gothic, sawtooth, multispan, device mechanics and external wind boundaries remain outside this interior milestone. |
| Phase 00 documentary prerequisites | BLOCKED | `docs/phases/phase_00_research.md` still says pending. Governing-model references, signed CFD/radiation matrix, reference data, validated solver interfaces and frozen simulation contracts are absent here. No external CFD solver was added. |

**Disposition for Phase 02 — NOT READY.** Reconcile the Phase 00 evidence
and wider Phase 01 scope, and verify the remaining display and domain
requirements before advancing. A solver-specific suitability review will
also need the chosen solver's quality criteria.

## Failures and corrections

The first rotated partition lost OCC face IDs. Rotating before fragmentation
restored the group map. The rotated regression then exposed two ill-shaped
cells with worst skewness 0.99995573, exceeding 0.999. Gmsh's integrated
Netgen optimization resolved that failure without changing the threshold.
Additional regressions cover reserved vent names, surface-only previews,
changed snapshots, invalid refinements and corrupted mesh topology.

## Change inventory and methods

| Location | Added or modified files |
| --- | --- |
| Project | `README.md`, `engine/pyproject.toml`, `engine/uv.lock`, `cases/baseline/{case.json,README.md}`, `configs/meshing/profiles.json` |
| Contracts | `contracts/{README.md,case.schema.json,mesh.schema.json,run_manifest.schema.json}` and package resource links to the four canonical schemas and profiles |
| Under `engine/src/polyhouse/` | `core/models/{contracts,geometry}.py`, `geometry/generators/{gable,session}.py`, `geometry/vents/layout.py`, `geometry/orientation/transform.py`, `meshing/generators/gmsh_mesh.py`, `meshing/quality/verification.py`, `meshing/exporters/files.py`, `storage/runs.py`, `cli/__main__.py`, `postprocessing/geometry_views.py` |
| Tests | `tests/unit/geometry/test_{geometry,vents,canopy,orientation}.py`, `tests/unit/meshing/test_verification.py`, `tests/unit/test_contracts.py`, `tests/integration/test_{cli,mesh,mesh_verification,visualization}.py` |
| Documentation | `docs/{phases,assumptions,decisions}/phase_01_geometry.md`, `docs/superpowers/plans/2026-12-16-phase-01.md` and this report |

Superpowers brainstorming, writing-plans and executing-plans informed the
staged work. Test-driven-development, systematic-debugging, requesting-code-review
and verification-before-completion guided failure reproduction, independent
review and evidence checks. Review agents returned findings before their usage
limit interrupted follow-up. Final integration checks ran locally. Context7
provided API references, supplemented by installed documentation and the
[Gmsh manual](https://gmsh.info/doc/texinfo/) when indexed versions differed.

Project skills used were polyhouse-geometry for the domain model,
simulation-debugging for CAD failures, scientific-validation for analytical
checks and phase-gate-review for disposition. Scientific-critical-thinking,
uncertainty-and-units, scientific-visualization, matplotlib and scientific-writing
guided assumptions, figures and reporting. See Kassis, Agarwal, He, Patel and
Brueckner (2026), [Scientific Agent Skills](https://arxiv.org/abs/2609.00065).
