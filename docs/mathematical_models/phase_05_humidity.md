# Phase 05 · Steady water vapor

Read with the [scope and assumptions](../assumptions/phase_05_humidity.md).
Use K, Pa, kg/s and a moist-air mass basis throughout.

For T in K, use the [liquid saturation correlation, Table 1](https://umu.diva-portal.org/smash/get/diva2%3A1796984/FULLTEXT01.pdf#page=13).
With natural logarithms and saturation pressure in Pa,

```text
ln(es) = −5800.2206/T + 1.3914993 − 0.048640239 T
         + 4.1764768e−5 T² − 1.4452093e−8 T³ + 6.5459673 ln(T)
q = ε e / [p − (1−ε)e]       ε = 0.621945
e = p q / [ε + (1−ε) q]     RH = e/es
```

Invert es by bracketing for liquid dew point. The comparison to
[ASHRAE Fundamentals, SI chapter 1](https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch01/F25_Ch01_si.aspx)
uses humidity ratio W = q/(1−q), kg water per kg dry air.
Use [FAO latent heat](https://www.fao.org/4/y7223e/y7223e.pdf#page=124)
λ = 2,501,000 − 2361(T−273.15) J/kg.

## Sources and sinks

Use a leaf-area form of the [Penman–Monteith resistance equation](https://www.fao.org/4/X0490e/x0490e06.htm).
For leaf area A = V LAI/H, net R in W/m² leaf is absorbed shortwave
watts divided by A minus the archived dry leaf's net gray longwave loss.
With D = max(es−e,0), Δ = des/dT and γ = cₚ p/(ελ),

```text
ra = rb / sqrt(max(u, u_min) / (1 m/s))
gs = PAR/(PAR + PAR_half) / [(1 + D/D_half) rs_min]
ṁleaf = A max(0, Δ R + ρ cp D/ra) gs / {λ [Δ gs + γ (gs + 1/ra)]}
```

The assumed stomatal conductance gs vanishes in darkness.
Local PAR is horizontal W/m². The speed u is a matched cell magnitude.
Surface transfer G = A_face h_inside/cₚ in kg/s uses unit Lewis number.
Wet soil evaporation is f_wet G max(qsat(Tsurface)−qface,0). All solid
faces can remove G max(qface−qsat(Tsurface),0) as condensate.

## Transport

Solve the steady dilute scalar equation with the [thermal](phase_04_thermal.md)
tetrahedral basis, ρ α_eff diffusion and conservative upwind air mass
transport. Reconstruct the stack network and require agreement with
archived vent flows. Incoming vapor uses outdoor q. Outgoing vapor
uses triangular mean q. Evaluate leaf fluxes at cell means and distribute
equally to four vertices. Surface means and loads use three vertices.
Update active surface terms implicitly and leaves by relaxed fixed point.
Reject supersaturation and unconverged results. Save every iteration's
nodal maximum and global surplus in kg/s.

```text
surplus = inlet + transpiration + soil evaporation − condensation − outlet
```
