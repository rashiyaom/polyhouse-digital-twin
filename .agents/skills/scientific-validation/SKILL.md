---
name: scientific-validation
description: Assess analytical verification, experimental or literature validation, mesh independence, convergence, uncertainty, error metrics, and conservation evidence for Polyhouse simulations.
---

# Scientific Validation

## Activation

Use for scientific verification/validation plans, benchmark comparisons, validation reports, mesh-independence studies, uncertainty budgets, convergence evidence, or scientific review of simulation outputs.

## Project constraints

Read `AGENTS.md`, `ROADMAP.md`, `docs/phases/phase_07_validation.md`, and the prerequisite phase specifications. Determine current status from their acceptance evidence; do not present validation as complete while prerequisite models and documented assumptions are absent. Preserve immutable raw/reference inputs and use reproducible processing scripts for any derived data.

## Operating instructions

1. Define the quantity of interest, reference source, units, spatial/temporal alignment, acceptance criteria, and provenance before computing a metric.
2. Separate code verification against equations/analytical solutions from validation against independent experimental or literature evidence. Cite the exact source and record what is and is not comparable.
3. Compute MAE, RMSE, bias, (R^2), conservation errors, or uncertainty only from identified data and a disclosed method. Report sample counts, masks/exclusions, units, and actual discrepancies. Never fabricate or label synthetic numbers as solver or experimental results.
4. For mesh studies, verify that meshes are systematically related and that the refinement ratio and quantities compared are recorded. Do not claim grid independence or GCI from an unsupported grid set or undocumented criterion.
5. Retain convergence failures, missing data, sensitivity limits, and uncertainty sources in the report. Do not suppress inconvenient results or convert missing evidence into a pass.
6. Check schemas, run manifests, and exact input snapshots so reported values can be reproduced.

## Verification

- Recalculate key metrics independently from the stated source data when feasible.
- Trace each result to a raw/reference input, processing script, simulation run, or published benchmark.
- Inspect dimensional consistency and comparison alignment before interpreting error.
- Use explicit statuses such as PASSED, FAILED, BLOCKED, or PENDING for each criterion, with evidence paths and limitations.
