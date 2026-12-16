# Phase 04 — Thermal Modeling & Buoyancy

**Status:** Reserved (Not Started)

## Objectives
1. Model conductive, convective, and longwave radiative heat transfer across cladding, floor, air, and canopy (`polyhouse.physics.thermal`).
2. Couple thermal buoyancy (Boussinesq or ideal-gas density variation) to airflow for stack-effect ventilation.
3. Quantify spatial temperature fields and thermal hotspots.

## Scope
- Solar heat gain absorption at floor, cladding, shade-net, and canopy.
- External convective heat transfer and sky radiative cooling.
- Thermal boundary conditions and global energy balance diagnostics (`diagnostics/energy_balance.csv`).

## Acceptance Criteria
- Analytical 1D/3D conduction and natural-convection cavity benchmarks pass in `tests/physics_verification/`.
- Global energy balance closure verified within tolerance.
- Hotspot metrics (`polyhouse.postprocessing.field_analysis`) reproducibly extracted.
