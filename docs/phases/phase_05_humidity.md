# Phase 05 — Humidity Transport, Psychrometrics & Canopy Transpiration

**V0.5 accepted for controlled one-way moisture verification.**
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

## Cold-night control and spatial audit

The commands below reuse medium mesh 001 and converged airflow 014.
For a fresh checkout follow the [mesh](phase_01_geometry.md),
[airflow](phase_02_airflow.md), [light](phase_03_light.md) and
[thermal](phase_04_temperature.md) guides first. Replace run IDs with
locally printed values. Large run archives are excluded from Git.

```sh
export PATH="$PWD/engine/.venv/bin:$PATH"
polyhouse simulate-light --case cases/baseline/case.json --profile medium --mesh-run run_000001 --light-config configs/radiation/cold_night.json --no-previews
polyhouse simulate-thermal --light-run run_000055 --config configs/thermal/cold_night.json
polyhouse simulate-humidity --thermal-run run_000056 --airflow-run run_000014 --config configs/humidity/cold_night.json
polyhouse validate-humidity --run run_000057
python scripts/verify_humidity.py artifacts/runs/run_000054 artifacts/runs/run_000057
```

The last command checks both archives, writes JSON to standard output and
plots `visualizations/humidity.png` under the daytime run. Stored RH is
fractional, VPD is in Pa and surface or leaf-cell rates are in kg/s. The
comparison requires identical meshes, canopy rows, documented PAR and
liquid dew points within the supported range.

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
