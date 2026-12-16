# Solver Adapters (`polyhouse.solvers.adapters`)

This package holds interchangeable adapter implementations connecting `polyhouse` to external CFD, thermal, or radiative transfer solvers.

## Status
**Provisional / Unimplemented (Phase 00 Pending)**

Do **not** install, configure, or bind to OpenFOAM, SU2, FEniCSx, Radiance, or any external solver until the Phase 00 solver evaluation (`research/solver_comparison/`) is completed and an Architecture Decision Record is approved in `docs/decisions/`.

## Adapter Contract Requirements
Every future adapter in this directory must:
1. Implement the abstract interfaces defined in `polyhouse.solvers.base`.
2. Accept standardized domain, mesh, boundary condition, and material definitions in **SI units**.
3. Isolate solver-specific input decks and temporary scratch files inside `artifacts/runs/run_XXXXXX/solver_workspace/`.
4. Report native numerical residuals, iteration counts, and convergence status back to `polyhouse.simulation.convergence`.
5. Export computed fields mapped back onto the canonical mesh/field contracts (`contracts/results.schema.json`).
