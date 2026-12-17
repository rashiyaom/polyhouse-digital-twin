# Airflow solver evaluation and decision · 16 December 2026

Status: **airflow selection recorded for the user-authorized Phase 02 implementation**.
This closes the missing airflow solver choice, not the entire Phase 00 research,
radiation decision, or experimental validation programme. The supplied Phase 02
brief explicitly authorizes a focused comparison and decision when none exists.

| Candidate | Fit for this milestone | Decision |
| --- | --- | --- |
| OpenCFD OpenFOAM | Existing incompressible finite-volume solvers, RANS closures, Gmsh conversion, native mesh checks and field/flux output | Selected; avoid developing another CFD solver |
| FEniCSx | General finite-element PDE framework; would require project-specific flow discretization, stabilization and closure work | Defer; more implementation/verification work for this scope |
| FiPy | General Python finite-volume PDE framework; additional flow algorithm and boundary verification work | Defer for this airflow milestone |
| Custom solver | Full responsibility for pressure coupling, unstructured fluxes and turbulence verification | Rejected for this milestone |

Target distribution: **OpenCFD OpenFOAM v2606**. Verify the actual executable
banner before accepting any run. On this Apple Silicon host, evaluate the
community-maintained native OpenFOAM.app 2.3.0 package; it is a packaging port,
not an upstream OpenCFD macOS binary. Record executable and package provenance.
The adapter must fail explicitly if the supported executable is unavailable.
No solver becomes a mandatory Python dependency.

Sources consulted on 2026-12-16:

- [OpenFOAM documentation](https://doc.openfoam.com/2606/)
- [OpenCFD Gmsh converter source](https://api.openfoam.com/2512/gmshToFoam_8C_source.html)
- [Native package source and installation](https://github.com/gerlero/openfoam-app)
- [Pinned packaging release](https://github.com/gerlero/openfoam-app/releases/tag/v2.3.0)
- [FEniCS](https://fenicsproject.org/)
- [NIST FiPy](https://pages.nist.gov/fipy/en/stable/)

Context7 resolved OpenFOAM and returned Foundation v10 conversion documentation;
that documentation does not establish compatibility with OpenCFD v2606. Use
the installed distribution's help, source/tutorials and native mesh checks as
the implementation authority. Record any version-specific differences.

## Modelling boundary

Reuse the verified Phase 01 interior. Keep all canopy volumes fluid and canopy
interfaces internal; aerodynamic drag is deferred. Start with isothermal,
incompressible, steady flow. Use controlled prescribed pressure differences
for numerical verification. No reliable geometry-specific exterior pressure
coefficient dataset is present; therefore no weather-driven orientation
prediction is authorized by the available evidence. Geographic wind inputs
can be recorded and transformed, but must not silently become invented vent
pressures. An exterior domain or independently supported pressure data is
needed before making that prediction claim.

Laminar analytical benchmarks precede any turbulent ventilation study. Select
and document a RANS closure and its inlet/wall treatment before such runs;
mesh execution alone cannot validate that choice. Thermal buoyancy, humidity,
solar radiation, canopy drag and latent heat remain deferred.

## Acceptance

Require successful native import and mesh checking, exact external patch
coverage and fluid-zone preservation, actual field parsing, residual and
flux histories, mass conservation and integrated-flow stability. No phase
completion is inferred from this decision or from passing Python tests.
