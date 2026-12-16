---
name: phase-gate-review
description: Review Polyhouse work against the development roadmap, phase acceptance criteria, tests, documentation, and scientific evidence before declaring a phase complete.
---

# Phase Gate Review

## Activation

Use when asked whether a Polyhouse phase is ready, complete, accepted, or safe to advance; when preparing a phase handoff; or when reviewing a set of changes for roadmap compliance.

## Operating instructions

1. Read `ROADMAP.md`, `AGENTS.md`, the target phase specification, and relevant earlier phase specifications. Inspect actual changed files, tests, contracts, documentation, reports, and run artifacts.
2. Convert every roadmap and phase acceptance criterion into a separate review item. Record the exact evidence path or command result for each item.
3. Assign each criterion one status: PASSED (supported by direct evidence), FAILED (evidence contradicts it), BLOCKED (required prerequisite/evidence is absent or a gate is unmet), or PENDING (not yet assessed). Scaffolded directories and plans are not evidence of implementation.
4. Check architectural boundaries, SI units, coordinate conventions, schemas, parameter provenance, run isolation, conservation diagnostics, and scientific-integrity rules wherever they apply.
5. Verify test and benchmark results from actual outputs. Do not infer test passage from code inspection or successful CLI startup. Do not claim a phase is complete while any required criterion is failed, blocked, pending, or unsupported.
6. Report prerequisites, risks, and specific evidence needed to close each gap. Keep review findings separate from implementation proposals.

## Review output

Provide a criterion-by-criterion table with status, evidence, and reason. Finish with a phase disposition: READY only when every required criterion is PASSED with adequate evidence; otherwise BLOCKED or NOT READY. State which next phase the roadmap permits.

## Project state

Re-read the roadmap and phase specifications before each review. Never carry a prior status forward without checking current repository evidence.
