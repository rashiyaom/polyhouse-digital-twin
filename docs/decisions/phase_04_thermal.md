# V0.4 · Controlled steady dry heat transfer

Use native linear tetrahedral finite elements for 3D air conduction on
the archived Phase 01 mesh, a conservative upwind transport network for
ventilation, and lumped temperature nodes for solids and leaves. Drive
the vent network from a Boussinesq hydrostatic pressure difference and
iterate it with volume-mean temperature. Use a well mixed radiant
enclosure for interior longwave transfer. This resolves spatial loads,
keeps a checkable watt budget and needs no new external CFD runtime.
A single lumped air zone would lose hotspots. A buoyant OpenFOAM run
would need separate pressure, turbulence and thermal patch validation.
Preserve the accepted isothermal adapter unchanged. Defer full 3D
momentum coupling, wind and humidity. No V0.2 wind forcing is implied.

Verify the stack law separately against two equal openings. Check
laminar Boussinesq recirculation independently with a square cavity
streamfunction solver. A cavity cannot validate greenhouse flow paths.
Use the mean Nusselt number at Ra = 1000 and Pr = 0.71, de Vahl Davis
[Table V](https://doi.org/10.1002/fld.1650030305), 1.118, with the
paper's 0.1% low-Rayleigh numerical accuracy as the comparison scale.
Check refinement before second-order Richardson extrapolation.

Use affine exactness in 1D and 3D with a roundoff allowance for sparse
solves. Compare nonlinear temperature updates to 1e-7 K and energy
imbalance to 1e-8 of total absolute boundary and input watts (1e-8 W
absolute floor), far below the displayed 0.01 K and 0.01 W. Check
mass at 1e-10 kg/s for algebraic closure and report local residuals.
These are verification tolerances only. No calibration to field data.
