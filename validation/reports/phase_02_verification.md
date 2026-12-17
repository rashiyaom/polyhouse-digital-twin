# Phase 02 verification · closed 17 December 2026

**V0.2 accepted for steady, prescribed-pressure numerical verification.**
The [acceptance decision](../../docs/decisions/phase_02_closure.md) traces the
original criteria and the subsequent milestone brief. Physical validation
and prediction of ventilation from weather remain open.

**Scope.** This study verifies a steady isothermal interior solver under imposed
reservoir pressures. Values below are numerical results for those inputs.
There is no measured weather forcing or site-level accuracy estimate.
[Setup and commands](../../docs/phases/phase_02_airflow.md) ·
[Equations](../../docs/mathematical_models/phase_02_airflow.md) ·
[Assumptions](../../docs/assumptions/phase_02_airflow.md) ·
[Decision](../../docs/decisions/phase_00_airflow_solver.md)

## Baseline

OpenCFD OpenFOAM v2606 `simpleFoam`, build `_481094fdf3-20260618`,
32-bit labels and 64-bit scalars, ran on macOS arm64 with Python 3.12.16.
Run numbers below abbreviate `artifacts/runs/run_XXXXXX/`. Timings are
solver seconds on this machine and can vary with concurrent work.

The 288 m³ gable case has a half-open side vent at +1 Pa and a fully open
roof vent at 0 Pa gauge reservoir pressure. The two canopy regions remain
fluid. The 12 m pressure-scale Reynolds number is 1.03×10⁶. Standard
k–ε RANS with wall functions was used to estimate the mean flow.
The medium run **014** reached all criteria at 1400 steps in 44.93 s.

| Observable | Computed value |
|---|---:|
| Side inflow | 1.354468350737125 m³/s |
| Roof outflow | 1.354468350737113 m³/s |
| Exchange, half the sum | 1.35446835 m³/s |
| Air changes | 16.93085 h⁻¹ |
| Absolute mass error | 1.49214×10⁻¹⁴ kg/s |
| Relative mass error | 9.18035×10⁻¹⁵ |
| Minimum / volume mean / maximum speed | 0.007054 / 0.190251 / 1.082887 m/s |
| Area mean / standard deviation at z = 1.5 m | 0.232365 / 0.150019 m/s |
| Volume below 0.05 m/s | 2.256% |
| Cell gauge pressure range | 0.441080 Pa |

Fluxes are signed outward. Summing φ and |φ| on each patch every iteration
separates opposing face flows. Final face fluxes were also checked directly.
The maximum allowed imbalance was 10⁻¹⁰ kg/s absolute and 10⁻³ relative.
Each directional patch rate passed the final 50-step range check in the guide.
First residuals on the last step were 4.38×10⁻¹¹ for p, (3.54, 6.65, 7.44)×10⁻¹²
for U, 2.09×10⁻¹¹ for k and 6.88×10⁻¹² for ε. All 50 steps passed 10⁻⁷.
Final local and global continuity errors were 2.50×10⁻¹⁴ and −4.56×10⁻¹⁷.
No energy or moisture equation is active.

## Mesh and numerical sensitivity

Runs 005–007 imported the Phase 01 meshes via tagged MSH 2.2 interchange,
`gmshToFoam` and `checkMesh -allTopology -allGeometry`. The audit checks
membership as well as counts. Medium contains 6820 air, 1786 and 1782 canopy
cells, seven exterior patches and two internal interface face zones with
692 faces each. Zero-face placeholders do not add exterior walls.

Q is exchange in m³/s. Uc is area-weighted speed on the 1.5 m slice in m/s.
Δp is the difference of volume-weighted gauge pressures in the first and
last sixths of the local x extent in Pa. Cell centres determine membership.
These pressure samples differ from the imposed reservoir values.

| Study / run | Tetrahedra | Q | Uc | Δp | Mass error kg/s | s |
|---|---:|---:|---:|---:|---:|---:|
| RANS 012 | 4502 | 1.345130 | 0.224473 | −0.026181 | 6.39e−15 | 13.70 |
| RANS 014 | 10388 | 1.354468 | 0.232365 | −0.025646 | 1.49e−14 | 44.93 |
| RANS 024 | 31363 | 1.353886 | 0.250006 | −0.021270 | 9.97e−14 | 706.87 |
| Laminar 009 | 4502 | 7.14610e−6 | 2.78384e−7 | 3.92071e−12 | 1.68e−19 | 5.16 |
| Laminar 010 | 10388 | 6.42177e−6 | 2.36710e−7 | 2.72310e−12 | 1.63e−20 | 16.44 |
| Laminar 011 | 31363 | 6.34855e−6 | 2.33997e−7 | 4.17548e−12 | 1.16e−19 | 90.34 |
| Limited RANS 029 | 4502 | 1.353598 | 0.221222 | −0.025041 | 4.52e−13 | 24.82 |
| Limited RANS 027 | 10388 | 1.354789 | 0.232577 | −0.025603 | 7.99e−16 | 66.54 |

