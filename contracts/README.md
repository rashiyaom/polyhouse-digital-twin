# Unified Data Contracts (`contracts/`)

Versioned JSON Schemas (Draft 2020-12) defining the canonical interfaces between `engine/`, `backend/`, `frontend/`, and stored run artifacts.

> **Status:** All schemas are currently **PROVISIONAL (`0.1.0-provisional`)**. Unresolved specification fields are explicitly marked `"x-provisional": true` or `"status": "provisional"` and will be finalized during Phase 00–01.

## Contracts Inventory

| Schema File | Purpose |
| --- | --- |
| `case.schema.json` | Complete simulation input specification: structure, roof, orientation, vents, shade-net, cladding materials, weather, and crop canopy |
| `mesh.schema.json` | Computational mesh metadata: coordinate frame, cell/node counts, boundary patch IDs, quality metrics, and artifact URI |
| `results.schema.json` | Simulation outputs: field inventory (temperature, RH, velocity, pressure, solar/PAR), ventilation rates, hotspot/stagnation metrics, conservation diagnostics |
| `run_manifest.schema.json` | Reproducibility provenance for an isolated run (`artifacts/runs/run_XXXXXX/manifest.json`): run ID, timestamps, git commit, solver version, input hashes, convergence status |

## Conventions
- All physical quantities in contracts MUST use **SI units** unless a field explicitly documents an alternative unit suffix or metadata property.
- Breaking changes to frozen schemas require a major version increment and an ADR in `docs/decisions/`.
