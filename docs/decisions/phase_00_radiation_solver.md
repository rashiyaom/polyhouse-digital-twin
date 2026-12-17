# V0.3 radiation solver decision · 17 December 2026

Accepted for the Phase 01 convex single-span gable and instantaneous shortwave
verification. The [design](../mathematical_models/phase_03_radiation.md) and
[verification evidence](../../validation/reports/phase_03_verification.md)
define limits. This resolves the radiation prerequisite only. Experimental
airflow validation and the remaining Phase 00 research stay open.

| Approach | Physics and cost | Spatial optics and thermal mapping |
|---|---|---|
| Analytical transposition alone | Fast plane means | No vent shadows or finite row paths. Insufficient for cell sources. |
| Direct geometric rays | Cheap exact intersections on this convex geometry | Resolves openings, layered nets, obstructions and rows but misses sky light. |
| Isotropic diffuse integration | Cost scales with sky directions. No circumsolar anisotropy | Directional quadrature resolves partial visibility. Alone loses beam shadows. |
| External Radiance or full radiative transfer | Multiple scattering and more complex geometry possible. Extra material data, sampling convergence and adapter required | Requires separate scene and conservative mapping to existing mesh. Defer until those inputs exist. |
| Selected hybrid | pvlib NREL SPA, measured components or Ineichen clear sky, beam plus isotropic sky, first-pass optics and absorbing Beer–Lambert rows | Analytic gable and box intersections, patch power by triangle quadrature, cell fields and row-conservative thermal projection. No new mesher or airflow dependency. |

Use the existing geometry case and mesh schemas. Add light-specific manifest
and results variants, strict optical/weather configuration and hashed arrays
identified by VTU order and physical IDs. Fail inconsistent coefficients,
weather or power budgets. Keep thermal sources separate from irradiance.
Freeze the numerical balance check before runs at 1e−10 relative or 1e−8 W
absolute for near-zero power. These allow roundoff in vector sums of thousands
of face contributions. They say nothing about spatial error. Retain the
roadmap's <0.1° astronomical criterion. Report actual sampling differences.
