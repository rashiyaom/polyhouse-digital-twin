# Phase 03 · Shortwave verification and V0.3 gate

**Accepted for controlled first-pass shortwave calculations and thermal
interface testing.** Site accuracy remains unknown. The [audit](phase_03_audit.json)
contains 13 validated runs. The [decision](../../docs/decisions/phase_00_radiation_solver.md)
selects pvlib SPA, supplied or clear-sky components, directional beam
and isotropic sky integration, layered optics and finite Beer–Lambert rows.
See the [model](../../docs/mathematical_models/phase_03_radiation.md)
and [assumptions](../../docs/assumptions/phase_03_radiation.md).

## Recheck before Phase 05

**V0.3 remains accepted for controlled numerical use.** The SHA-256
digests of the audit and concatenated run manifests matched the annotated
`v0.3.0` tag. The [roof transfer check](../../scripts/verify_roof_transfer.py)
revalidated the 13 archived runs (038–050), including source integrals
and agreement with the audit. Maximum absolute shortwave residual was
1.60071 × 10⁻¹⁰ W in the high sky resolution case. No simulations were
repeated for the archive check.

| Roadmap and phase criterion | Status | Current evidence |
|---|---|---|
| Solar position within 0.1° | PASSED | `test_spa_reference` reran the published angle comparison below. |
| Angular cover and shade transmission | PASSED | `test_optics_and_paths` now also checks a nonzero net angular modifier, opening bypass and optical closure. |
| Spatial PAR and structural shadow | PASSED | `test_transparent_budget` checks the complete crop-plane PAR array against the 1 m strip footprint. `test_sky_and_canopy` checks penetration at multiple depths. |
| Radiation power and mapping | PASSED | All 13 archives passed the original roundoff checks and the CLI test rejected corrupted fields. |

Experimental validation and the sampling limits below remain open.
See the [thermal gate review](phase_04_verification.md) for the combined test scope.

## Baseline run 000038

The theoretical Pune-area example at 2026-03-20 12:00 UTC+05:30 uses
the 6 × 12 m gable, 288 m³, polyethylene, a 25% nominal roof net and two
mature rows. Apparent azimuth is 149.877° and elevation 68.680°.
GHI, DNI and DHI are 1,005.71, 964.59 and 107.13 W/m² respectively.

![Light and shadow maps](phase_03_figures/light.png)

At 1.5 m the **whole-plane mean is 571.96 W/m²**, with 507.71 direct
and 64.25 diffuse. The range is 58.82–968.18 W/m² and minimum/mean
is 0.103. Gray conversions give mean PAR 257.38 W/m² and estimated
PPFD 1,176 µmol/(m² s). Over row footprints alone the top, crop and
ground means are 637.43, 434.51 and 202.69 W/m². The ground receives
31.8% of the top mean including lateral illumination. The whole floor
mean is 501.48 W/m². [3D sections and sun direction](phase_03_figures/sections.png)
show why the sampling region matters.

| Roof rating | Run | Crop plane mean W/m² | Canopy W | Ground W |
|---:|---:|---:|---:|---:|
| 0% | 039 | 722.20 | 10,291.20 | 35,250.90 |
| 25% | 038 | 571.96 | 8,046.89 | 29,088.44 |
| 50% | 040 | 421.72 | 5,802.58 | 22,925.98 |
| 75% | 041 | 271.48 | 3,558.27 | 16,763.51 |
| 100% | 042 | 121.25 | 1,313.96 | 10,601.05 |

Only the rating and its ideal optical coefficients change in this
[comparison](phase_03_figures/shade.png). Light still enters through
walls and open vents under the opaque roof net.

## Power budget and thermal mapping

| Baseline term | W |
|---|---:|
| Incident across envelope | 93,379.595 |
| Reflected at entry | 21,241.302 |
| Escaped through envelope | 9,325.750 |
| Unresolved interior reflection | 11,925.568 |
| Roof absorption | 2,540.434 |
| Wall absorption | 1,606.104 |
| Net absorption | 6,749.428 |
| Structure absorption | 2,855.682 |
| Ground absorption | 29,088.437 |
| Canopy absorption | 8,046.891 |

