# Polyhouse Simulation Engine (`polyhouse`)

Pure scientific computing and multi-physics simulation package.

## Strict Isolation Rule
This package MUST run independently of `backend/` and `frontend/`. Do not import web frameworks, ORMs, HTTP servers, or UI code anywhere under `engine/`.

## Package Responsibilities

| Subpackage | Responsibility |
| --- | --- |
| `core/` | Domain data models, physical constants, SI unit helpers, abstract interfaces, custom exceptions |
| `geometry/` | Parametric polyhouse structures, roofs, vents, geographic orientation, cladding/structural materials |
| `meshing/` | Computational domain discretization, local refinement (vents/canopy), boundary tagging, mesh quality checks |
| `physics/` | Mathematical models and boundary conditions for `airflow/`, `radiation/`, `thermal/`, and `humidity/` |
| `canopy/` | Crop growth stages, Leaf Area Index (LAI), aerodynamic drag (porous media), and transpiration models |
| `climate/` | Weather data providers, TMY/EPW/CSV preprocessing, solar & sky weather models |
| `solvers/` | Solver-agnostic interfaces (`base/`), native numerical solvers (`native/`), external CFD adapters (`adapters/`) |
| `coupling/` | Source-term exchange, field mapping, and multi-physics coupling strategies (e.g., Picard/operator splitting) |
| `simulation/` | Run orchestration, initialization, time stepping, convergence criteria, monitors, and checkpointing |
| `postprocessing/` | Field statistics, hotspot/stagnation detection, cross-sections, ventilation metrics (ACH), and exporters |
| `optimization/` | Parametric design sweeps, multi-objective evaluation, and design comparison |
| `storage/` | Isolated run directory management (`artifacts/runs/run_XXXXXX/`) and manifest/provenance I/O |
| `cli/` | Standalone command-line interface for headless simulation execution |
