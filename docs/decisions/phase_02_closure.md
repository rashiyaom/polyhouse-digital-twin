# Phase 02.7 acceptance basis · 16 December 2026

**Accepted 17 December 2026 for controlled V0.2 numerical verification.** See the
[verification report](../../validation/reports/phase_02_verification.md).

## Requirement provenance

The original tracked Phase 02 specification at commit
`b57315b257ad770d425051dabfe16a57678f77ed` asks for reproducible solver execution,
mass closure, and analytical orifice/windward–leeward and literature benchmarks.
Its broader objectives include an atmospheric domain, screens and canopy drag.
The subsequent user-supplied **Master Codex prompt — Phase 02**, sections 4–6,
10 and 16, defines the narrower V0.2 interior milestone recorded in the
[airflow solver decision](phase_00_airflow_solver.md):

- Start with steady isothermal flow; explicitly defer canopy drag and thermal
  buoyancy, radiation and moisture to their scheduled phases.
- If reliable exterior coefficients are unavailable, use explicitly prescribed
  pressure differences and label the cases as verification.
- Test different wind directions **where boundary modelling permits**.
- Execute rest, analytical channel, opening, side, roof, combined, opening-area
  and coarse/medium/fine cases. Quantify mesh sensitivity; do not infer independence.
- If experimental/literature data are unavailable, distinguish numerical
  verification from physical validation.

This decision applies the milestone brief to the steady branch of the
roadmap. The original correlation and literature comparison remains open
for the broader predictive scope. All numerical tolerances remain unchanged.

## Acceptance rules

| Evidence | Rule and basis |
|---|---|
| Native import and identity | Native mesh checks pass; exterior patches and fluid zones survive conversion; schema, hashes and input snapshots agree. |
| Iterative convergence | Keep configured first residual ≤1e−7 for every required equation in each final 50 iterations, finite fields, and the existing flow-stability check. |
| Mass closure | Keep absolute ≤1e−10 kg/s **and** relative ≤1e−3. Neither alone suffices. These control numerical consistency, not physical accuracy. |
| Flow stability | Each patch's directional flow range ≤1e−10 m³/s + 1e−3 × maximum magnitude over the last 50 iterations, using native sum/sumMag histories. |
| Analytical channel | Keep configured relative vector L2 ≤0.01 and existing test discharge relative error ≤0.01. These are established regression criteria for an exact solution, not experimental uncertainty. |
| Mesh review | Report matched-input changes in exchange, crop-height speed and internal pressure; assess walls. There is no pre-existing universal percentage threshold for this milestone. Do not invent one after seeing results. |
| Physical validation | Require independent, compatible measured geometry/forcing/observables and uncertainty before computing experimental discrepancies. No matched data means unvalidated, never zero error or passed. |
| Software | Required native regression suite, Ruff lint/format, strict mypy and geometry regression must pass. |

Preserving earlier tolerances is justified by continuity of the verification
contract and the conservation/analytical tests. No cited standard is claimed
to mandate their numerical values. A residual or stable ACH does not quantify
discretization, turbulence-model or boundary-input error.

## Refinement decision

Reuse 012/014/024 and targeted wall run 033. All four converge; medium-to-fine
exchange changes −0.043%, crop mean +7.592%, and internal pressure +17.063%.
The local refinement improves selected comparisons but does not demonstrate
independence. A fourth isotropic tetrahedral mesh would not by itself establish
wall-law adequacy or asymptotic convergence. No new mesh simulation is required
to establish the scoped milestone's **sensitivity evaluated** criterion.

Before any local-flow design claim, use a systematic near-wall mesh/treatment
study and discretization-order assessment with acceptance linked to the intended
observable and independently justified uncertainty. That requirement remains
open; it is not relabelled as passed for V0.2.

Independent greenhouse validation, verified orientation forcing, asymptotic
grid convergence, boundary layers and higher-order transport remain research
requirements for predictive use, including the Phase 07 validation programme.
The original broad Phase 02 specification is not silently certified in full.
