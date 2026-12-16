# Simulation Artifacts (`artifacts/`)

Runtime output directory for isolated simulation executions.

## Run Isolation Standard

Every simulation run MUST write into its own isolated directory under `artifacts/runs/` using sequential or unique run identifiers:

```text
artifacts/runs/
└── run_000001/
    ├── manifest.json             # Conforms to contracts/run_manifest.schema.json
    ├── inputs/
    │   ├── case.json             # Exact snapshot conforming to contracts/case.schema.json
    │   └── solver_config.json    # Exact solver & numerical parameters used
    ├── mesh/                     # Generated mesh files and mesh metadata
    ├── solver_workspace/         # Solver-specific temporary/native workspace files
    ├── fields/
    │   ├── velocity/
    │   ├── pressure/
    │   ├── temperature/
    │   ├── humidity/
    │   └── radiation/
    ├── diagnostics/
    │   ├── residuals.csv
    │   ├── mass_balance.csv
    │   ├── energy_balance.csv
    │   └── moisture_balance.csv
    ├── visualizations/           # Exported slices, plots, or VTK/glTF previews
    ├── logs/                     # Solver stdout/stderr and engine structured logs
    └── summary.json              # Conforms to contracts/results.schema.json
```

> **Git Policy:** Contents of `artifacts/runs/*` (other than `.gitkeep`) are excluded from version control via `.gitignore`.
