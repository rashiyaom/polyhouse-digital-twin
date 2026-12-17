# Phase 05 · V0.5 moisture verification and acceptance

**Accepted for controlled steady one-way moisture calculations.** Phase 06
can begin separately. Experimental accuracy and latent heat feedback remain
open. Read the [paired audit](phase_05_closure_audit.json) for full precision.

![Crop-plane RH and VPD rise and fall respectively at night. Transpiration is confined to the two rows by day and deposition occurs on the cold roof at night.](phase_05_humidity.png)

Each column shares a scale across cases. The first three maps show
tetrahedral cell values at a 1.5 m cut. Transpiration is per canopy
volume. The fourth map projects deposition per true roof area into plan.
Gray denotes space outside rows or an open vent. Pale yellow inside the
nighttime rows denotes zero modeled transpiration. These instantaneous
rates are expressed per hour for readability.

## Day and cold-night controls

The [day archive](phase_05_audit.json) was reused. The pre-dawn control
used new light 055, thermal 056 and humidity 057 on the same medium
mesh with 10,388 cells. For both cases the controlled airflow 014 supplies
only a leaf speed proxy. Thermal stack rates drive transport.

| Quantity | Noon 054 | 04:00 local 057 |
|---|---:|---:|
| Outdoor temperature / RH | 25 °C / 60% | 12 °C / 80% |
| Volume mean RH | 52.59% | 88.65% |
| Cell RH range | 45.21–61.37% | 81.54–92.46% |
| VPD range, kPa | 1.312–4.629 | 0.090–0.254 |
| Inlet vapor, kg/s | 0.01310524041 | 0.00315845095 |
| Soil evaporation, kg/s | 0.00525602320 | 0.00007883292 |
| Leaf transpiration, kg/s | 0.00192285975 | 0 |
| Condensation, kg/s | 0 | 0.00009480695 |
| Outlet vapor, kg/s | 0.02028412330 | 0.00314247698 |
| Signed surplus, kg/s | +6.39 × 10⁻¹¹ | −6.09 × 10⁻¹¹ |
| Maximum nodal defect, kg/s | 8.55 × 10⁻¹³ | 2.15 × 10⁻¹² |
| Iterations | 21 | 16 |

In the cold case, 295 cover triangles covering 84.53 m² condensed
0.3413 kg/h in total. No deposition occurred on the ground. The coldest
cover relative to its local dew point was 0.526 K below it, compared
with a minimum margin of +0.858 K by day. The test exercises condensation
with unsaturated bulk air. It does not represent a measured weather event.

## Gate review

| Requirement | Status | Verification |
|---|---|---|
| Psychrometrics | PASSED | Five ASHRAE table comparisons below, maximum absolute relative error 0.534% within the 0.7% ideal-gas comparison limit. |
| Leaf transpiration | PASSED | Resistance form independently reproduced conductance-form rates with light, aerodynamic and VPD responses. Nighttime closure followed the configured law. |
| Cold-surface deposition | PASSED | Every depositing face was below its local dew point. Zero mask disagreements across 1,466 solid faces in each case. Coarse end-to-end test also verified an active cladding sink. |
| Water balance | PASSED | Each case satisfies the original 10⁻¹⁰ kg/s global and nodal limits. All five paths were active across the pair. |
| Regression and integrity | PASSED | 144 tests passed in 84.08 s with OpenFOAM v2606. The cold CLI regression also rejected a changed moisture history. |

The [audit script](../../scripts/verify_humidity.py) re-integrates vapor
transport at vents, computes signed surface transfer from face means,
checks the dew-point mask and calculates leaf water loss from resistances.
Maximum difference from any reported integrated rate was 3.47 × 10⁻¹⁸
kg/s. It uses the same saturation law and saved fields. This is an
independent accounting check within the model, without sensor evidence.
No humidity grid-independence claim is made.

Ruff checks cover engine/src, scripts and tests. Strict mypy covers engine/src,
scripts, humidity unit tests and both humidity verification and CLI tests.
Run from a configured project environment with POLYHOUSE_OPENFOAM set.

```sh
python -m pytest -c engine/pyproject.toml -q tests
ruff check --config engine/pyproject.toml engine/src scripts tests
ruff format --check --config engine/pyproject.toml engine/src scripts tests
mypy --strict --config-file engine/pyproject.toml engine/src scripts tests/unit/humidity tests/physics_verification/test_humidity.py tests/integration/test_humidity_cli.py
```

## Original daytime checkpoint

[Run 054](phase_05_audit.json) used verified medium
thermal 051 (light 038) and airflow 014. No production runs from earlier
phases were repeated. This is one steady, dry-temperature case with
assumed outdoor RH 60%. The volume-weighted mean of cell RH was 52.59%,
range 45.21–61.37%. Local air warming can lower relative humidity even
when the outgoing air carries more water.

| Water path | kg/s |
|---|---:|
| Vent inlet | 0.01310524041 |
| Soil evaporation | 0.00525602320 |
| Leaf transpiration | 0.00192285975 |
| Vent outlet | 0.02028412330 |
| Surface condensation | 0 |

After 21 iterations the unrounded global surplus was 6.39 × 10⁻¹¹ kg/s.
Maximum nodal defect was 8.55 × 10⁻¹³ kg/s. Both met 10⁻¹⁰ kg/s.
Archive validation checked parent identities, copied input hashes, mesh
mapping, vapor and latent fields, inlet, outlet and integral source rates.

| Check | Initial evidence |
|---|---|
| Psychrometrics | ASHRAE 2025 Fundamentals SI [chapter 1, Table 2](https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch01/F25_Ch01_si.aspx) at 101325 Pa. Model humidity-ratio errors at 10, 20, 25, 30 and 40 °C were −0.426%, −0.447%, −0.455%, −0.477% and −0.534%. All within the chapter's 0.7% perfect-gas comparison bound. |
| Transpiration | Independent resistance form using a numerical saturation slope, two speeds and darkness passed. |
| Condensation | A cold surface removed vapor. An analytical control volume with inlet 0.8 kg/s, q = 0.018, transfer 0.2 kg/s and wall saturation q = 0.008 recovered 0.0016 kg/s deposition. The daytime archive had no active sink. |
| Quality | 22 targeted tests passed across humidity, thermal and radiation. Ruff lint and format passed. Strict mypy passed on the engine, scripts and new tests. |

No independent crop or humidity measurements
were available. Refer to [limitations](../../docs/assumptions/phase_05_humidity.md)
and the [reproduction guide](../../docs/phases/phase_05_humidity.md).
