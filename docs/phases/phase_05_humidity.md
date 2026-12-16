# Phase 05 — Humidity Transport, Psychrometrics & Canopy Transpiration

**Status:** Reserved (Not Started)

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
