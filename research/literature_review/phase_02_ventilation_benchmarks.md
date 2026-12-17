# Phase 02 ventilation references and applicability · 16 December 2026

## Question and method

Can independent published measurements validate the **existing** 12 × 6 m,
3 m eave/5 m ridge gable simulations, with unobstructed area-controlled vents,
fluid canopy zones, isothermal air, and prescribed +1/0 Pa reservoir pressures?
Can published coefficients support wind-direction predictions for that case?

This is a focused, single-reviewer narrative search, not an exhaustive systematic
review. Discovery used web search of publisher and institutional records,
including ScienceDirect, J-STAGE, MDPI, Wageningen Research, Seoul National
University and indexed FAO AGRIS records. Two experimental papers were inspected
in full text; other candidates were assessed from accessible abstracts/records
and indexed publisher excerpts. Several direct ScienceDirect/API requests failed;
no inaccessible tables or uncertainties are treated as retrieved data. Nine
candidate reports are recorded below, with **zero usable matched experimental
pairs for the archived cases**. This does not establish that no suitable dataset
exists elsewhere.

Eligibility requires geometry and opening geometry, forcing/pressure convention,
wind reference height/direction, thermal regime, screens/crop resistance, sampling
locations and observable definitions to be matched or a justified similarity
transformation to be available. A numerical comparison additionally requires
independent measured values and a documented uncertainty basis. Similar ACH or
the words “single span” alone do not establish comparability.

## Experimental ventilation candidates

