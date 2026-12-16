# Configuration Library (`configs/`)

Versioned, configuration-driven parameter files for structures, materials, crops, physics models, solver settings, and climate environments.

## Rules
- Every numeric parameter MUST declare explicit **SI units** and a **source/citation** or design rationale.
- No simulation module may hardcode defaults that belong here.
- Subdirectories: `defaults/`, `structures/`, `materials/`, `crops/`, `physics/`, `solvers/`, `environments/`.
