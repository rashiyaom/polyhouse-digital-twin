# Controlled one-way moisture assumptions

The [daytime scenario](../../configs/humidity/baseline.json) uses 60% exterior RH,
10% effective wet ground, the archived site pressure and dry temperatures.
These are illustrative inputs. The pressure-driven Phase 02 velocity
magnitudes influence leaf resistance only. They are a controlled proxy
from a different forcing scenario. Phase 04 stack flows alone advect
vapor. The two ventilation rates are never added. Identical case and mesh
bytes and matching cell centres are required.

The [cold-night test](../../configs/humidity/cold_night.json) uses 80%
exterior RH, zero solar input at 04:00 local time, 12 °C outdoor air,
−8 °C effective sky and 18 °C deep soil. The sky is a radiative boundary.
The air and wettable surfaces remain above freezing. We selected humidity
after checking the dry thermal range to exercise surface deposition while
avoiding airborne fog. This is a designed numerical control. Simultaneous
changes in forcing preclude attributing the day/night differences to RH alone.

The resistance at 1 m/s, speed floor, PAR and vapor deficit response
scales and minimum stomatal resistance are design assumptions. No
crop-specific calibration, water stress, liquid storage or leaf wetness
is inferred. The aerodynamic law is normalized to a 1 m/s reference.
Ground water is unlimited. Deposition drains immediately. No wet
cladding re-evaporation is included. Transport assumes equal effective
heat and vapor diffusivities and fixed carrier mass. The model requires
ventilation and rejects fog. Psychrometrics are limited to liquid water
from 273.15 to 373.15 K, below the local boiling pressure. No frost model.

The dry temperatures and radiation stay fixed. Leaf latent power is a
diagnostic. It has not been deducted from the thermal solution. Coupled
latent cooling and thermal feedback belong to Phase 06. Neither the
scenario nor its humidity is observational evidence.

The 10⁻¹⁰ kg/s conservation limit follows the Phase 04 algebraic mass
check. It tests numerical closure. Parameter uncertainty and measurement
error remain unquantified. See [equations](../mathematical_models/phase_05_humidity.md).
