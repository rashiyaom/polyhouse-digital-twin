---
name: multiphysics-coupling
description: Plan, implement, or review conservative exchange among airflow, radiation, thermal transport, humidity, transpiration, canopy drag, and buoyancy models.
---

# Multiphysics Coupling

## Activation

Use when a task explicitly concerns exchange or iterative coupling between two or more Polyhouse physics domains, including airflow, solar radiation, heat, humidity, crop transpiration, canopy drag, and buoyancy.

## Phase gate

Read `ROADMAP.md` and the relevant phase specifications. Check the current status and acceptance evidence for Phase 00 and every prerequisite phase. Do not implement the Phase 06 coupling loop before its prerequisite physics and solver decisions have documented exit evidence. For an early design request, produce a dependency-aware plan and identify unresolved inputs.

## Operating instructions

1. Map each exchanged field to its producer, consumer, physical meaning, SI units, frame, time/iteration, and interpolation or aggregation rule.
2. Preserve conservation when transferring mass, energy, moisture, and radiation. Define control-volume accounting and sign conventions; do not claim conservation without the measured diagnostics.
3. Keep physics equations, numerical exchange/discretization, solver adapters, orchestration, and visualization in their project-defined layers.
4. Use the selected phase/ADR coupling method. Put relaxation and convergence controls in validated configuration with units or dimensionless meaning, source, and notes. Do not tune arbitrary constants or hardcode climate/crop conditions.
5. Track outer-iteration convergence together with mass, energy, and moisture balances. A stable-looking field or a decreasing residual alone does not establish coupled convergence.
6. Keep solver implementations behind adapters and write each simulation to an isolated run directory with its manifest and exact inputs.

## Verification

- Trace every exchanged variable and its units in both directions.
- Inspect per-step or per-iteration residuals and mass, energy, and moisture diagnostics from actual runs.
- Check the run manifest and result contracts.
- Report missing submodel specifications, assumptions, prerequisites, convergence criteria, and conservation terms as blockers rather than filling gaps with plausible values.