Signed changes use 100 × (finer − coarser)/|coarser|.

| Study | Refinement | Q % | Uc % | Δp % |
|---|---|---:|---:|---:|
| RANS | coarse → medium | +0.694 | +3.516 | +2.043 |
| RANS | medium → fine | −0.043 | +7.592 | +17.063 |
| Laminar | coarse → medium | −10.136 | −14.970 | −30.546 |
| Laminar | medium → fine | −1.140 | −1.146 | +53.336 |
| Limited RANS | coarse → medium | +0.088 | +5.133 | −2.245 |

Run 015 failed at 1400 steps (p residual 4.56×10⁻⁵, 272.36 s).
Run 024 extended the budget to 4200 with the same tolerances and reached
4.09×10⁻⁸. The limited series uses a separate 0.33 nonorthogonal correction
limiter and 3000 steps. Run 028 on the fine mesh failed the residual check
(p = 7.16×10⁻⁵ after 657.23 s) despite stable patch flow, no bounding
events and absolute mass error 3.31×10⁻¹² kg/s. The limited fine result
is excluded from the comparison. Limiting helped the side-only case but
did not resolve convergence across meshes.
The laminar study uses 10⁻⁹ Pa and 1000 steps. Run 008 rejected the earlier
10⁻⁸ Pa forcing at Re 103.28 against the configured ceiling of 100.
Tiny pressure differences make the relative changes particularly sensitive.

**Mesh independence is unproven.** RANS exchange is close across the two
finest grids, yet crop speed and the internal pressure difference still
change appreciably. Standard RANS wall y⁺ ranges from 29.34–1256 on coarse
to 22.75–760 on medium and 15.67–642 on fine. Wall spacing and first-order
convection limit confidence in local jets, separation and wall shear.
Near-wall refinement and an order-of-accuracy study are needed before using
these local results for design. The macOS v2606 reader rejected minimum
subnormal pressure boundary tokens in 029 and 027. The y⁺ script maps only
those tokens to zero in a temporary copy, logs the count and checks that
wall statistics actually appeared. Native solver files remain unchanged.

## Benchmarks

- **Rest 013.** After 50 iterations (0.72 s), U, p, Q, ACH and mass error
  were zero. The positive speed cutoff classifies all volume as stagnant.
- **Plane Poiseuille 026.** A 40 × 3 × 20 grid spans length 0.2 m, width
  0.01 m and gap 0.02 m, with span symmetry, no-slip plates and static drop
  10⁻⁴ Pa. For plate-normal distance h, u = Δp h(H − h)/(2μL) and
  Q = Δp WH³/(12μL). Computed 1.8611111×10⁻⁷ versus 1.8518519×10⁻⁷ m³/s
  (+0.500%). Relative vector L2 error 0.3423% passed the 1% criterion.
  Mass error was 7.04×10⁻²⁰ kg/s after 2200 steps in 7.51 s.
  The single-span-cell mesh in 021 failed native checks. With three cells,
  022 failed normalized transverse residuals at near-zero velocity components.
  Rotating the orthonormal channel basis gave every global component a
  finite axial projection, preserving the reference problem and tolerances.
  Both 023 and the hash-recorded repeat 026 converged.

| Coarse controlled experiment | Run | Q m³/s | ACH h⁻¹ | Mass error kg/s | s |
|---|---|---:|---:|---:|---:|
| 1 m² intake, 3 m² relief, canopy omitted | 016 | 1.197513 | 14.9689 | 1.23e−14 | 9.87 |
| Opposing side vents, damped and limited | 025 | 1.261528 | 15.7691 | 8.26e−14 | 28.96 |
| Roof vents | 018 | 1.514546 | 18.9318 | 2.66e−13 | 12.30 |
| Combined, 50% side aperture | 012 | 1.345130 | 16.8141 | 6.39e−15 | 13.70 |
| Combined, 25% side aperture | 019 | 0.713028 | 8.91284 | 9.99e−15 | 14.46 |