Total absorption is **50,886.975 W**, including 3,886.45 and 4,160.44 W
in the rows. Entry transmission of 59,035.386 W is already accounted
for downstream. Residual using unrounded values is −8.73 × 10⁻¹¹ W,
with maximum absolute residual about 1.60 × 10⁻¹⁰ W across the audit.
All component area and volume integrals passed the predeclared 10⁻¹⁰
relative or 10⁻⁸ W absolute summation check. The large unresolved
reflection term limits physical accuracy even with this small residual.

Run 037 was a pilot with uniform floor allocation. The accepted runs
use spatial receiver weights and conservative normalization.
See [absorbed fields](phase_03_figures/absorption.png), [hourly profile
and balance](phase_03_figures/balance.png) and the [thermal interface](../../docs/architecture/radiation_thermal_handoff.md).
The 24 hourly samples are instantaneous. No DLI or time integration was performed.

## Resolution study

One factor varied at a time with controls from run 038. Times are single
solver/export observations in seconds excluding mesh preparation and plots.
Only 038 includes the hourly profile, so timings are indicative.

| Factor | Low / default / high | Observable in the same order | Run IDs |
|---|---|---|---|
| Tetrahedra | 4,502 / 10,388 / 31,363 | Canopy W 8,273.11 / 8,046.89 / 8,129.75 | 043 / 038 / 044 |
| Plane width samples | 24 / 48 / 96 | Crop mean W/m² 583.48 / 571.96 / 578.38 | 045 / 038 / 046 |
| Rays per incoming triangle per direction | 1 / 4 / 16 | Strip W 0 / 2,855.68 / 2,879.57 | 047 / 038 / 048 |
| Sky directions | 16 / 48 / 192 | Incident W 93,538.54 / 93,379.60 / 93,279.28 | 049 / 038 / 050 |

The projected beam plus continuous isotropic sky integral gives
93,233.61 W independently of sky sampling. Absolute discrepancies fall
from 304.93 to 145.99 to 45.67 W. The volume-weighted cell means are
583.69, 575.88 and 577.25 W/m² across meshes. Plane means are mesh
invariant by construction. Medium to fine changes canopy absorption
by +82.86 W. Plane and mesh trends are nonmonotonic. No asymptotic
convergence, universal error bound or airflow-based accuracy is inferred.

**Use medium, 48 × 96 plane samples, 4 rays per triangle and 48 sky
directions for screening.** Baseline used 100,608 entry rays in 1.20 s
including hourly output. The other medium shade snapshots took 0.41–0.73 s.
One centroid missed the strip entirely, despite a closed budget.
Refine face and plane sampling for narrow shadows and check the quantity
of interest before design use. [Sensitivity plots](phase_03_figures/sensitivity.png)

## Verification and gate review

