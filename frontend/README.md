# Frontend Application (`frontend/`)

Interactive web UI for polyhouse design, simulation control, and scientific field visualization (Phase 08–09).

## Responsibilities
- `src/features/case_builder/` & `geometry_editor/`: Interactive polyhouse dimensions, roof, vent opening %, shade-net, and orientation inputs.
- `src/features/weather_config/` & `crop_config/`: Climate and canopy parameterization backed by `configs/`.
- `src/features/simulation_control/`: Run submission, live convergence/residual monitoring, and log inspection.
- `src/features/results/` & `design_comparison/`: Hotspot summaries, ventilation rates, and side-by-side design comparison.
- `src/visualization/`: 3D scene rendering (`scene_3d/`), scalar `heatmaps/`, `vector_fields/`, `streamlines/`, `cross_sections/`, and diagnostic `charts/`.

## Scientific Integrity Rule
The frontend only displays computed results and metadata returned by the backend from verified `engine/` runs. Never fabricate or interpolate fake CFD fields client-side as real outputs.

## Provisional Stack (Uninstalled)
React + TypeScript + Vite + Three.js / React Three Fiber (TBD in Phase 08).
