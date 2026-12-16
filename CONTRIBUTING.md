# Contributing Guide

Thank you for contributing to the **Polyhouse Digital Twin & Multi-Physics Simulation Engine**.

## Development Principles

1. Read `AGENTS.md` and `ROADMAP.md` before starting work.
2. Confirm which development phase (`docs/phases/phase_XX_*.md`) your change belongs to. Avoid introducing out-of-phase dependencies or premature implementations.
3. Keep `engine/` completely decoupled from `backend/` and `frontend/`.

## Workflow

1. **Branching**:
   - `main`: Protected integration branch; always passes tests and schema checks.
   - Feature branches: `phase-XX/<short-description>` (e.g., `phase-00/solver-evaluation`, `phase-01/gabled-roof-geometry`).
2. **Commits**:
   - Use Conventional Commits: `feat(geometry): ...`, `docs(phase-00): ...`, `test(psychrometrics): ...`, `chore(repo): ...`.
3. **Architectural Decisions**:
   - Record significant technical or solver choices as Architecture Decision Records (ADRs) under `docs/decisions/`.
4. **Pull Requests**:
   - Complete `.github/pull_request_template.md`.
   - Ensure unit tests, schema validation, and relevant physics verification checks pass.
   - Include citations (`research/references.bib`) for any new physical correlations, crop parameters, or material properties.

## Code Quality Checklist

- [ ] SI units used internally and documented in docstrings/configs.
- [ ] No hardcoded physical/material/climate constants in logic modules.
- [ ] No fabricated or mocked physics results presented as computed outputs.
- [ ] `contracts/` schemas updated if input/output fields changed.
- [ ] Relevant tests added under `tests/`.
