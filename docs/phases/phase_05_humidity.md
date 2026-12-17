# Phase 05 — Humidity Transport, Psychrometrics & Canopy Transpiration

**In progress.** The first steady one-way moisture run is available.
See [equations](../mathematical_models/phase_05_humidity.md),
[assumptions](../assumptions/phase_05_humidity.md) and
[verification](../../validation/reports/phase_05_verification.md).

From the repository root, substitute local matching archive IDs as needed.

```sh
engine/.venv/bin/polyhouse simulate-humidity --thermal-run run_000051 --airflow-run run_000014
engine/.venv/bin/polyhouse validate-humidity --run run_000054
engine/.venv/bin/python -m pytest -q -c engine/pyproject.toml tests/unit/humidity tests/physics_verification/test_humidity.py
```

Use `--config configs/humidity/baseline.json` to select the documented
control inputs. The run stores `fields/humidity.npz` in the thermal mesh
order, `summary.json` and `diagnostics/moisture_balance.csv`. Leaf indices
address tetrahedra and surface indices address the light triangle subset.
The input archives must remain intact for simulation. Validation reads
the new run's snapshots.

## Objectives
1. Implement SI psychrometric calculations (`polyhouse.physics.humidity.psychrometrics`).
2. Model water vapor transport, soil evaporation, cladding condensation, and crop transpiration (`polyhouse.physics.humidity`, `polyhouse.canopy.transpiration`).

## Scope
- Vapor pressure, specific humidity, relative humidity, dew point, and latent heat relations.
- Penman-Monteith / stomatal resistance canopy transpiration coupled to local PAR, temperature, VPD, and wind speed.
- Moisture conservation diagnostics (`diagnostics/moisture_balance.csv`).

## Acceptance Criteria
- Psychrometric functions verified against ASHRAE reference points in `tests/unit/humidity/`.
- Moisture mass conservation verified across inlets, outlets, evaporation, transpiration, and condensation sinks.
