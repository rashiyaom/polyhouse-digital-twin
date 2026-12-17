# Shortwave inputs and limits

The [baseline configuration](../../configs/radiation/baseline.json) defines a
controlled scenario. All numerical site, weather, crop and material choices
are illustrative assumptions. Replace them with documented inputs for a
particular greenhouse. The [equations](../mathematical_models/phase_03_radiation.md)
describe their interpretation.

* Site is 18.52° N, 73.86° E, 560 m elevation. Assume 94,800 Pa, 298.15 K,
  ΔT = 69 s and Linke turbidity 3. The run uses 20 March 2026, 12:00 at
  UTC+05:30. Supply an ISO 8601 offset or Z. Temperature converts to °C
  only at the SPA boundary. Longitude is east-positive. Internally use
  radians. At zero building azimuth x is east, y north, z up. At clockwise
  azimuth θ, local components are (E cos θ − N sin θ, E sin θ + N cos θ, U).
* For measured mode use `weather.mode = "measured"`, a traceable `source`,
  `ghi_w_m2`, `dni_w_m2`, `dhi_w_m2` and `uncertainty_w_m2` in place of
  clear-sky settings. Supply the absolute allowance for the component
  residual from sensor uncertainties and synchronization. For independent
  standard uncertainties a first-order estimate is the root sum of squares
  of u_GHI, u_DHI, cos Z u_DNI and DNI sin Z u_Z (Z in radians). Document
  correlations and coverage if applicable. No uncertainty is inferred.
  Negative components and nonzero nighttime forcing are rejected.
* The hourly option samples 24 fixed-offset local clock hours under clear
  sky. No daylight-saving transition, cloud variability, twilight, terrain or
  weather interpolation. No daily integral, accumulated joules or DLI.

## Broadband optical assumptions

| Layer | Normal transmission | Reflection | Absorption | Angular slope |
|---|---:|---:|---:|---:|
| Polyethylene, selected | 0.85 | 0.10 | 0.05 | 0.05 |
| Polycarbonate, alternative | 0.75 | 0.15 | 0.10 | 0.05 |
| Ground | 0 | 0.20 | 0.80 | 0 |
| Roof strip | 0 | 0.30 | 0.70 | 0 |
| Ideal test nets, rating fraction r | 1 − r | 0.6 r | 0.4 r | 0 |

The five configured ratings are 0, 25, 50, 75 and 100%. The rating
selects a separate coefficient record. This particular sweep assumes
linear normal transmission. Manufacturer shade percentage alone cannot
establish solar or PAR transmission. The external net covers solid roof
by default, with walls or all solid cladding also selectable. Open vents
bypass both layers. The opaque roof strip spans x = 2.85–3.15 m along
the house length. Set `structure_x_m` to null to remove it. No other
frames, trusses, vent hardware, insect screens or external obstacles cast
shadows. The angular law is an approximation, especially near grazing.

The geometry supplies the row footprints and 2 m height. Species and
seedling, growing or mature stage are metadata. Specify LAI and geometry
for each stage. The generic mature baseline has LAI 3, LAD 1.5 m⁻¹,
G = 0.5 and intercepted absorptance 0.8. A controlled seedling test
changes LAI to 0.25 at fixed height to isolate its effect. No clumping,
leaf-angle variation, scattering redistribution, transpiration or growth.

The optional PAR energy fraction 0.45 and photon conversion 4.57 µmol/J
of PAR are illustrative daylight assumptions ([background on light
conversion](https://nph.onlinelibrary.wiley.com/doi/10.1111/j.1469-8137.2010.03505.x)).
A gray model cannot resolve spectral changes through nets or leaves.
Set both fields to null to omit these estimates. No measured optical
properties, field calibration, longwave radiation, temperature or
humidity are included.
