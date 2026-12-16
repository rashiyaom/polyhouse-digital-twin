# Phase 00 — Research, Equations & Solver Architecture

**Status:** Pending (Immediate Next Phase after Repository Initialization)

## Objectives
1. Establish mathematical foundations for polyhouse airflow, solar radiation, heat transfer, humidity transport, and crop canopy coupling.
2. Evaluate candidate CFD, meshing, and radiation solvers without premature lock-in.
3. Finalize data contracts (`contracts/*.schema.json`) from provisional to v1.0.
4. Curate literature reference data in `data/reference/` and `research/references.bib`.

## Key Tasks
- Conduct literature review on natural ventilation, porous canopy drag (Darcy-Forchheimer), shade-net optical models, and Penman-Monteith transpiration (`research/literature_review/`).
- Document governing PDEs and boundary conditions in `docs/mathematical_models/` and explicit assumptions in `docs/assumptions/`.
- Compare solver options (e.g., OpenFOAM, FEniCSx, FiPy, native FVM/FEM, Radiance/ray-tracing) in `research/solver_comparison/`.
- Record solver selection and coordinate/unit conventions as ADRs in `docs/decisions/`.
- Define Python core models, SI constants, and abstract interfaces in `engine/src/polyhouse/core/`.

## Acceptance Criteria
- Governing equations and closure assumptions documented with citations in `research/references.bib`.
- Solver evaluation matrix completed and signed off in `docs/decisions/`.
- Core interfaces (`polyhouse.core.interfaces`, `polyhouse.solvers.base`) and v1.0 JSON schemas validated.
- Zero external CFD solver installed until Phase 00 ADR is approved.
