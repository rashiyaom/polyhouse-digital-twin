# Development Roadmap

This project follows an 11-phase engineering and scientific validation roadmap. Each phase has explicit exit criteria that must be verified before advancing.

---

## Overview

| Phase | Name | Primary Focus | Spec Document |
| --- | --- | --- | --- |
| 00 | Research & Architecture | Literature review, governing equations, solver evaluation, contracts | [phase_00_research.md](docs/phases/phase_00_research.md) |
| 01 | Geometry & Meshing | Parametric polyhouse structures, vents, orientation, mesh generation | [phase_01_geometry.md](docs/phases/phase_01_geometry.md) |
| 02 | Airflow & Ventilation | Wind/buoyancy-driven airflow, turbulence, vent flow, stagnation zones | [phase_02_airflow.md](docs/phases/phase_02_airflow.md) |
| 03 | Solar Radiation & Light | Solar position, shade-net optics, cladding transmission, canopy PAR | [phase_03_light.md](docs/phases/phase_03_light.md) |
| 04 | Thermal Modeling | Conduction, convection, longwave radiation, buoyancy coupling | [phase_04_temperature.md](docs/phases/phase_04_temperature.md) |
| 05 | Humidity & Canopy | Psychrometrics, vapor transport, transpiration, condensation | [phase_05_humidity.md](docs/phases/phase_05_humidity.md) |
| 06 | Multi-Physics Coupling | Coupled thermal-airflow-radiation-humidity-canopy solver & diagnostics | [phase_06_coupling.md](docs/phases/phase_06_coupling.md) |
| 07 | Verification & Validation | Analytical checks, mesh independence, literature/sensor benchmarks | [phase_07_validation.md](docs/phases/phase_07_validation.md) |
| 08 | Digital Twin Platform | Backend API, job workers, isolated run storage, 3D/2D frontend UI | [phase_08_platform.md](docs/phases/phase_08_platform.md) |
| 09 | Design Optimization | Parametric sweeps, objective scoring, multi-design comparison | [phase_09_optimization.md](docs/phases/phase_09_optimization.md) |
| 10 | Hackathon Submission | Technical report, demo scenarios, evidence packaging, presentation | [phase_10_submission.md](docs/phases/phase_10_submission.md) |

---

## Phase Acceptance Criteria Summary

- **Phase 00**: Governing equations documented; CFD/radiation solver evaluation completed and recorded as an ADR; `contracts/*.schema.json` promoted from provisional to v1.0; reference datasets curated in `data/reference/`.
- **Phase 01**: Parametric generation of standard polyhouse shapes, roofs, vents, and crop zones; watertight boundary tagging; mesh quality metrics passing thresholds; unit tests passing.
- **Phase 02**: Steady/transient isothermal airflow via chosen solver adapter; mass conservation residual within tolerance; ventilation rates (ACH) and stagnant-air detection verified on benchmark cases.
- **Phase 03**: Solar position validated against astronomical reference; shade-net and cladding angular optical transmission implemented; 3D/canopy PAR distribution verified against analytical shading tests.
- **Phase 04**: Energy balance closure verified; Boussinesq/buoyancy natural convection benchmarked; hotspot metrics extracted.
- **Phase 05**: Psychrometric library unit-tested against ASHRAE tables; Penman-Monteith / stomatal canopy transpiration and condensation models verified for moisture conservation.
- **Phase 06**: Full multi-physics coupling loop stable and convergent; run artifacts under `artifacts/runs/run_XXXXXX/` capture complete manifests, fields, and mass/energy/moisture balance CSVs.
- **Phase 07**: Mesh independence study documented; error bounds quantified against analytical and literature/experimental datasets in `validation/reports/`.
- **Phase 08**: End-to-end execution from frontend case builder -> backend job queue -> `engine` execution -> interactive 3D/2D field visualization and downloadable result bundle.
- **Phase 09**: Automated parameter sweeps (vent opening %, shade-net %, orientation) with reproducible comparison dashboards.
- **Phase 10**: Complete, reproducible demo cases, verified evidence package, technical report, and presentation assets under `submission/`.
