# Phase 04 — Thermal Modeling & Buoyancy

**V0.4 accepted for controlled steady dry simulations.** Read the
[decision](../decisions/phase_04_thermal.md), [equations](../mathematical_models/phase_04_thermal.md),
[limits](../assumptions/phase_04_thermal.md) and
[verification results](../../validation/reports/phase_04_verification.md).

## Reproduce

Use a completed matching [light run](phase_03_light.md). From the repository
root substitute local run IDs for those shown.

```sh
uv sync --project engine --locked --inexact --extra dev
export PATH="$PWD/engine/.venv/bin:$PATH"
polyhouse simulate-thermal --light-run run_000038 --config configs/thermal/baseline.json
polyhouse validate-thermal --run run_000051
```

For a fresh checkout generate the light run with
`polyhouse simulate-light --case cases/baseline/case.json --profile medium`.
The thermal command creates a new isolated archive using the exact saved
mesh and shortwave loads. It does not invoke OpenFOAM. The steady model
iterates dry-air temperature and stack mass exchange. The separately
tested laminar cavity solver is confined to verification.

## Output and handoff

`summary.json` contains extrema, volume mean, hottest cell coordinates,
balance terms and field units. Check `diagnostics/energy_balance.csv` for
iteration history. `fields/temperature.vtu` carries air temperature in K
at vertices and tetrahedra. In `fields/thermal.npz`, `air_node_k` and
`air_k` are in the corresponding mesh order. `leaf_index` maps
`leaf_k` to zero-based tetrahedra. `radiant_k` is a single enclosure value.
`face_index`, `cover_index` and `vent_index` address entries in the
copied `inputs/light.npz` triangle_index array, which indexes the original
VTU triangle block. These arrays locate `inner_face_k`, `outer_cover_k`
and `outward_kg_s`, respectively. Positive mass flux leaves the domain.
Use one set of mass rates and one set of heat sources per thermal balance.

## Objectives
1. Model conductive, convective, and longwave radiative heat transfer across cladding, floor, air, and canopy (`polyhouse.physics.thermal`).
2. Couple thermal buoyancy (Boussinesq or ideal-gas density variation) to airflow for stack-effect ventilation.
3. Quantify spatial temperature fields and thermal hotspots.

## Scope
- Solar heat gain absorption at floor, cladding, shade-net, and canopy.
- External convective heat transfer and sky radiative cooling.
- Thermal boundary conditions and global energy balance diagnostics (`diagnostics/energy_balance.csv`).

## Acceptance Criteria
- Analytical 1D/3D conduction and natural-convection cavity benchmarks pass in `tests/physics_verification/`.
- Global energy balance closure verified within tolerance.
- Hotspot metrics (`polyhouse.postprocessing.field_analysis`) reproducibly extracted.
