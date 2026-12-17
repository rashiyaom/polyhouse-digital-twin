# Solver Adapters (`polyhouse.solvers.adapters`)

This package holds interchangeable adapter implementations connecting `polyhouse` to external CFD, thermal, or radiative transfer solvers.

## Status
The optional OpenCFD v2606 adapter handles mesh import, topology checks,
steady isothermal flow and channel verification. See
`docs/decisions/phase_00_airflow_solver.md` and `docs/phases/phase_02_airflow.md`.
Other solver selections remain open.

## Adapter Contract Requirements
Every future adapter in this directory must:
1. Implement the abstract interfaces defined in `polyhouse.solvers.base`.
2. Accept standardized domain, mesh, boundary condition, and material definitions in **SI units**.
3. Isolate solver-specific input decks and temporary scratch files inside `artifacts/runs/run_XXXXXX/solver_workspace/`.
4. Report native numerical residuals, iteration counts, and convergence status back to the simulation runner.
5. Export computed fields mapped back onto the canonical mesh/field contracts (`contracts/results.schema.json`).
