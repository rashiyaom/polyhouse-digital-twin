# Phase 04 · Thermal verification and V0.4 review

**Accepted for controlled dry simulations.** All numerical gate checks
passed. Phase 05 may start separately. Experimental temperature and stack
flow validation remain open. The [model](../../docs/mathematical_models/phase_04_thermal.md)
combines 3D heat transport with a reduced stack ventilation model.
The [assumptions](../../docs/assumptions/phase_04_thermal.md) define the
limits on using these results.

![Air temperature sections and thermal losses](phase_04_temperature.png)

## Baseline result

The theoretical 20 March 2026 noon light case 038 supplies 50,886.975 W
of absorbed power to run 051. Outdoor air is 25 °C. The steady mean is
**35.24 °C**. The hottest cell averages **43.01 °C**, centred at
(4.201, 9.635, 0.041) m, global east/north/up. This temperature is near
the heated floor. The map uses interpolated nodal K converted to °C.
The cyan cross indicates the hottest cell centre on the vertical section.

| External heat path | Outward W |
|---|---:|
| Soil conduction | 10,930.473 |
| External convection | 13,035.489 |
| Net sky radiation | 14,371.575 |
| Longwave to surroundings | 1,957.166 |
| Vent enthalpy | 10,592.272 |

The imbalance using unrounded values is +0.00004342 W with a permitted
0.001018 W. Maximum reduced equation defect is 0.00002034 W.
The buoyancy calculation gives 1.04254 kg/s one-way air exchange.
Volume-mean temperature excess divided by outdoor absolute temperature
is about 0.034. The pressure law neglects local density variation.
Fixed films, mixing, sky temperature, no latent cooling and no wind
limit interpretation. No field measurements were used.

## Gate review

| Requirement | Status | Evidence |
|---|---|---|
| Numerical 1D conduction | PASSED | Unit cube with four insulated sides and 320/300 K ends. The linear profile and 40 W at k = 2 W/(m K) agree to 10⁻¹⁰ K and 10⁻¹⁰ W. |
| Numerical 3D conduction | PASSED | Affine six-face test and harmonic cube refinement below. |
| Natural convection | PASSED | Independent Boussinesq square cavity benchmark below. |
| Stack effect | PASSED | Equal openings reproduce the analytical mass rate at 1 K excess. Both upwind directions and nodal conservation checked. Greenhouse flow is iterated with temperature. |
| Surface and leaf exchange | PASSED | V0.3 loads applied once, longwave checked against fourth powers. Uniform 300 K nighttime boundaries reproduce 300 K everywhere with zero flow and zero heat surplus. |
| Global energy closure | PASSED | Reintegrated supplied power and all five external losses on three archived meshes. No failed convergence check accepted. |
| Spatial hotspots | PASSED | Recomputed volume-weighted metrics and first hottest-cell indices from VTU geometry and saved arrays, including a separate deterministic tie test. |

### Conduction and cavity evidence

In the unit cube apply a 10 K top sine mode with other faces at the
reference temperature. The exact excess is
10 sin(πx) sin(πy) sinh(√2πz)/sinh(√2π). Maximum interior nodal errors
at 4, 8 and 16 intervals per edge were 0.25479, 0.06820 and 0.01738 K.
The regular six-tetrahedra subdivision also reproduces the discrete
separated solution with decay n acosh(3 − 2 cos(π/n)) to 10⁻¹⁰ K.
The tight affine and discrete checks allow roundoff in these small
well-conditioned systems. They do not specify site temperature accuracy.

