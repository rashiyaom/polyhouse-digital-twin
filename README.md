# Polyhouse Digital Twin & Multi-Physics Simulation Engine

A modular, reproducible multi-physics digital twin and simulation platform built for the **Greenzy AgriHackathon Grand Challenge**. The platform predicts the spatial distribution of **temperature**, **relative humidity**, **airflow**, and **solar/crop light** inside a polyhouse prior to physical construction.

> **Phase 01 · V0.1** generates and verifies the interior of a single-span gable house.
> See the [geometry guide](docs/phases/phase_01_geometry.md) and [verification evidence](validation/reports/phase_01_verification.md).
> [Phase 02 airflow](docs/phases/phase_02_airflow.md) adds controlled isothermal
> pressure-driven simulations. See the [verification report](validation/reports/phase_02_verification.md)
> for numerical limits.
> [Phase 03 light](docs/phases/phase_03_light.md) adds stand-alone shortwave
> fields and absorbed power. See the [results and plots](validation/reports/phase_03_verification.md).
> [Phase 04 thermal](docs/phases/phase_04_temperature.md) computes steady dry
> temperature and stack ventilation. See the [heat budget and hotspot map](validation/reports/phase_04_verification.md).
> [Phase 05 humidity](docs/phases/phase_05_humidity.md) adds one-way vapor transport,
> evaporation, transpiration and condensation. See the [V0.5 verification report](validation/reports/phase_05_verification.md).
> Site predictions and later phases remain open.

![Day and cold-night humidity, vapor pressure deficit, canopy water loss and roof condensation](validation/reports/phase_05_humidity.png)

From the repository root with uv and Python 3.12 available, run

```sh
uv sync --project engine --locked --inexact --extra dev
engine/.venv/bin/polyhouse generate-mesh --case cases/baseline/case.json --profile medium
```

The CLI prints the isolated directory under `artifacts/runs/`. Open its
`visualizations/` folder for the geometry, boundary groups, section and mesh quality.

---

## Objectives

Given polyhouse design parameters, local weather conditions, and crop canopy characteristics, the platform aims to compute and visualize:

### Inputs
- Polyhouse shape, dimensions, and roof type
- Geographic orientation (latitude, longitude, azimuth, elevation)
- Vent types, dimensions, positions, and opening percentages
- Shade-net percentage and optical properties (transmittance, reflectance, absorptance)
- Local weather and climate conditions
- Crop type, canopy growth stage, height, and Leaf Area Index (LAI)
- Construction and cladding material thermal/optical properties

### Outputs
- Spatial temperature distribution (3D fields and cross-sections)
- Spatial relative humidity distribution
- Airflow velocity vectors, streamlines, and pressure fields
- Spatial solar radiation and canopy PAR/light distribution
- Ventilation rates (air changes per hour, mass/volume flow through vents)
- Hotspots and stagnant-air zone identification
- Numerical convergence histories and conservation diagnostics (mass, energy, moisture)
- Downloadable, reproducible simulation run archives

---

## Architecture Overview

The repository enforces strict separation of concerns across three core layers:

1. **Simulation Engine (`engine/`)**: Pure scientific computing core (`polyhouse` Python package). Independently executable via Python API or CLI without importing backend, database, web frameworks, or frontend code.
2. **Backend Platform (`backend/`)**: Job orchestration, case validation, asynchronous worker management, and versioned REST/JSON APIs consuming `engine` via defined contracts (`contracts/`).
3. **Frontend Application (`frontend/`)**: Interactive case builder, 3D geometry preview, simulation monitor, and scientific field visualization.

### Core Architectural Principles
- **Solver-Agnostic Design**: `engine/src/polyhouse/solvers/` defines abstract solver interfaces (`base/`) with interchangeable `native/` and external `adapters/` (optional [OpenFOAM adapter](docs/decisions/phase_00_airflow_solver.md) for airflow).
- **Unified Data Contracts (`contracts/`)**: Versioned JSON schemas governing case inputs, mesh metadata, field outputs, and run manifests.
- **SI Units Internally**: All internal computations, configs, and schemas use SI units (`K`, `Pa`, `m`, `s`, `kg`, `W`, `J`, `rad`); unit conversions happen only at presentation/UI boundaries.
- **Reproducibility & Run Isolation**: Every simulation executes in an isolated `artifacts/runs/run_XXXXXX/` directory storing inputs, mesh references, solver configuration, fields, conservation diagnostics, logs, and a `manifest.json`.
- **Configuration-Driven**: Material, crop, climate, structure, and solver parameters live in `configs/` with documented units and literature sources—never hardcoded in physics code.

---

## Repository Layout

| Directory | Responsibility |
| --- | --- |
| `engine/` | Standalone multi-physics simulation Python package (`polyhouse`) |
| `backend/` | Application API, job queue, workers, and persistence layer |
| `frontend/` | Web UI for case configuration and 3D/2D field visualization |
| `contracts/` | Versioned JSON Schemas for case, mesh, results, and run manifests |
| `configs/` | Versioned parameter libraries (structures, materials, crops, physics, solvers) |
| `cases/` | Reproducible benchmark, analytical, baseline, and demo case definitions |
| `data/` | Immutable raw datasets (`raw/`), literature references (`reference/`), and derived datasets |
| `validation/` | Analytical verification, mesh independence, sensitivity, and experimental benchmarks |
| `tests/` | Unit, integration, physics verification, regression, performance, and E2E tests |
| `research/` | Literature review, governing equations, solver comparison notes, `references.bib` |
| `experiments/` | Exploratory prototypes organized by physics domain |
| `artifacts/` | Isolated, gitignored simulation run outputs (`artifacts/runs/run_XXXXXX/`) |
| `scripts/` | Automation scripts for setup, simulation, validation, and data processing |
| `infrastructure/` | Containerization and deployment configurations |
| `docs/` | Architecture, mathematical models, assumptions, ADRs, and phase specs |
| `submission/` | Hackathon deliverables, technical report, demo materials, and evidence |

---

## Development Workflow

Development follows an 11-phase roadmap (`ROADMAP.md` and `docs/phases/phase_00_research.md` through `phase_10_submission.md`):

1. **Phase 00**: Literature review, governing equations, solver evaluation & selection, data contracts finalization.
2. **Phase 01–05**: Single-domain physics & geometry modules (Geometry/Mesh -> Airflow -> Light/Radiation -> Thermal -> Humidity/Canopy), each verified independently.
3. **Phase 06–07**: Multi-physics coupling, conservation diagnostics, calibration, mesh independence, and validation.
4. **Phase 08–10**: Backend/Frontend platform integration, design optimization sweeps, and final challenge submission.

See `AGENTS.md` for coding standards and scientific integrity rules, and `CONTRIBUTING.md` for branching, review, and commit conventions.
