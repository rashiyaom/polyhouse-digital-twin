## Summary

Describe the change and reference the relevant phase (`phase_00` .. `phase_10`).

## Type of Change

- [ ] Phase documentation / Research / ADR
- [ ] Geometry / Meshing
- [ ] Physics / Canopy / Coupling
- [ ] Solver adapter / Simulation runner
- [ ] Contracts / Configs / Data
- [ ] Backend / Frontend platform
- [ ] Tests / Validation

## Scientific & Architectural Checklist

- [ ] Internal units are SI (`m`, `s`, `kg`, `K`, `Pa`, `W`, `rad`).
- [ ] `engine/` has zero imports from `backend/` or `frontend/`.
- [ ] Parameters are loaded from `configs/`, not hardcoded.
- [ ] Physical assumptions and literature citations are documented.
- [ ] No synthetic/fake data is presented as computed or validated simulation output.
- [ ] Relevant unit, integration, or physics verification tests pass.

## Verification Evidence

Describe the tests or validation checks executed and their observed output.
