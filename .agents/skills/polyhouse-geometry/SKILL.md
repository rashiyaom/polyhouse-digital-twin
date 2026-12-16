---
name: polyhouse-geometry
description: Design, implement, or review parametric polyhouse geometry and mesh workflows, including vents, computational domains, boundary tags, canopy regions, refinement, and mesh quality.
---

# Polyhouse Geometry

## Activation

Use this skill for Phase 01 geometry and meshing work: parametric greenhouse shapes, vent placement, external wind-tunnel domains, canopy subregions, Gmsh workflows, mesh refinement, boundary tags, or mesh quality review. Do not use it for general CFD solver design or frontend rendering.

## Phase gate

Read `ROADMAP.md`, `docs/phases/phase_00_research.md`, and `docs/phases/phase_01_geometry.md` before planning implementation. Determine each phase's current status from those files and its acceptance evidence. If Phase 00 exit evidence is missing, limit Phase 01 work to review, requirements clarification, or a plan, and flag implementation as blocked by the project gate.

## Operating instructions

1. Inspect relevant case/config files and `contracts/*.schema.json` before choosing parameters or output shapes. Treat scaffold directories as unimplemented.
2. Keep geometry in SI meters and use the project right-handed `(x, y, z)` frame, with `+z` pointing upward and ground at `z = 0`. Apply azimuth transforms only from a documented convention or approved ADR; otherwise surface the ambiguity.
3. Parameterize roof profile, span, length, vents, domain extents, and crop regions from validated inputs. Do not invent climate, crop, material, or meshing values. Require units, source, and notes for physical/configuration parameters.
4. Keep geometry and mesh generation separate from physics and visualization. Do not choose or hard-depend on a CFD solver. Introduce a mesher dependency only when the phase decision and project environment support it.
5. Use stable named physical groups/boundary patches. Check watertightness, patch coverage, connected regions, and mesh-quality metrics against documented thresholds; if thresholds are absent, report them as unresolved instead of inventing them.
6. Preserve source inputs. Save any eventual mesh/run outputs only in the project-defined isolated artifact layout and validate metadata against the mesh schema.

## Verification

- Report the exact configuration, schema, generator version, and mesh log used.
- Use existing geometry/meshing checks and inspect their actual output when implementation is authorized.
- Distinguish geometry validity from mesh validity; give measured quality values only when produced by a tool.
- State missing tolerances, unsupported profiles, or unavailable Gmsh/runtime dependencies explicitly.