| Check | Evidence | Decision |
|---|---|---|
| Model and contracts | Recorded decision, validated geometry, light manifest and results | Pass |
| Solar angles | [Reda and Andreas SPA](https://docs.nrel.gov/docs/fy08osti/34302.pdf), appendix example. Apparent zenith 50.111622024° vs 50.111622°, azimuth 194.340240510° vs 194.340241°. Both errors below 0.1° | Pass |
| Forcing | UTC equivalence, morning and afternoon signs, sunrise and sunset brackets, zero nighttime fields, inconsistent measured inputs rejected | Pass |
| Optical limits | Sealed transparent, absorbing and 0.60/0.25/0.15 layers under vertical 800 W/m² give 57,600 W incident with expected partition. Angular modifier and five ratings tested | Pass |
| Geometry and orientation | Side and roof openings, 1 m strip shades 1/6 of width, 90° rotation switches shadow probes | Pass |
| Canopy and gray light | Direct 800 exp(−1.5) at row bottom, 800 exp(−0.75) halfway, increased seedling transmission. Transparent top receives 100 diffuse plus 800 direct, PPFD follows configured conversion | Pass |
| Sources and spatial fields | Nonnegative fields, tagged cell and face integration, zero air absorption, independent resolution study above | Pass with sampling limits |
| Reproduction and failures | Archive recheck matched audit, altered fields and invalid plane rejected, CLI and headless figures exercised | Pass |
| Regression | 122 passed in 80.11 s including all 114 earlier tests and 8 new tests. Ruff lint passed, format 131 files clean, strict mypy 109 files clean | Pass |

The first native regression attempt was blocked by macOS disk mounting.
With the verified OpenFOAM v2606 runtime mounted, the full suite passed.
No airflow settings or release tolerances changed. A controlled thermal
consumer can use these exports. No Phase 04 solver was started.

## Physical validation remains open

A targeted search for greenhouse PAR transmission, structural shading
and measured direct/diffuse benchmarks identified a [tunnel greenhouse
study](https://www.sciencedirect.com/science/article/pii/S037847540100307X)
and an [asymmetric greenhouse study](https://www.actahort.org/books/614/614_54.htm).
Their geometry and optical conditions differ. No matched sensor series
with simultaneous exterior components, vent state, row LAI, optical data,
positions and measurement uncertainty was established. There are zero
paired observations. Bias, RMSE and measurement uncertainty are undefined.
Use independent synchronized pyranometer and quantum-sensor observations
with calibration, placement and timing uncertainty before predictive use.
The first-pass model omits multiple scattering, anisotropic sky, unlisted
obstructions and spectral selectivity. Airflow field validation and exterior
wind modelling remain separate open work.

## Reproduction and change inventory

Follow the [CLI guide](../../docs/phases/phase_03_light.md). With existing
archives, check the audit and regenerate figures without solving again.

```sh
python scripts/verify_light.py validation/reports/phase_03_audit.json > /tmp/polyhouse-light-check.json
diff -u validation/reports/phase_03_audit.json /tmp/polyhouse-light-check.json
polyhouse visualize --field irradiance --run run_000038 --compare run_000039 run_000040 run_000041 run_000042
```

For a fresh study supply the baseline light run followed by matching
coarse, medium and fine Phase 01 runs. Substitute local IDs. Use the
project OpenFOAM runtime for the full regression suite.

```sh
python scripts/verify_light.py artifacts/runs/run_000038 artifacts/runs/run_000002 artifacts/runs/run_000001 artifacts/runs/run_000003
python -m pytest -c engine/pyproject.toml -q tests
ruff check --config engine/pyproject.toml engine/src tests scripts/{verify_vent_layouts,compare_airflow,airflow_wall_check,audit_airflow_closure,verify_light}.py
ruff format --check --config engine/pyproject.toml engine/src tests scripts/{verify_vent_layouts,compare_airflow,airflow_wall_check,audit_airflow_closure,verify_light}.py
mypy --config-file engine/pyproject.toml --strict engine/src scripts/{verify_vent_layouts,compare_airflow,airflow_wall_check,audit_airflow_closure,verify_light}.py
```

* Inputs and contracts cover `configs/radiation/baseline.json`, engine
  pyproject and lockfile (pvlib 0.16.1), results and run_manifest schemas.
* Under `engine/src/polyhouse` the changes cover `resources/light.json`,
  `core/models/light.py`, `physics/radiation/{solar_position/__init__,paths}.py`,
  `solvers/native/shortwave.py`, `simulation/runner/light.py`,
  `postprocessing/light_views.py` and `cli/__main__.py`.
* Evidence includes `scripts/verify_light.py`, `tests/physics_verification/test_light.py`,
  `tests/integration/test_light_cli.py`, this report, audit and six figures.
  Documentation includes both README updates, plan, decision, phase guide,
  equations, assumptions and handoff linked above.

## Methods and skills

Used brainstorming, writing-plans, executing-plans, test-driven-development,
systematic-debugging, requesting-code-review and verification-before-completion.
The review checklist was applied inline under the no-subagent instruction.
No independent code reviewer participated. Project skills were polyhouse-geometry,
multiphysics-coupling, scientific-validation, simulation-debugging and
phase-gate-review. Scientific skills were scientific-critical-thinking,
scientific-visualization, matplotlib, scientific-writing, experimental-design,
uncertainty-and-units and literature-review. See [Scientific Agent Skills](https://arxiv.org/abs/2609.00065).
Library checks used Context7 and official references. No missing requested
skill was recorded.
