# Phase 02 · Steady isothermal ventilation

**V0.2 accepted on 17 December 2026 for controlled numerical verification.**
Use the medium profile for baseline bulk exchange. Local speeds, wall shear
and wind-driven predictions remain unqualified for design. See the
[acceptance basis](../decisions/phase_02_closure.md).

The standalone engine solves the Phase 01
single-span gable interior with reversible, pressure-driven vents. The
[verification report](../../validation/reports/phase_02_verification.md)
separates converged cases from unsuccessful attempts. See the [solver decision](../decisions/phase_00_airflow_solver.md),
[model and balances](../mathematical_models/phase_02_airflow.md) and
[assumptions](../assumptions/phase_02_airflow.md).

## Reproduce from the repository root

Use Python 3.12, uv and OpenCFD OpenFOAM v2606. The solver is external to
the Python environment. On macOS the verification used the
[community v2.3.0 package](https://github.com/gerlero/openfoam-app/releases/tag/v2.3.0).
The following example uses a temporary install. The launcher mounts the app
volume. Recreate this directory after temporary storage is cleared.

```sh
uv sync --project engine --locked --inexact --extra dev
runtime=/tmp/polyhouse-openfoam-runtime
mkdir -p "$runtime"
curl -fL https://github.com/gerlero/openfoam-app/releases/download/v2.3.0/openfoam2606-app.zip -o "$runtime/openfoam.zip"
echo "10fc647fe8438ba2b20539f0aade93556e69d825b50b57deb4dd9ac77c768d0e  $runtime/openfoam.zip" | shasum -a 256 -c - &&
  ditto -x -k "$runtime/openfoam.zip" "$runtime"
export POLYHOUSE_OPENFOAM="$runtime/OpenFOAM-v2606.app/Contents/Resources/etc/openfoam"
"$POLYHOUSE_OPENFOAM" simpleFoam -help
```

Alternatively set the variable to an existing launcher accepting a command
and arguments. The CLI also accepts an activated OpenFOAM PATH with the
variable unset. Set the launcher explicitly for native integration tests.

```sh
export PATH="$PWD/engine/.venv/bin:$PATH"
export MPLCONFIGDIR=/tmp/polyhouse-mpl XDG_CACHE_HOME=/tmp/polyhouse-cache
casefile=cases/baseline/case.json
polyhouse simulate-airflow --case "$casefile" --profile medium
# Use the run ID printed by the command in place of this recorded example.
run=run_000014
polyhouse inspect-run --run "$run"
polyhouse validate-airflow --run "$run"
polyhouse visualize --run "$run" --field velocity
python scripts/airflow_wall_check.py "artifacts/runs/$run"
```

The default configuration is `configs/solvers/airflow_rans.json`. Use
`--no-previews` to defer plots. For a standalone import audit, run
`polyhouse generate-mesh --case "$casefile" --profile medium` and supply its
geometry run ID to `polyhouse check-airflow-mesh --run ID`.
A completed simulation or validation returns 0 for convergence, 2 for
nonconvergence and 1 for execution errors. Keep failed runs for diagnosis.

## Benchmarks and sensitivity

```sh
python -m polyhouse.solvers.adapters.openfoam_channel
polyhouse simulate-airflow --case "$casefile" --profile coarse --solver-config configs/solvers/airflow_zero.json
python scripts/verify_vent_layouts.py
# Reproduce the earlier four-case comparison including the failed side-only run.
python scripts/verify_vent_layouts.py --original
# Isolate the damping and correction limiter experiments.
for method in side_damped side_limited; do
  polyhouse simulate-airflow --case cases/benchmarks/airflow/side.json --profile coarse --solver-config "configs/solvers/airflow_$method.json"
done
for method in verification rans limited; do
  for grid in coarse medium fine; do
    polyhouse simulate-airflow --case "$casefile" --profile "$grid" --solver-config "configs/solvers/airflow_$method.json"
  done
done
polyhouse simulate-airflow --case "$casefile" --profile fine --solver-config configs/solvers/airflow_fine.json
polyhouse simulate-airflow --case "$casefile" --profile custom --mesh-config configs/meshing/airflow_walls.json
# Substitute the new run IDs, ordered coarse to fine.
python scripts/compare_airflow.py artifacts/runs/run_000009 artifacts/runs/run_000010 artifacts/runs/run_000011
polyhouse visualize --field velocity --run run_000014 --compare run_000012 run_000024
```

The layout script assigns +1 Pa to the first opening and 0 Pa to the second.
Its default compares opening, side, roof, partial and combined layouts on
coarse meshes with identical numerical settings from run 025. The separate
`simulate-airflow` command retains its original baseline settings. It exits 2 if any layout fails convergence.
Use `visualize` for those runs and the channel. The comparison script checks
native face fluxes and refuses mismatched studies. Shared color ranges apply
to runs rendered together. Run IDs are local, sequential and Git-ignored.

For a targeted wall study, `--mesh-config` selects a Phase 01 profile file.
The custom profile above keeps the medium 1.0 m global and 0.4 m local
sizes, adding the roof and sidewalls to the refined groups. The inputs
directory records the configuration and selected profile. Compare the
result with the medium and fine runs via `scripts/compare_airflow.py`
and inspect wall y⁺ via `scripts/airflow_wall_check.py`. This is a local
refinement experiment, separate from the three-grid comparison.

## Inputs and solve

- Geometry defines actual vent areas through opening fractions. Supply one
  gauge reservoir value in Pa per open patch. The calculated signed flux
  determines flow direction. Closed panels, cladding and ground are walls.
  Canopy regions remain fluid. There is no canopy momentum sink.
- Optional `wind` contains `speed_m_s`, `from_rad` clockwise from geographic
  north and `reference_height_m`. In prescribed mode wind is metadata.
  To use sourced effective reservoir coefficients set `purpose` to
  `supplied_pressure_coefficients`, leave `vent_pressures_pa` empty and supply
  `coefficients` with the exact case file SHA-256 in `case_sha256`,
  `local_from_rad`, `reference_height_m` and a patch-to-Cp map in `values`.
  Each gauge pressure is ½ρV²Cp. The angle must match wind direction minus
  house azimuth modulo 2π. Add provenance entries with units, source and notes
  for wind (`m/s, rad, m`) and coefficients (`1, rad, m`). No automatic
  coefficient interpolation or external flow solution is provided.
- Start with zero internal pressure and velocity and configured inlet k and ε
  for RANS. SIMPLE uses two nonorthogonal correctors, bounded first-order
  upwind convection, linear Gauss gradients and corrected diffusion.
  The limited study uses a 0.33 correction limiter. Pressure uses GAMG and
  velocity and turbulence use smoothSolver. Linear tolerance is 10⁻¹² with
  relative tolerance zero. Default relaxation factors are 0.3 for pressure,
  0.7 for velocity and 0.5 for k and ε. The baseline uses 1400 iterations.
- Require finite fields and the first normalized residual per equation in
  **each** of the final 50 iterations ≤10⁻⁷. Final absolute mass error must
  be ≤10⁻¹⁰ kg/s and relative error ≤10⁻³. Each vent's inflow and outflow
  range over the window must be ≤10⁻¹⁰ m³/s + 10⁻³ times its window maximum.
  These are numerical criteria. They cannot establish physical accuracy.

## Archived evidence

Within `artifacts/runs/run_XXXXXX/`, inspect `manifest.json`, `inputs/`,
`mesh/`, `solver_workspace/`, `logs/`, `summary.json` and `diagnostics/`.
The latter holds residuals and mass balance CSVs, JSON metrics and validation.
The solver-neutral runner tracks pending, running, converged, not_converged,
failed and cancelled states. The offline validator checks hashes, histories
and consistency. Geometry and airflow use separate contract branches.

`fields/airflow.npz` and `fields/airflow.vtu` expose solver fields in SI.
Gauge pressure is the kinematic solution multiplied by density. Speed-zero
direction is undefined. Headless PyVista and Matplotlib exports are under
`visualizations/`. Scripts and test commands are listed in the report.
