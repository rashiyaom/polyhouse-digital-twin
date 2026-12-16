# Phase 02 — Isothermal Airflow & Ventilation

**Status:** Reserved (Not Started)

## Objectives
1. Implement wind-driven and isothermal airflow physics (`polyhouse.physics.airflow`) and porous canopy aerodynamic drag (`polyhouse.canopy.aerodynamic_drag`).
2. Integrate the Phase 00-selected CFD solver adapter (`polyhouse.solvers.adapters` / `native`).
3. Compute ventilation rates (ACH, mass/volume flow across vents) and stagnant-air zones.

## Scope
- Atmospheric boundary layer (ABL) inlet velocity and turbulence profiles.
- Insect screen / vent pressure-drop resistance models.
- Turbulence closure (e.g., RANS $k$-$\epsilon$ / $k$-$\omega$ SST per Phase 00 ADR).
- Mass conservation diagnostics (`diagnostics/mass_balance.csv`).

## Acceptance Criteria
- Solver adapter executes reproducibly in `artifacts/runs/run_XXXXXX/solver_workspace/`.
- Global mass imbalance within defined convergence tolerance.
- Benchmark ventilation flow verified against analytical orifice/windward-leeward correlations and literature cases in `tests/physics_verification/`.
