# Phase 03 — Solar Radiation & Crop Light Distribution

**Status:** Reserved (Not Started)

## Objectives
1. Compute solar geometry from latitude, longitude, orientation, and UTC timestamp (`polyhouse.physics.radiation.solar_position`).
2. Model cladding spectral/angular transmission and shade-net optical attenuation (`shading/`, `transmission/`).
3. Compute 3D spatial irradiance and canopy PAR interception (`canopy_light/`).

## Scope
- Direct beam and diffuse sky irradiance decomposition.
- Structural & shade-net shadow projection inside the polyhouse volume.
- Beer-Lambert / radiative attenuation through crop canopy as a function of LAI and extinction coefficient.

## Acceptance Criteria
- Solar zenith/azimuth calculations verified to `< 0.1 deg` against astronomical reference tables.
- Energy conservation across incident, transmitted, reflected, and absorbed radiative fluxes verified.
- Spatial PAR and shadow patterns verified on analytical test geometries.