For 016 the intake bulk speed was 1.198 m/s against an ideal pressure
speed scale of 1.291 m/s. This sanity check supplies no independent
discharge coefficient. Side-only 017 failed at p residual 0.00976 with
68 ε bounding events. Damping p/U to 0.15/0.45 in 020 still yielded
0.000155 and 185 events after 3500 steps. With damping and the 0.33 limiter
025 converged without bounding. The scheme change confounds direct layout
rankings. These tests cannot establish that the physical flow is steady.
Wind-direction comparisons require matching external pressures. No
coefficients were invented and no exterior wind field was computed.

## Stabilization checks · 16 December 2026

The four original experiments above are retained. The new default
`python scripts/verify_vent_layouts.py` uses the same numerical settings
for all five coarse layouts. The `--original` option replays the earlier
four. Both 017 and 025 passed native mesh checks with maximum nonorthogonality
62.04° and maximum skewness 0.722. The observed sensitivity to numerical
settings motivated applying 025's pressure/velocity relaxation 0.15/0.45,
0.33 correction limiter and 3500 iterations throughout the new comparison.
The 1 Pa difference and all residual, mass and stability limits stayed fixed.

| Layout | Run | Q m³/s | ACH h⁻¹ | Mass error kg/s | Final p residual | s |
|---|---|---:|---:|---:|---:|---:|
| Opening | 031 | 1.199157 | 14.9895 | 5.68e−14 | 1.01e−12 | 5.65 |
| Side only | 032 | 1.261528 | 15.7691 | 8.26e−14 | 9.68e−13 | 27.61 |
| Roof only | 034 | 1.499522 | 18.7440 | 1.92e−14 | 8.58e−13 | 32.65 |
| 25% side plus roof | 035 | 0.710643 | 8.8830 | 6.93e−14 | 2.94e−12 | 28.77 |
| 50% side plus roof | 036 | 1.330449 | 16.6306 | 1.71e−14 | 1.05e−12 | 23.63 |

All five passed the final-window, mass and stability checks with zero
bounding messages in their simpleFoam logs. The script exited 0. Run 032
reproduced 025. The same coarse combined case gave 1.345130 m³/s in 012,
so the numerical settings still affect Q. No extrapolation to fine meshes
or measured ventilation is justified. The standard simulation default
remains unchanged.

### Local wall refinement

Run 033 used the standard 1400-step baseline and the new
`--profile custom --mesh-config configs/meshing/airflow_walls.json` option.
Extending the medium local spacing to sidewalls and roof yielded 15199
tetrahedra. Maximum wall y⁺ fell from 760 to 623 on the sidewalls and
661 to 445 on the roof. See 014 and 033 logs/yPlus.log. The solver bounded
negative ε on steps 105 and 114. No further bounding occurred. The final
pressure residual was 1.14e−8 and absolute mass imbalance 1.38e−12 kg/s.
The run passed all convergence checks in 91.55 s.

| Grid | Q m³/s | Uc m/s | Δp Pa | Stagnant volume % |
|---|---:|---:|---:|---:|
| Medium 014 | 1.354468 | 0.232365 | −0.025646 | 2.256 |
| Refined walls 033 | 1.356984 | 0.240591 | −0.021278 | 2.569 |
| Fine 024 | 1.353886 | 0.250006 | −0.021270 | 2.151 |

Using the same signed change definition as above, 033 to 024 gives
−0.228% Q, +3.913% Uc and +0.037% Δp. Pressure difference and crop
mean agree more closely with 024 than they did on 014, while exchange
and stagnant volume agree less closely. These grids are not nested.
Keep the new profile optional. Wall treatment, stagnant regions and local
speeds still require study. Runs 031–036 include common-scale plots in
their respective visualizations directories.

## Closure audit and mesh recommendation

The [offline audit](phase_02_closure_audit.json) checked 13 archived runs.
All passed archive integrity checks. Twelve converged. The deliberately
included limited fine run 028 failed the residual criterion despite stable
fluxes. Its largest final-window residual was 1.58×10⁻⁴. The corresponding
maxima for 014, 024 and 033 were 8.26×10⁻¹¹, 5.60×10⁻⁸ and 1.76×10⁻⁸.
For 014 the native face sum gave 1.55×10⁻¹⁴ kg/s imbalance versus
1.49×10⁻¹⁴ kg/s from integrated histories. Both satisfy the unchanged limits.
Recomputed volume fractions below the configured speed cutoff agree with
the saved values for every audited greenhouse run.

