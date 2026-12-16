# AGENTS.md — Engineering & Scientific Integrity Standards

This document defines mandatory rules for all human and AI contributors working on the **Polyhouse Digital Twin & Multi-Physics Simulation Engine**.

---

## 1. Architectural Boundaries

1. **Engine Independence**:
   - Code inside `engine/` MUST NEVER import from `backend/`, `frontend/`, web frameworks (e.g., FastAPI, Django, Flask), ORMs, or UI libraries.
   - `backend/` must interact with `engine/` exclusively through documented public interfaces (`polyhouse.core.interfaces`, `polyhouse.simulation.runner`, CLI, or `contracts/` schemas).
2. **Solver Agnosticism**:
   - Physics formulations (`polyhouse/physics/`), coupling (`polyhouse/coupling/`), and simulation orchestration (`polyhouse/simulation/`) must remain decoupled from specific solver implementations.
   - External CFD or ray-tracing engines must be wrapped behind `polyhouse/solvers/adapters/` implementing `polyhouse/solvers/base/` contracts.
   - Do not install, configure, or hard-depend on OpenFOAM or any external CFD engine until Phase 00 solver evaluation is formally completed and recorded in `docs/decisions/`.
3. **Phased Discipline**:
   - Follow `ROADMAP.md` strictly. Do not implement later phases prematurely.
   - Empty or scaffolded directories for future phases are architectural reservations—do not treat them as active or verified functionality.

---

## 2. Scientific Integrity (Non-Negotiable)

1. **No Fabricated Results**:
   - NEVER generate synthetic, random, hardcoded, or heuristic numbers and present them as CFD outputs, validated results, residuals, or physical predictions.
   - Stubs and unimplemented interfaces must raise `NotImplementedError` (or a dedicated `polyhouse.core.exceptions` error) rather than returning plausible fake fields.
2. **Separate Physics, Numerics, and Visualization**:
   - Mathematical models and constitutive relations belong in `physics/` and `canopy/`.
   - Discretization and linear/nonlinear solution algorithms belong in `solvers/` and `simulation/`.
   - Field slicing, rendering preparation, and export belong in `postprocessing/` and `frontend/visualization/`.
3. **Documented Assumptions & Conservation Checks**:
   - Every physics module must link to its mathematical specification in `docs/mathematical_models/` and explicit assumptions in `docs/assumptions/`.
   - Every coupled or flow/thermal/humidity solver must track numerical residuals and mass, energy, and moisture conservation diagnostics.
4. **Honest Reporting**:
   - Validation reports in `validation/reports/` must report actual discrepancies, error norms, convergence failures, and mesh-sensitivity limits transparently.

---

## 3. Units, Coordinates, and Data Contracts

1. **SI Units Internally**:
   - Length: meters (`m`)
   - Time: seconds (`s`)
   - Mass: kilograms (`kg`)
   - Temperature: Kelvin (`K`) — convert Celsius (`°C`) only at input/UI/export adapters
   - Pressure: Pascals (`Pa`)
   - Velocity: meters per second (`m/s`)
   - Energy / Power / Heat flux: Joules (`J`), Watts (`W`), `W/m^2`
   - Angles: radians (`rad`) internally (degrees explicitly labeled where used in configs/UI)
   - Humidity: specific humidity (`kg/kg`), vapor pressure (`Pa`), relative humidity (`0.0–1.0` fraction or explicitly labeled `%`)
2. **Consistent Coordinate Frame**:
   - Right-handed Cartesian coordinate system `(x, y, z)` with `+z` pointing vertically upward (`g = [0, 0, -9.80665] m/s^2`), ground plane at `z = 0`. Orientation/azimuth transform rules must be explicitly documented in `docs/assumptions/`.
3. **Schema Compliance**:
   - All case definitions, meshes, run manifests, and exported results must validate against `contracts/*.schema.json`.
   - Provisional schemas (`"status": "provisional"`) must be finalized before freezing Phase 00/01 implementations.

---

## 4. Configuration & Data Management

1. **No Magic Numbers**:
   - Never hardcode climate conditions, crop traits, optical/thermal material properties, or solver relaxation/tolerance parameters inside code.
   - Place parameters in `configs/` with explicit `units`, `source` (citation/standard), and `notes`.
2. **Immutable Raw Data**:
   - Files under `data/raw/` and `data/reference/` are read-only inputs.
   - Any cleaning, resampling, or unit normalization must happen via reproducible scripts in `scripts/data_processing/` outputting to `data/processed/`.
3. **Run Isolation**:
   - Each simulation execution must write into an isolated directory under `artifacts/runs/run_XXXXXX/` matching the structure defined in `artifacts/README.md`, including `manifest.json`, exact input snapshots, diagnostics, and logs.
   - Never commit large meshes, run artifacts, credentials, or local virtual environments to Git.

---

## 5. Coding Conventions

- **Language**: Python `>=3.11` for `engine/` and `backend/`; TypeScript (provisional) for `frontend/`.
- **Typing & Validation**: Use strict type annotations (`mypy` / `pyright` compatible) and explicit schema/model validation (`pydantic` v2 planned for contracts/models).
- **Formatting & Linting**: Follow `.editorconfig`; `ruff` (lint + format) for Python.
- **Docstrings**: All public classes, functions, and interfaces must have docstrings specifying physical meaning, expected SI units, and raised exceptions.
- **Testing**:
  - Unit tests (`tests/unit/`) for deterministic calculations (psychrometrics, solar angles, geometry checks).
  - Physics verification (`tests/physics_verification/`) against analytical solutions and conservation laws.
  - Regression tests (`tests/regression/`) on benchmark cases in `cases/benchmarks/`.
