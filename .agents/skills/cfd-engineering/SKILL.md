---
name: cfd-engineering
description: Review or develop solver-agnostic incompressible airflow and CFD workflows, including discretization, turbulence closures, boundary conditions, solver adapters, and conservation diagnostics.
---

# CFD Engineering

## Activation

Use for airflow/CFD physics, numerical method, solver adapter, turbulence, ventilation, or flow-boundary-condition work. Do not use for geometry-only changes, multiphysics coupling alone, or postprocessing-only requests.

## Phase gate and architecture

Read `ROADMAP.md`, `docs/phases/phase_00_research.md`, and the relevant phase specification before proposing implementation. Check the current Phase 00 acceptance evidence and solver decision record. Do not install, configure, or make the engine depend on OpenFOAM or another external CFD solver until the solver evaluation and ADR are complete. Keep mathematical formulations and coupling independent of solver implementations; wrap any approved external solver behind `polyhouse/solvers/adapters/` and the public base contract.

## Operating instructions

1. Identify whether the request concerns physical equations/closures, discretization, solver integration, or diagnostics. Keep those responsibilities in their documented layers.
2. Read the governing-equation and assumption documents and the selected solver ADR. These are currently scaffolds; where they are missing, mark the decision or implementation as blocked and do not silently choose a model.
3. Use SI units and the project coordinate convention. Make inlet, outlet, wall, vent, ground, and canopy boundary conditions explicit, including their physical basis and source.
4. Treat turbulence closure, pressure-velocity coupling, transient/steady choice, and numerical tolerances as documented decisions/configuration. Never hide relaxation values or plausible residuals in code.
5. Keep solver-specific calls inside adapters. Stubs must raise `NotImplementedError` or the project's dedicated exception; they must not return plausible velocity or pressure fields.
6. Track numerical residuals and mass conservation for flow runs. Preserve run isolation and input snapshots under the documented run layout.

## Verification

- Verify adapter contract compliance and exact solver/version provenance when a solver is approved.
- Use actual residual and mass-balance logs; do not infer convergence from a successful process exit.
- Compare against an applicable analytical or benchmark case only when its equations, inputs, and acceptance tolerance are documented.
- Report missing ADRs, boundary data, mesh quality evidence, or numerical diagnostics as blockers.
