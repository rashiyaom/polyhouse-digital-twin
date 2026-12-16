# Phase 07 — Scientific Verification & Validation

**Status:** Reserved (Not Started)

## Objectives
1. Quantify numerical accuracy, grid convergence, and parameter sensitivity (`validation/`).
2. Validate coupled predictions against analytical cases, peer-reviewed literature benchmarks, and experimental sensor data.

## Scope
- Grid Convergence Index (GCI) and mesh independence studies (`validation/mesh_independence/`).
- Sensitivity analysis over vent opening %, shade-net %, LAI, and wind speed (`validation/sensitivity_analysis/`).
- Error metrics (RMSE, MAE, $R^2$, bias) documented transparently in `validation/reports/`.

## Acceptance Criteria
- Mesh independence threshold met and documented.
- Literature benchmark comparisons completed with honest error quantification.
- Regression suite (`tests/regression/`) locks baseline outputs within numerical tolerance.
