# Phase 04 — Thermal Modeling & Buoyancy

**Status** · In progress. Phase 04.1 establishes the [layered conduction
reference](../mathematical_models/phase_04_conduction.md) and checks
the V0.3 roof flux transfer. See [assumptions](../assumptions/phase_04_conduction.md)
and [verification results](../../validation/reports/phase_04_verification.md).
The full thermal gate remains open.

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
