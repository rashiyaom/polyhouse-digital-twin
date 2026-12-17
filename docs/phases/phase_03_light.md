# Phase 03 — Solar Radiation & Crop Light Distribution

**V0.3 accepted for controlled numerical use.** Experimental validation remains open.

Read the [decision](../decisions/phase_00_radiation_solver.md),
[equations](../mathematical_models/phase_03_radiation.md),
[input assumptions](../assumptions/phase_03_radiation.md),
[thermal handoff](../architecture/radiation_thermal_handoff.md) and
[gate evidence](../../validation/reports/phase_03_verification.md).

## Run from the repository root

```sh
uv sync --project engine --locked --inexact --extra dev
export PATH="$PWD/engine/.venv/bin:$PATH"
polyhouse simulate-light --case cases/baseline/case.json --profile medium --hourly
```

Use the printed run ID in place of run_000038 below. OpenFOAM is unnecessary.
Use `--mesh-run run_000001` to reuse a verified matching Phase 01 medium
mesh, `--light-config PATH` to override the baseline and `--no-previews`
to defer rendering. Omit `--hourly` for measured input.

```sh
polyhouse validate-light --run run_000038
polyhouse visualize --run run_000038 --field irradiance
```

The isolated directory contains input snapshots, mesh, solar forcing,
fields, diagnostics, summary, logs, manifest and generated visualizations.

## Objectives
1. Compute solar geometry from latitude, longitude, orientation, and UTC timestamp (`polyhouse.physics.radiation.solar_position`).
2. Model broadband angular transmission and net attenuation. Spectral resolution remains open.
3. Compute 3D irradiance, optional gray PAR estimates and canopy shortwave absorption.

## Scope
- Direct beam and diffuse sky from supplied components or theoretical clear sky.
- Structural & shade-net shadow projection inside the polyhouse volume.
- Beer-Lambert / radiative attenuation through crop canopy as a function of LAI and extinction coefficient.

## Acceptance Criteria
- Solar zenith/azimuth calculations verified to `< 0.1 deg` against astronomical reference tables.
- Energy conservation across incident, transmitted, reflected, and absorbed radiative fluxes verified.
- Spatial PAR and shadow patterns verified on analytical test geometries.
