# Steady dry thermal model

See the [decision](../decisions/phase_04_thermal.md), [assumptions](../assumptions/phase_04_thermal.md)
and [verification](../../validation/reports/phase_04_verification.md).
Use global east, north, up in metres. Air temperature T is in K.
All balances use positive incoming solar power and positive outgoing losses.

## Solid and leaf exchange

Read one validated, simultaneous [radiation snapshot](../architecture/radiation_thermal_handoff.md).
Each ground or cover triangle receives Q = A × surface_flux_w_m2.
On the envelope this deposits the combined cover, structure and net power
on the outer skin. Ground receives its own absorption on the inside.
Leaf area in each porous cell is V LAI/H. The leaf node receives
V × source_w_m3. No other shortwave term is applied.

A surface or leaf i exchanges hᵢ Aᵢ(Tᵢ−Tₐ) with the adjacent air.
Divide the conductance equally among its triangle or tetrahedron vertices
and apply equal and opposite terms. Interior gray radiation is
εσ Aᵢ(Tᵢ⁴−Tᵣ⁴) to a common radiant node with zero net power.
Temperature differences multiply the exact secant εσ(a+b)(a²+b²).
Internal exchanges cancel in the integrated heat balance.

For an inner cover node, convection and radiation losses equal
A(Tₒ−Tᵢ)/Rcover from the outer node. With F = (1 + |n_z|)/2 for the
gable walls and roof, the outer heat balance in W is

```text
Q = A [(Tₒ−Tᵢ)/Rcover + h_out(Tₒ−T_out)
    + εσ F (Tₒ⁴−T_sky⁴) + εσ (1−F)(Tₒ⁴−T_out⁴)].
```

Eliminate this outer node algebraically in each linear solve. Ground
losses include A(Tᵢ−T_soil)/Rsoil. Leaf power goes to sensible convection
and interior radiation. The closed [slab reference](phase_04_conduction.md)
provides a separate exact limit for conduction and sheet absorption.

## Air and stack exchange

Use the Boussinesq hydrostatic approximation with β = 1/T_out and
fixed reference density ρ. For volume mean excess ΔT, a vent triangle
at centroid height z has head H = g β ΔT (z−z₀) in m²/s².
Outward mass flow is ρ C_d A sign(H) √(2|H|) kg/s. Find neutral height
z₀ by bracketing the zero of the summed flow across triangle heights.
This is a dry, wind-free specialization of a [pressure network](https://bigladdersoftware.com/epx/docs/25-2/engineering-reference/airflownetwork-model.html).
At a common elevation or zero excess the modeled stack flow is zero.

Distribute each boundary flux equally over its three vertices. With
oriented incidence B (+1 at the start), use one edge per tetrahedron
vertex pair and Wₑ = V/length². Solve B W Bᵀ φ = −m_boundary with one
fixed potential. The edge transport m = W Bᵀ φ minimizes Σ mₑ²/Wₑ
subject to nodal mass balance. This is an assumed redistribution of
the calculated vent flux. It supplies no local velocity or CFD
pressure. Solve at a 1 K excess once, scale by √|ΔT/1 K| and reverse
directions for cold interiors. The transposed upwind matrix reverses
the balanced flow including boundary terms.

For linear tetrahedral basis N, assemble the element conductance
Kᵢⱼ = ρ cₚ α_eff V ∇Nᵢ·∇Nⱼ in W/K. Solve for T−T_out. Add first-order
upwind enthalpy transport cₚ m (T_upstream−T_out) along directed edges,
using zero reference enthalpy at inlets and local air at outlets. Add
the vertex exchanges above. Update mean buoyancy and radiation
coefficients by relaxed fixed-point iteration. No thermal storage.

The global residual is solar absorption minus soil conduction, outdoor
convection, sky and surroundings radiation, and net vent enthalpy.
The iteration log records pre-relaxation maximum temperature correction,
maximum absolute reduced equation defect, global W residual, exchange
and maximum nodal or net mass defect. All configured checks must pass.
Revalidation uses the stored absolute temperatures, fourth powers and
mass rates to independently integrate external losses.

## Independent square cavity

Unit side, left hot θ=1, right cold θ=0, horizontal walls insulated,
all walls no slip. Normalize speed by α/L. For u=ψ_z and w=−ψ_x solve

```text
−∇²ψ = ω
−∇²ω + (u ω_x + w ω_z)/Pr = Ra θ_x
−∇²θ + u θ_x + w θ_z = 0
Nu_mean = 1 + integral over unit square of u θ
```

Use centred differences, zero streamfunction on the perimeter, wall
vorticity −2ψ_adjacent/h² and mirrored temperature ghosts. Iterate the
coupled streamfunction-vorticity block and temperature solve. Integrate
the advective term by the trapezoid rule. The conductive integral is
one by the fixed side temperatures. This benchmark tests the laminar
Boussinesq equations separately from the vent network.
