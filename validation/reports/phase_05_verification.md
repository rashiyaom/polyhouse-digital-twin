# Phase 05 · Initial verification checkpoint

**In progress.** [Run 054](phase_05_audit.json) used verified medium
thermal 051 (light 038) and airflow 014. No production runs from earlier
phases were repeated. This is one steady, dry-temperature case with
assumed outdoor RH 60%. The volume-weighted mean of cell RH was 52.59%,
range 45.21–61.37%. Local air warming can lower relative humidity even
when the outgoing air carries more water.

| Water path | kg/s |
|---|---:|
| Vent inlet | 0.01310524041 |
| Soil evaporation | 0.00525602320 |
| Leaf transpiration | 0.00192285975 |
| Vent outlet | 0.02028412330 |
| Surface condensation | 0 |

After 21 iterations the unrounded global surplus was 6.39 × 10⁻¹¹ kg/s.
Maximum nodal defect was 8.55 × 10⁻¹³ kg/s. Both met 10⁻¹⁰ kg/s.
Archive validation checked parent identities, copied input hashes, mesh
mapping, vapor and latent fields, inlet, outlet and integral source rates.

| Check | Initial evidence |
|---|---|
| Psychrometrics | ASHRAE 2025 Fundamentals SI [chapter 1, Table 2](https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch01/F25_Ch01_si.aspx) at 101325 Pa. Model humidity-ratio errors at 10, 20, 25, 30 and 40 °C were −0.426%, −0.447%, −0.455%, −0.477% and −0.534%. All within the chapter's 0.7% perfect-gas comparison bound. |
| Transpiration | Independent resistance form using a numerical saturation slope, two speeds and darkness passed. |
| Condensation | A cold surface removed vapor. An analytical control volume with inlet 0.8 kg/s, q = 0.018, transfer 0.2 kg/s and wall saturation q = 0.008 recovered 0.0016 kg/s deposition. The daytime archive had no active sink. |
| Quality | 22 targeted tests passed across humidity, thermal and radiation. Ruff lint and format passed. Strict mypy passed on the engine, scripts and new tests. |

The full regression suite and an end-to-end condensing greenhouse case
remain for the phase review. No independent crop or humidity measurements
were available. Refer to [limitations](../../docs/assumptions/phase_05_humidity.md)
and the [reproduction guide](../../docs/phases/phase_05_humidity.md).
