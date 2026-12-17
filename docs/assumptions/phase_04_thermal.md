# Phase 04 applicability and inputs

[Baseline SI values](../../configs/thermal/baseline.json) define a controlled,
dry, instantaneous equilibrium with no wind, fans or thermal inertia.
They are assumptions for verification. The term “steady” means fixed
loads until balance, even when the actual solar load would change.

* Exterior air 298.15 K, effective sky 285.15 K, deep soil 296.15 K.
  The thermal reservoir is prescribed separately from the solar-position
  refraction inputs. Atmospheric density 1.1 kg/m³, cₚ 1005 J/(kg K).
  Effective diffusivity 0.04 m²/s represents unresolved mixing.
  This parameter and the graph routing affect local temperature gradients.
* Fixed indoor, outdoor and leaf films of 5, 10 and 8 W/(m² K).
  Cover and soil resistances 0.002 and 0.25 m² K/W. Ground is a single
  surface coupled to a deep reservoir. Net and frame are thermally
  lumped with the cladding. Closed vent panels act as cover.
* Emissivity 0.9, [CODATA Stefan–Boltzmann constant](https://physics.nist.gov/cuu/pdf/wallet_2022.pdf).
  One common interior radiation temperature approximates view factors.
  Outside surfaces see unobstructed sky and ambient-temperature surroundings.
  No longwave transmission through apertures or wavelength-selective film.
* Boussinesq density differences only enter buoyancy. Gravity is downward,
  magnitude 9.80665 m/s². Uniform discharge coefficient 0.60 is assumed.
  Only open vent triangles carry mass. Pressure-driven Phase 02 airflow
  is excluded to avoid prescribing inconsistent mass rates. Volume-mean
  hydrostatics neglect stratification in the pressure calculation.
* Porous cells contain both air and a separate leaf thermal node for
  positive LAI. No latent cooling, water balance, plant drag or condensation.
  There is no role for a moisture residual in this dry system.
* Hotspots use the hottest tetrahedron-mean air temperature with lowest
  zero-based cell index breaking ties. The plotted field interpolates
  nodal temperatures, so its extremes can differ. A hotspot is specific
  to its mesh and parameters. No agronomic threshold is assumed.

Independent [cavity inputs](../../configs/thermal/cavity.json) specify a
nondimensional laminar benchmark. Its numerical agreement gives no
experimental accuracy bound for greenhouse stack flows or temperatures.
Use measured optical loads, calibrated material, ventilation and mixing
parameters and independent temperature observations before site use.