For 026 the audit reconstructed the exact profile from the input geometry,
pressure drop and viscosity at all 2,400 equal-volume cell centres. No cells
were excluded. Vector RMSE (root mean squared error magnitude) was
3.4722×10⁻⁶ m/s and mean signed axial bias was +3.4722×10⁻⁶ m/s.
Relative vector L2 and discharge errors reproduce 0.3423% and +0.500%.
Measurement uncertainty does not apply to this analytical reference.

**Use medium 014 for bulk exchange and ACH in the controlled baseline.**
The fine solve took about 15.7 times as long for a −0.043% change in Q.
Use coarse only for controlled screening and retain 033 and 024 as sensitivity
checks. No tested grid qualifies local results for design. Effective sizes
(V/N)^(1/3) for 012/014/024 were 0.400/0.303/0.209 m, with ratios 1.321
and 1.445. Q reverses trend and successive absolute changes in crop speed
and pressure grow. The [asymptotic convergence assumptions](https://www.grc.nasa.gov/WWW/wind/valid/tutorial/spatconv.html)
remain unsupported. No GCI, observed order or uncertainty bound follows from
the small Q change. The wall-only comparison is outside that sequence.

[OpenCFD wall-function guidance](https://doc.openfoam.com/2606/tools/processing/models/turbulence/ras/wall-functions/)
places the first centre roughly at y⁺ 30–300 for high-Re treatment.
This diagnostic range is separate from the solver convergence criteria.
All four grids extend outside it. On 033 the minimum ground value was 21.0
while sidewalls reached 622.6. Further uniform refinement could lower
already low values. Patch extrema alone cannot establish affected wall area.
The existing targeted study suffices for sensitivity review. No new production
solve was performed. A wall-normal spacing and closure study is needed before
relying on shear, separation or stagnant-zone boundaries.

## Physical validation and wind direction

The [literature review](../../research/literature_review/phase_02_ventilation_benchmarks.md)
screened six ventilation and three pressure studies. No experimental pair
matched the archived geometry, vent conditions, forcing and observable with
usable uncertainty. Experimental bias, MAE and RMSE are undefined (N = 0).
For example, [López et al.](https://doi.org/10.3390/s111009820) report
side-sonic accuracy ±0.04 m/s and roof-sonic accuracy 2% for a screened,
cropped three-span greenhouse. These specifications cannot quantify the
uncertainty of the present exchange rate.

[Kwon et al.](https://doi.org/10.1016/j.biosystemseng.2015.11.007) measured
structural pressure coefficients. No applicable open-vent reservoir map
was established. Directional prediction requires compatible pressure data
or a verified exterior atmospheric domain. No coefficients were assigned.

## Reproduction and changed files

Run the [installation and case commands](../../docs/phases/phase_02_airflow.md)
from the repository root. A fresh default CLI run **030** reproduced 014's
Q, crop mean and pressure difference exactly on the same installation.
The launcher lives in temporary storage on the test machine. A separate
host has not been tested. All large outputs are local and excluded from Git.

- Inspect `artifacts/runs/run_000030/visualizations/sections.png` for speed,
  vectors, gauge pressure and low-speed areas. The same directory contains
  `streamlines.png` and `residuals.png`. The analytical comparison is in
  `artifacts/runs/run_000026/visualizations/channel.png`. Shared RANS scales
  were generated for 012, 014, 024, 029, 027 and 028. Treat the last
  case as a diagnostic of nonconvergence only.
- Per-run inputs, mesh, solver workspace, native logs, histories and
  `summary.json` support the tables. In particular see
  `diagnostics/{solver_mesh.json,airflow.json,residuals.csv,mass_balance.csv}`,
  `fields/airflow.{npz,vtu}` and `logs/{simpleFoam,yPlus}.log` for 014.
- Engine changes under `engine/src/polyhouse/` include `core/models/airflow.py`,
  `solvers/base/__init__.py`, `solvers/adapters/openfoam*.py` and `process.py`,
  `simulation/runner/{mesh_import,airflow}.py`, `postprocessing/airflow*.py`,
  `cli/__main__.py` and packaged resource links. The adapters own native
  execution. The runner consumes solver contracts. No web stack is required.
- Inputs and interfaces include `configs/solvers/`, `cases/benchmarks/airflow/`,
  `contracts/{case,results,run_manifest}.schema.json`, engine project metadata and the case-insensitive source exception in `.gitignore`.
  Verification uses `tests/{unit,integration,physics_verification}/` and
  `scripts/{compare_airflow,airflow_wall_check,verify_vent_layouts}.py`.
  Documentation includes the linked decision, model, assumptions, phase
  guide, implementation plan and repository, adapter and contract READMEs.

With the launcher and Python environment from the guide active, the final
commands were equivalent to the following (Bash or zsh).

```sh
python -m pytest -c engine/pyproject.toml -q --tb=short tests
ruff check --config engine/pyproject.toml engine/src tests scripts/{verify_vent_layouts,compare_airflow,airflow_wall_check,audit_airflow_closure}.py
ruff format --config engine/pyproject.toml --check engine/src tests scripts/{verify_vent_layouts,compare_airflow,airflow_wall_check,audit_airflow_closure}.py
mypy --config-file engine/pyproject.toml engine/src scripts/{verify_vent_layouts,compare_airflow,airflow_wall_check,audit_airflow_closure}.py
python scripts/audit_airflow_closure.py artifacts/runs/run_0000{12,13,14,24,26,28,30,31,32,33,34,35,36}
git diff --check
```

The [native-enabled closure suite](phase_02_closure_pytest.txt) passed
**114 tests in 39.81 s**, with no skips. Ruff passed, 123 files were
formatted correctly and strict mypy found no issues in 103 source files.
Regression coverage comes from the existing unit, integration and physics
tests. The dedicated Phase 07 regression directory remains a scaffold.

## Methods and review

Superpowers brainstorming, writing-plans, executing-plans, test-driven-development,
systematic-debugging, requesting-code-review and verification-before-completion
guided staging, mesh review and evidence checks. The mesh review was limited
to interchange and topology. Context7 and installed v2606 examples informed
implementation. Project skills used were cfd-engineering, polyhouse-geometry,
simulation-debugging, scientific-validation and phase-gate-review.
Scientific-critical-thinking, experimental-design, uncertainty-and-units,
scientific-visualization, matplotlib and scientific-writing guided comparisons,
plots and reporting. See Kassis, Agarwal, He, Patel and Brueckner (2026),
[Scientific Agent Skills](https://arxiv.org/abs/2609.00065).

## Phase gate

### Mandatory V0.2 checks

| Criterion | Status | Evidence and reason |
|---|---|---|
| Airflow solver choice and version | PASSED | Decision record and 030 logs/version.log |
| Native mesh import | PASSED | 005–007 logs/checkMesh.log and 030 diagnostics/solver_mesh.json |
| Boundary, cell and face group preservation | PASSED | 030 topology audit, seven exterior patches and both canopy zones |
| Isothermal baseline execution | PASSED | 014 and 030 manifests |
| Residual and integral stability | PASSED | 014 and 024 histories, all final 50 steps |
| Mass conservation | PASSED | 014 mass_balance.csv and the grid tables |
| Velocity and pressure fields | PASSED | 030 fields and rendered sections |
| ACH and stagnant volume | PASSED | 013 rest check, 014 metrics and native zero-force test |
| Analytical and controlled benchmarks | PASSED | 026 velocity error and discharge, 016, 018, 019 and 025 |
| Mesh sensitivity evaluated | PASSED | 009–011 and 012/014/024 comparisons, no independence claim |
| Matched coarse layout sweep | PASSED | 031, 032, 034–036 using the same settings. Original 017 remains nonconverged. |
| Native testing and geometry regression | PASSED | 114 tests plus Ruff and mypy above |
| Run isolation, SI and serialization | PASSED | 030 input snapshots, schemas, hashes and offline validation |
| Repeated local execution | PASSED | 014 and 030 match on all three comparison measures |
| Prescribed-pressure fallback | PASSED | Boundary definitions, coefficient matching tests in tests/unit/test_airflow.py and literature review above |

### Broader claims outside the controlled milestone

| Criterion | Status | Evidence and reason |
|---|---|---|
| Original orifice/windward–leeward correlation and literature comparison | BLOCKED | No applicable independent discharge or loss coefficient for 016/031. The ideal speed scale alone cannot verify a real opening. |
| Independent greenhouse validation | BLOCKED | No matched measurements with uncertainty in the reviewed studies |
| Local mesh independence and wall adequacy | BLOCKED | Grid trends and wall diagnostics above |
| Direction-dependent prediction | BLOCKED | No matching exterior data. The prescribed-pressure fallback covers controlled verification only |

**Disposition — READY for the controlled V0.2 milestone.** The explicit
pressure fallback and conditional direction tests in the milestone brief
resolve the earlier scope question. The broader original specification
remains incomplete. This review does not certify transient flow, canopy
drag, screens, exterior winds, or a second-host reproduction.

**Phase 03 is next in sequence.** The airflow milestone is ready for handoff.
Project-wide clearance remains pending the Phase 00 radiation solver decision
and outstanding research and contract prerequisites. Phase 03 was not started.
