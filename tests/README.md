# Test Suite (`tests/`)

Automated verification and software quality tests.

- `unit/`: Fast, isolated tests for `geometry/`, `meshing/`, `airflow/`, `radiation/`, `thermal/`, `humidity/`, `canopy/`.
- `integration/`: Cross-module contract and pipeline tests inside `engine/`.
- `physics_verification/`: Automated conservation checks (mass, momentum, energy, moisture) and analytical test cases.
- `regression/`: Golden-case consistency checks on `cases/baseline/` and `cases/benchmarks/`.
- `performance/`: Runtime and memory scaling benchmarks.
- `end_to_end/`: Full CLI and engine-to-artifact execution tests.
- `fixtures/`: Small deterministic test fixtures (never fabricated CFD validation results).
