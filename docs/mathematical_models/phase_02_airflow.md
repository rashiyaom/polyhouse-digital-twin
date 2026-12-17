# Isothermal incompressible airflow specification

Scope and limits are in `docs/assumptions/phase_02_airflow.md`; the solver
selection is `docs/decisions/phase_00_airflow_solver.md`.

For constant density rho (kg/m³), velocity U (m/s), pressure p (Pa) and
dynamic viscosity mu (Pa s), the steady laminar equations are

```text
div U = 0
rho div(U tensor U) = -grad p + div[mu (grad U + transpose(grad U))]
nu = mu / rho                                      [m²/s]
```

## Steady Reynolds-averaged model

For turbulent runs, U denotes mean motion. The standard k–ε closure uses
eddy viscosity νt (m²/s), turbulent kinetic energy k (m²/s²) and its dissipation
ε (m²/s³). The incompressible stress uses ν + νt with the isotropic stress
absorbed into the solver pressure. For S = sym(grad U), production G = 2νt S:S.

```text
νt = Cμ k²/ε
div(U k) = div[(ν + νt/σk) grad k] + G − ε
div(U ε) = div[(ν + νt/σε) grad ε] + (ε/k)(C1 G − C2 ε)
```

Use v2606 standard kEpsilon coefficients (Cμ 0.09, C1 1.44, C2 1.92,
σk 1, σε 1.3). See the installed source
`src/TurbulenceModels/turbulenceModels/RAS/kEpsilon/kEpsilon.C` and
`tutorials/incompressible/simpleFoam/pitzDaily`. With pressure scale
V = √(2 Δp/ρ), intensity I and mixing length L, inlet k = 1.5 (I V)²
and ε = Cμ^(3/4) k^(3/2)/L. Openings use inletOutlet on k and ε.
Solid walls use kqRWallFunction, epsilonWallFunction and nutkWallFunction.
The report assesses wall distance and sensitivity.

The OpenFOAM incompressible pressure field is kinematic gauge pressure
`p_kin = (p_absolute - p_reference)/rho` in m²/s². Export gauge pressure
`p_gauge = rho p_kin` in Pa, and retain the reference pressure in metadata.
Uniform reference pressure cannot drive incompressible flow.

## Boundaries and coordinates

Stationary ground, roof, cladding and closed vent patches have no-slip velocity
and zero normal pressure gradient. Canopy cell zones remain the same fluid,
with no drag term in this phase. Their interfaces are interior faces.

Controlled open vents use prescribed reservoir total gauge pressures and a
velocity condition that switches with the computed flux. With incompressible
`totalPressure`, pressure is reduced by U²/2 on inflow and prescribed on
outflow; `pressureInletOutletVelocity` allows the solution to choose direction.
These are verification boundary data, not measured exterior wind pressures.

Meteorological direction is the direction wind comes FROM, clockwise from
geographic north. Its global vector is
`(-speed sin(direction), -speed cos(direction), 0)` in east/north/up axes.
Apply Phase 01 `to_local` only to obtain a local vector. Exported mesh coordinates
already include azimuth; do not rotate those coordinates again.

## Conservation and ventilation definitions

For each boundary face with outward signed volume flux phi_f (m³/s):

```text
Q_in  = sum(max(-phi_f, 0))
Q_out = sum(max( phi_f, 0))
mass_error = rho abs(Q_out - Q_in)                    [kg/s]
relative_mass_error = abs(Q_out-Q_in)/max(Q_in,Q_out)
Q_exchange = (Q_in + Q_out)/2                         [m³/s]
ACH = 3600 Q_exchange / interior_volume               [1/h]
```

For exactly zero exchange, relative mass error is zero only if both fluxes
are zero. Report absolute balance too, so tiny flow does not make a misleading
relative criterion. Compute inflow/outflow facewise: net patch flux alone
cannot detect simultaneous opposing flows. Do not sum inlet and outlet rates
as two independent exchanges. Unbalanced flow is not accepted ventilation.

Report volume-weighted mean speed and stagnant volume fraction, and area-weighted
crop-height slice statistics. A zero-speed direction is undefined, not a unit
vector. Stagnation thresholds are analysis choices, not universal crop limits.

Convergence requires finite computed fields, sufficiently small pressure and
velocity residuals, conservation closure and stable integrated vent flows over
a declared iteration window. A successful process exit or residual reduction
alone does not establish convergence.

References: installed OpenCFD v2606 `simpleFoam` source/tutorials and
[totalPressure](https://doc.openfoam.com/2606/tools/processing/boundary-conditions/rtm/derived/inletOutlet/totalPressure/),
[pressureInletOutletVelocity](https://doc.openfoam.com/2606/tools/processing/boundary-conditions/rtm/derived/outlet/pressureInletOutletVelocity/).
