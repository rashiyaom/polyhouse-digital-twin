# Phase 02 airflow assumptions and verification limits

- Interior-only, rigid, stationary single-span gable geometry from V0.1, SI metres,
  global east/north/up coordinates, z=0 ground. Geometry opening fractions change
  actual open areas; they are not empirical discharge coefficients.
- Single-phase Newtonian air, constant density and viscosity, incompressible and
  isothermal. No solar, temperature, buoyancy, humidity, transpiration or canopy
  drag. Canopy zones contribute to the full fluid volume.
- A steady result is admissible only when the recorded numerical and integral
  diagnostics support it. Nonconvergent cases remain nonconverged.
- No supported exterior pressure-coefficient dataset exists in this checkout.
  Prescribed vent pressures are controlled verification inputs, not a prediction
  of exterior pressure from wind. Wind orientation sensitivity requires such
  data or a separately verified external atmospheric domain.
- Laminar calculations require a stated low-Reynolds regime or analytical
  benchmark. RANS requires explicit turbulence inputs and a separate closure/
  near-wall adequacy assessment; unstructured mesh quality alone is insufficient.
- Native OpenFOAM mesh diagnostics and Phase 01 quality diagnostics have different
  definitions. Their skewness/aspect-ratio numbers must not be compared as if
  they were the same metric.
- No physical validation can be claimed without independent experimental or
  literature data with comparable geometry, inputs and uncertainties. Mesh
  sensitivity is numerical evidence, not physical validation.
- Reference pressure, air properties, imposed pressure differences, solver
  tolerances and analysis thresholds require explicit units, source and notes
  in configuration snapshots. Unavailable data remain unavailable.

See `docs/mathematical_models/phase_02_airflow.md` for governing equations,
pressure definitions, wind-vector convention and ventilation accounting.

## Design of the controlled tests

The configurations in `configs/solvers/airflow_*.json` carry the units, source
and rationale for each input. Air density 1.2 kg/m³, dynamic viscosity
1.8×10⁻⁵ Pa s (ν = 1.5×10⁻⁵ m²/s) and reference atmosphere 101325 Pa
are controlled inputs. The horizontal length scale is 12 m. The pressure-scale
Reynolds number V·12/ν is about 1.03×10⁶ for a 1 Pa span. Steady RANS is an
economical way to explore mean recirculation at that scale. The standard
k–ε model assumes isotropic eddy viscosity. Separation, jet mixing and wall
shear in this geometry need separate validation. Intensity 5% and length
0.07 m parameterize inlet turbulence for this test only. No measured inlet
spectrum, screen loss or crop resistance is included.

At 10⁻⁹ Pa the Reynolds estimate is 32.66. The laminar configuration uses a
conservative screening ceiling of 100 for this verification exercise. It is
not a transition correlation. The ideal channel has its own geometry and
analytical reference. The rest case tests zero forcing.

At z = 1.5 m the crop slice characterizes spatial variation in the fluid.
The RANS low-speed cutoff 0.05 m/s is about 4% of the 1 Pa speed scale.
The low-Re test uses 10⁻⁵ m/s. These cutoffs allow repeatable comparisons
within a study. They carry no agronomic or plant-health interpretation.

## Exterior forcing

The [reviewed wind-tunnel, leakage and ventilation studies](../../research/literature_review/phase_02_ventilation_benchmarks.md)
do not establish a transferable reservoir coefficient table for this exact
geometry, vent state, reference height and incidence. The verification studies
therefore specify pressures directly. An exterior mesh is unnecessary for these
controlled tests. For predictive orientation studies supply applicable,
independently supported pressure coefficients or verify a coupled exterior
atmospheric domain including inflow profiles, terrain and domain-size effects.
The current implementation resolves interior flow only.
The boundary condition uses total pressure on inflow and static pressure
on outflow. Using surface static or peak structural load coefficients directly
would require evidence that they represent the same boundary quantity.
