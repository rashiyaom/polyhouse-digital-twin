# Steady layered conduction reference

[Assumptions](../assumptions/phase_04_conduction.md) and
[verification](../../validation/reports/phase_04_verification.md)

In a plane layer, Fourier flux q = −k dT/dx points along +x for falling
temperature. Steady conservation gives dq/dx = g, where g is uniform
generation in W/m³. For thickness L set R = L/k and H = gL. The exact
temperature drop is R(q_in + H/2). A sheet source S in W/m² on the right
interface increases the flux entering the next layer by S.

Set B₁ = 0 and Bᵢ₊₁ = Bᵢ + Hᵢ + Sᵢ with zero final sheet. For prescribed
end temperatures, q_left = [T_left − T_right − Σ Rᵢ(Bᵢ + Hᵢ/2)] / Σ Rᵢ.
March across the layers using q_in = q_left + Bᵢ. Report the flux after
each sheet. Reconstruct the two exterior fluxes from adjacent face
temperatures and half-layer generation. The heat surplus per area is
q_left + Σ H + Σ S − q_right. Multiply by face area once to obtain W.
