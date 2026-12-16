# Phase 06 — Multi-Physics Coupling & Simulation Orchestration

**Status:** Reserved (Not Started)

## Objectives
1. Couple airflow, solar radiation, thermal transfer, humidity transport, and crop canopy exchanges (`polyhouse.coupling`).
2. Implement end-to-end simulation lifecycle management, checkpointing, monitors, and isolated run archiving (`polyhouse.simulation`, `polyhouse.storage`, `polyhouse.cli`).

## Scope
- Coupling strategies (segregated Picard / outer iteration loops) and under-relaxation controls.
- Conservative field exchange between radiation, canopy, and CFD solvers.
- Complete `artifacts/runs/run_XXXXXX/` export conforming to `contracts/run_manifest.schema.json` and `contracts/results.schema.json`.

## Acceptance Criteria
- Coupled steady/quasi-steady simulation converges monotonically on `cases/baseline/`.
- Mass, energy, and moisture conservation CSVs logged per iteration/step.
- Headless CLI executes full pipeline without importing `backend/` or `frontend/`.
