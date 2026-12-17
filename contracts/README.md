# Unified Data Contracts (`contracts/`)

Versioned JSON Schemas (Draft 2020-12) defining the canonical interfaces between `engine/`, `backend/`, `frontend/`, and stored run artifacts.

> Case, mesh and manifest contracts accept a dedicated `1.0.0-geometry` branch.
> Run manifests and results support `1.0.0-airflow`. Legacy simulation branches remain provisional.
> The geometry CLI also enforces cross-field constraints. See the
> [decision record](../docs/decisions/phase_01_geometry.md).

## Contracts Inventory

| Schema File | Purpose |
| --- | --- |
| `case.schema.json` | Complete simulation input specification: structure, roof, orientation, vents, shade-net, cladding materials, weather, and crop canopy |
| `mesh.schema.json` | Computational mesh metadata: coordinate frame, cell/node counts, boundary patch IDs, quality metrics, and artifact URI |
| `results.schema.json` | Simulation outputs: field inventory (temperature, RH, velocity, pressure, solar/PAR), ventilation rates, hotspot/stagnation metrics, conservation diagnostics |
| `run_manifest.schema.json` | Reproducibility provenance for an isolated run (`artifacts/runs/run_XXXXXX/manifest.json`): run ID, timestamps, git commit, solver version, input hashes, convergence status |

## Conventions
- The `1.0.0-humidity` run and results variants retain matched thermal and airflow inputs. See [field units, mapping and audit](../docs/phases/phase_05_humidity.md).
- The `1.0.0-thermal` run and results variants use [dry SI inputs](../engine/src/polyhouse/core/models/thermal.py) and the [temperature field mapping](../docs/phases/phase_04_temperature.md). Each archive retains its V0.3 input manifest and mesh.
- The `1.0.0-light` branches of run_manifest and results use the existing geometry and mesh contracts, a strict [Light input model](../engine/src/polyhouse/core/models/light.py) and [SI field mapping](../docs/architecture/radiation_thermal_handoff.md).
- All physical quantities in contracts MUST use **SI units** unless a field explicitly documents an alternative unit suffix or metadata property.
- Breaking changes to frozen schemas require a major version increment and an ADR in `docs/decisions/`.
