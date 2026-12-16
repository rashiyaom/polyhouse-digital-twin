# Phase 09 — Design Optimization & Scenario Sweeps

**Status:** Reserved (Not Started)

## Objectives
1. Implement automated parametric sweeps and multi-objective design evaluation (`polyhouse.optimization`).
2. Expose side-by-side design comparison in the platform (`frontend/src/features/design_comparison/`).

## Scope
- Parameter sweeps over orientation, vent dimensions/opening %, roof types, and shade-net percentages.
- Objective metrics: thermal uniformity, hotspot reduction, target VPD/RH band, canopy PAR adequacy, and ventilation efficiency.

## Acceptance Criteria
- Reproducible multi-run sweep orchestrated with isolated `run_XXXXXX` manifests.
- Design comparison metrics verified against individual run summaries.
