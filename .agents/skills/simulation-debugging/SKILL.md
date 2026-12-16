---
name: simulation-debugging
description: Diagnose Polyhouse geometry, meshing, boundary-condition, unit, numerical-stability, and convergence failures from reproducible evidence.
---

# Simulation Debugging

## Activation

Use when the user reports a failed or suspicious Polyhouse geometry, mesh, airflow, thermal, humidity, coupled simulation, invalid units, or non-convergent run. Do not use for feature planning without a failure to diagnose.

## Operating instructions

1. Establish the failing phase, expected behavior, observed error, command, input snapshot, software/solver versions, and relevant run directory. Read the associated phase specification and the project constraints in `AGENTS.md`.
2. Classify the failure before changing parameters: invalid geometry/topology, poor mesh, missing/mis-tagged boundary, unit/frame mismatch, wrong physical assumption, adapter/configuration error, discretization, instability, or convergence criterion.
3. Reproduce the failure using the recorded inputs. Preserve raw/reference data and existing run artifacts. New simulation executions must use a new isolated run directory; do not overwrite evidence.
4. Trace the failure through actual logs, schema validation, mesh diagnostics, boundary tags, units, and conservation/residual records. Prefer the smallest evidence-backed correction.
5. Change only the layer responsible for the fault. Do not couple UI/backend code into the engine, select an external solver before the Phase 00 ADR, or bypass a roadmap gate.
6. Do not use arbitrary relaxation, tolerance, material, climate, or crop values as a debugging shortcut. If a required value or mathematical assumption is undocumented, identify it as the root blocker.
7. Never invent residuals, fields, or predicted values. Keep unimplemented interfaces explicit with `NotImplementedError` or the project exception.

## Verification

- State the reproduction result before and after any authorized fix, with the exact inputs and logs.
- Run the smallest relevant existing checks and any required project verification; report commands and actual exit/status.
- Confirm that the correction did not invalidate schema, conservation, or other phase criteria.
- If the failure cannot be reproduced or evidence is incomplete, distinguish hypotheses from confirmed causes.