| Source and access | Evidence and decision for existing runs |
|---|---|
| Kittas, Boulard, Mermier & Papadakis (1996), [Wind Induced Air Exchange Rates in a Greenhouse Tunnel with Continuous Side Openings](https://doi.org/10.1006/jaer.1996.0078); indexed publisher abstract | Tracer-gas exchange, wind and inside/outside pressure measurements in a tunnel with continuous vents. Different roof/opening geometry and outdoor forcing. Useful future reference; no matched reservoir-pressure dataset or uncertainty budget retrieved. |
| Bartzanas, Boulard & Kittas (2004), [Effect of Vent Arrangement on Windward Ventilation of a Tunnel Greenhouse](https://doi.org/10.1016/j.biosystemseng.2003.10.006); indexed publisher abstract/method excerpt | Sonic velocities and tracer-gas ventilation with crops; tunnel roof and roll-up vents. Exclude direct pairing with the empty-equivalent gable interior. Matching the experiment would require geometry and crop/thermal/exterior inputs beyond these archived runs. Measurement uncertainty not retrieved. |
| Campen & Bot (2003), [Determination of greenhouse-specific aspects of ventilation using three-dimensional CFD](https://research.wur.nl/en/publications/determination-of-greenhouse-specific-aspects-of-ventilation-using/); institutional record | Spanish parral greenhouse, roll-up/flap roof vents and tracer-gas measurements. Published agreement within 15% belongs to that study; it is neither this project's error nor a measurement uncertainty or acceptance tolerance. Geometry and boundary mismatch. |
| Teitel & Wenger (2014), [Air exchange and ventilation efficiencies of a monospan greenhouse with one inflow and one outflow through longitudinal side openings](https://doi.org/10.1016/j.biosystemseng.2013.11.001); indexed publisher abstract | Rose crop and two longitudinal vents; compares tracer decay, CFD and a pressure-drop model. Tracer-derived exchange can differ from gross vent flow because mixing is imperfect. Crop, exterior forcing and observable differ. Paired data and uncertainty for a reproducible match were not retrieved. |
| López, Valera & Molina-Aiz (2011), [Sonic Anemometry to Measure Natural Ventilation in Greenhouses](https://doi.org/10.3390/s111009820); [full text](https://www.mdpi.com/1424-8220/11/10/9820), §§2.1–2.2, 3.1 | Measurements in a 24 × 20 m sector of a three-span greenhouse, screened vents and tomato crop. Wind and buoyancy both contribute. These differ from every archived controlled case. Instrument information is usable for planning measurement uncertainty, not validating this solver. |
| Tusi, Shimazu, Ochiai & Suzuki (2021), [Continuous Measurement of Greenhouse Ventilation Rate in Summer and Autumn via Heat and Water Vapor Balance Methods](https://doi.org/10.2525/ecb.59.41); [full PDF](https://www.jstage.jst.go.jp/article/ecb/59/2/59_41/_pdf/-char/en), pp. 42–44 | Single-span 3.25 × 5.00 × 2.80 m glasshouse, screened flap vents. Tracer tests without crops and heat/water-balance measurements with crops use 15-minute averages. Geometry, thermal forcing, screens and measurement definitions differ. No uncertainty budget supporting a comparison to our imposed pressures was identified. |

The strongest accessible measurement-method evidence is from López et al.:
reported instrument accuracies are ±0.04 m/s for side-vent 3D sonics, 2% for
roof-vent 2D sonics, ±5% for outside wind speed and ±5° for direction. These
specifications lack a stated probability distribution/coverage factor for use
as standard uncertainties here. Their mean airflow imbalance of 16.3% is a
measurement-consistency diagnostic, not a 95% uncertainty interval or a CFD
tolerance. Spatial sampling, sequential measurements and nonstationarity also
matter. None of these numbers is assigned to the Polyhouse runs.

**Physical validation status: BLOCKED for predictive claims; nonblocking for the
explicitly scoped V0.2 numerical-verification milestone.** Experimental MAE,
RMSE, bias and R² are **not calculated (N = 0 matched pairs)**, rather than zero.
The Poiseuille errors in the verification report compare against an exact
equation and remain numerical verification. The opening pressure-speed sanity
check supplies no experimentally determined discharge coefficient.

For a future eligible dataset, define signed error `e_i = simulation_i − measurement_i`
at matched locations/averaging intervals; report bias, MAE and RMSE in the
observable's SI units and the sample count. Use relative errors only with a
meaningful nonzero reference. Propagate measurement/input covariance through the
observation model, account separately for numerical uncertainty, and declare the
coverage convention before judging discrepancies. Do not choose a tolerance
from another paper's reported agreement. Do not divide an instrument accuracy
by √3 without a justified rectangular-distribution assumption.

## Exterior pressure coefficients

| Source and access | Reliability and transfer limit |
|---|---|
| Kwon et al. (2016), [Evaluation of wind pressure coefficients of single-span greenhouses built on reclaimed coastal land using a large-sized wind tunnel](https://doi.org/10.1016/j.biosystemseng.2015.11.007); [author institution](https://calslab.snu.ac.kr/a3el/board.read?id=148&mcode=1210), indexed AGRIS/publisher records | Measured coefficients for four greenhouse types with terrain-dependent inflow, varying roof geometry and direction. A credible source to obtain original pressure-tap data and uncertainty. It concerns structural/cladding loads; an open-vent effective reservoir map for our roof and apertures has not been established. |
| Kim, Lee, Yeo & Lee (2019), [Estimating the wind pressure coefficient for single-span greenhouses using an large eddy simulation turbulence model](https://doi.org/10.1016/j.biosystemseng.2019.10.009); [author abstract](https://calslab.snu.ac.kr/a3ele/board.read?id=159&mcode=1210) | Distinguishes measured mean and peak coefficients and evaluates LES against wind-tunnel data. Useful evidence that pressure statistic and turbulence treatment matter. Its CFD outputs are not new independent measurements for our case. No coefficient values imported. |
| Kuroyanagi (2017), [Investigating air leakage and wind pressure coefficients of single-span plastic greenhouses using CFD](https://doi.org/10.1016/j.biosystemseng.2017.08.004); indexed publisher abstract | Leakage/orientation validation informs exterior/interior pressure coupling. This is not simply a pressure-measurement table, as the older assumption link label implied. Closed/leaky enclosure coefficients cannot be transferred to the present open-vent case without assessment. |

Use `Cp = (p_static − p_ref)/(0.5 rho U_ref²)` with the source's reference
height, terrain and wind convention. The current adapter instead consumes
**effective reservoir coefficients**: it prescribes total pressure on inflow
and static pressure on outflow. A surface static-pressure coefficient, a peak
structural-load coefficient and an effective reservoir coefficient are distinct.
Converting static to total pressure requires compatible local velocity and
loss information; do not silently add a universal coefficient or apply a
closed-wall table at an opening. Geometry/angle/hash checks verify input
identity, not physical applicability.

An acceptable future map must identify roof pitch (here `atan(2/3)`), aspect
ratios, vent positions and opening state, terrain/nearby obstructions, reference
speed/height, mean versus peak statistic, spatial averaging and uncertainty.
The meteorological FROM angle is clockwise from north; local incidence is wind
direction minus house azimuth modulo 2π. Rotating an interior with unchanged
prescribed vent pressures does not model a changed exterior wind load.

For arbitrary orientation, absent such a verified map, an exterior atmospheric
domain is required: compatible velocity/turbulence/roughness profiles, empty-domain
ABL preservation, blockage/domain-size and mesh studies, opening coupling and
independent pressure/flow validation. Unsteady forcing may matter when mean
pressure differences vanish. None is needed to reproduce controlled V0.2 tests;
none is implemented or declared validated by this closure.

## Search record

Executed 2026-12-16. Main query strings:

```text
greenhouse natural ventilation experimental validation single span roof side vents Boulard Wang 2002 measurements uncertainty
greenhouse ventilation CFD benchmark experimental data single span gable tracer gas wind tunnel
single span greenhouse wind pressure coefficients 2017 1537511017300314
greenhouse ventilation measurements discharge coefficient uncertainty Boulard Baille 1995 roof openings
```

Identifier/title and methods follow-ups:

```text
"S1537511017300314"
"S1537511019308529"
"S0168169901001879"
single span greenhouse wind pressure coefficients wind tunnel 2017 Chu
"Air exchange and ventilation efficiencies" "Bartzanas" "2014"
"Effect of Vent Arrangement" "2004" Kittas
"S0168169901001879" Boulard
"Wind induced air exchange rates" "tunnel" greenhouse Boulard 2002
"Investigating air leakage and wind pressure coefficients" 2017 author doi
site.openfoam.com wall functions y+ 30 300 nutkWallFunction
NASA grid convergence index three grids asymptotic range non monotonic convergence
site.doc.openfoam.com "nutkWallFunction" "y"
```

The Teitel/Wenger and Kittas metadata were corrected from the search results;
query hypotheses are not bibliographic claims. Ranked result totals were not
used as study counts. The previous tunnel link `S0168169901001879` could not be
verified by direct retrieval and is replaced in the assumptions by the sources
above. OpenCFD's indexed wall-function guidance and the accessible
[NASA grid-convergence tutorial](https://www.grc.nasa.gov/WWW/wind/valid/tutorial/spatconv.html)
inform the numerical review; several direct OpenCFD documentation requests
failed, so indexed guidance is not represented as a successful full-text fetch.