Compare domain-mean Nusselt number with [de Vahl Davis, Table V](https://doi.org/10.1002/fld.1650030305)
at Ra = 1,000 and Pr = 0.71. The [decision](../../docs/decisions/phase_04_thermal.md)
sets a 0.1% comparison limit consistent with the low-Rayleigh reference
accuracy. The reference is a numerical benchmark.

| Intervals per side | Mean Nu | Iterations | Maximum absolute dimensionless divergence |
|---:|---:|---:|---:|
| 16 | 1.116990 | 22 | 3.55 × 10⁻¹⁵ |
| 32 | 1.117595 | 22 | 1.42 × 10⁻¹⁴ |
| 64 | 1.117741 | 22 | 2.84 × 10⁻¹⁴ |

The finest result differs from 1.118 by 0.0231%. Successive differences
shrink by a factor of 4.12. Second-order extrapolation gives 1.117790
(0.0188% discrepancy). The laminar cavity verifies a separate equation
solver. It cannot establish fidelity of the greenhouse flow routing.
The greenhouse uses a hydrostatic opening law and conservative network
instead of solving local 3D momentum.

## Sensitivity and reproducibility

[Archived metrics and manifest hashes](phase_04_audit.json) are from
three distinct thermal solves using existing light archives. Each took
26 fixed-point steps. Temperatures are cell-centred.

| Light → thermal run | Tetrahedra | Mean K | Maximum K | Peak cell | Absolute imbalance W |
|---|---:|---:|---:|---:|---:|
| 043 → 052 | 4,502 | 308.493 | 316.237 | 4290 | 4.39 × 10⁻⁵ |
| 038 → 051 | 10,388 | 308.388 | 316.156 | 5739 | 4.34 × 10⁻⁵ |
| 044 → 053 | 31,363 | 308.430 | 316.417 | 21260 | 4.34 × 10⁻⁵ |

Medium to fine changes the mean by +0.043 K and the hottest cell by
+0.261 K. Its centre shifts about 0.41 m. Absorbed input also changes
from 50,886.97 to 50,948.90 W, so the differences include both radiation
sampling and thermal discretization. Use medium for screening. These
nonmonotone results do not establish mesh independence for local extremes.

All runs met the configured correction (10⁻⁷ K), heat closure (larger
of 10⁻⁸ W and 10⁻⁸ times the absolute input and loss sum) and mass
(10⁻¹⁰ kg/s) limits. Largest mass defect was 2.07 × 10⁻¹⁵ kg/s.
The first CLI invocation fell through to another command after saving
051. This was corrected and the intact archive passed revalidation.
The integration test rejects altered fields and checks that deliberately
limiting the solver to one iteration records failure and preserves history.

## Regression and reproduction

134 tests passed in 46.91 s with OpenFOAM v2606 available for the
earlier regression suite. Ruff lint passed and 144 files passed format.
Strict mypy checked 120 files across the engine, scripts and new thermal
tests. No production airflow or light campaign was repeated.

Follow the [run guide](../../docs/phases/phase_04_temperature.md).
Substitute local run paths if reproducing with newly generated meshes.
The audit command validates existing runs and renders the medium case
without another solve.

```sh
python scripts/verify_thermal.py artifacts/runs/run_000052 artifacts/runs/run_000051 artifacts/runs/run_000053
python -m pytest -c engine/pyproject.toml -q tests
ruff check --config engine/pyproject.toml engine/src scripts tests
ruff format --check --config engine/pyproject.toml engine/src scripts tests
mypy --strict --config-file engine/pyproject.toml engine/src scripts tests/physics_verification/test_thermal.py tests/integration/test_thermal_cli.py
```

## Earlier Phase 04.1 handoff checks

From the repository root, with the original light archives present, run

```sh
engine/.venv/bin/python -m pytest -c engine/pyproject.toml -q tests/physics_verification/test_light.py tests/physics_verification/test_thermal_conduction.py tests/integration/test_light_cli.py
engine/.venv/bin/python scripts/verify_roof_transfer.py
git tag -n10 v0.3.0
```

Compare the two printed digests with the tag annotation. Both matched
in this review. **13 targeted tests passed** (eight radiation and five
conduction). Ruff lint and format passed across engine/src, scripts and
tests (135 formatted files). Strict mypy passed across engine/src,
scripts and the three targeted test files (114 source files). The
earlier full regression count belongs to the V0.3 release.

## Analytical checks

Run from the repository root with the project environment.

```sh
engine/.venv/bin/python -m pytest -q -c engine/pyproject.toml tests/physics_verification/test_thermal_conduction.py
```

Five tests passed, including invalid inputs. The controlled examples
use exactly representable answers and exact equality.

| Check | Expected and observed | Heat surplus |
|---|---|---:|
| Series resistances | 310 K interface, 40 W/m² through both layers | 0 W/m² |
| Uniform generation | 302 K midpoint, 8 W/m² lost at each boundary | 0 W/m² |
| Sheet absorption | 320 K interface, 20 and 40 W/m² outward | 0 W/m² |
| Unequal layer lengths and reversed axis | 316.5 K at the split, fluxes (12, 16, 28) and (−28, −16, −12) W/m² | 0 W/m² |

Ruff lint, formatting and strict mypy passed on the two new Python files.

## Archived roof transfer

Validated V0.3 run 000038. For each entry of `fields/light.npz` use
`roof_flux_w_m2` as the sheet in the third test, retaining its two
manufactured resistances and 300 K end conditions. Sum (right flux −
left flux) times `area_m2`. There were 295 positive loads. The supplied
roof power, integrated field and recovered boundary loss each gave
2,540.434211318051 W. Maximum absolute face surplus was 8.53 × 10⁻¹⁴ W/m².
This checks SI mapping and conservation only. No greenhouse temperature
prediction or physical validation follows from these test materials.

The [extended recheck](../../scripts/verify_roof_transfer.py) independently
reconstructed loss from the interface temperature and the sum of both
conductances, 3 W/(m² K). All 13 runs passed using the archived power
tolerances (10⁻¹⁰ relative or 10⁻⁸ W absolute). Maximum absolute face
surplus was 8.53 × 10⁻¹⁴ W/m². This verifies routing through the slab
for the supplied loads, including the under-resolved strip case 047.
It does not establish accuracy of the incident optical field.
