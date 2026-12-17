"""Standalone geometry, mesh and airflow CLI; run python -m polyhouse.cli --help."""

import argparse
import json
import os
import sys
from pathlib import Path

from jsonschema import ValidationError

from polyhouse.meshing.exporters.files import export_mesh
from polyhouse.storage.runs import load_case, run_case, validate_run


def main() -> int:
    """Execute command; return 0 on success, 1 for explicit input/runtime errors."""
    parser = argparse.ArgumentParser(
        description="Polyhouse geometry, mesh, airflow, light, thermal and humidity engine (SI)"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    humid = commands.add_parser("simulate-humidity", help="One-way ventilated vapor transport")
    humid.add_argument("--thermal-run", type=Path, required=True)
    humid.add_argument("--airflow-run", type=Path, required=True)
    humid.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    humid.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "resources/humidity.json",
    )
    commands.add_parser("validate-humidity").add_argument("--run", type=Path, required=True)
    thermal = commands.add_parser("simulate-thermal", help="Steady dry heat from a light archive")
    thermal.add_argument("--light-run", type=Path, required=True)
    thermal.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    thermal.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "resources/thermal.json",
    )
    commands.add_parser("validate-thermal").add_argument("--run", type=Path, required=True)
    light = commands.add_parser(
        "simulate-light",
        description="Instantaneous shortwave. Default inputs are theoretical clear sky.",
    )
    light.add_argument("--case", type=Path, required=True)
    light.add_argument("--profile", choices=("coarse", "medium", "fine"), default="medium")
    light.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    light.add_argument("--mesh-run", type=Path)
    light.add_argument(
        "--light-config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "resources/light.json",
    )
    light.add_argument("--previews", action=argparse.BooleanOptionalAction, default=True)
    light.add_argument(
        "--hourly",
        action="store_true",
        help="Additional clear-sky crop profile at fixed local hours",
    )
    commands.add_parser("validate-light").add_argument("--run", type=Path, required=True)
    flow = commands.add_parser(
        "simulate-airflow",
        description="Steady interior flow. Default forcing is a controlled 1 Pa reservoir difference.",
    )
    flow.add_argument("--previews", action=argparse.BooleanOptionalAction, default=True)
    flow.add_argument("--case", type=Path, required=True)
    flow.add_argument("--profile", choices=["coarse", "medium", "fine", "custom"], default="medium")
    flow.add_argument("--mesh-config", type=Path, help="Path to the Phase 01 meshing profiles JSON")
    flow.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    flow.add_argument(
        "--solver-config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "resources/airflow_rans.json",
    )
    flow.add_argument("--openfoam", type=Path, default=os.environ.get("POLYHOUSE_OPENFOAM"))
    for command in ("validate-airflow", "inspect-run"):
        commands.add_parser(command).add_argument("--run", type=Path, required=True)
    native = commands.add_parser("check-airflow-mesh")
    native.add_argument("--run", required=True, type=Path)
    native.add_argument("--openfoam", type=Path, default=os.environ.get("POLYHOUSE_OPENFOAM"))
    native.add_argument(
        "--solver-config",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "resources/openfoam.json",
    )
    native.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
    for name in ["validate-case", "generate-geometry", "generate-mesh"]:
        p = commands.add_parser(name)
        p.add_argument("--case", required=True, type=Path)
        if name != "validate-case":
            p.add_argument(
                "--profile", default="medium", choices=["coarse", "medium", "fine", "custom"]
            )
            p.add_argument(
                "--mesh-config",
                type=Path,
                default=Path(__file__).resolve().parents[1] / "resources/profiles.json",
            )
            p.add_argument("--artifacts", type=Path, default=Path("artifacts/runs"))
            p.add_argument("--previews", action=argparse.BooleanOptionalAction, default=True)
    for name in ["inspect", "validate-mesh", "visualize", "export"]:
        p = commands.add_parser(name)
        p.add_argument("--run", required=True, type=Path)
        if name == "visualize":
            p.add_argument("--field", choices=["velocity", "pressure", "irradiance"])
            p.add_argument("--compare", type=Path, nargs="+", default=[])
            p.add_argument("--mode", choices=["geometry", "mesh"], default="mesh")
            p.add_argument("--interactive", action="store_true")
        if name == "export":
            p.add_argument("--output", required=True, type=Path)
    compare = commands.add_parser("compare-profiles")
    compare.add_argument("runs", type=Path, nargs=3)
    args = parser.parse_args()
    try:
        if args.command == "simulate-humidity":
            from polyhouse.simulation.runner.humidity import simulate as simulate_humidity
            from polyhouse.solvers.native.humidity import solve as solve_humidity

            thermal_run = (
                args.thermal_run if args.thermal_run.exists() else args.artifacts / args.thermal_run
            )
            airflow_run = (
                args.airflow_run if args.airflow_run.exists() else args.artifacts / args.airflow_run
            )
            print(
                simulate_humidity(
                    thermal_run, airflow_run, args.config, args.artifacts, solve_humidity
                )
            )
            return 0
        if args.command == "validate-humidity":
            from polyhouse.simulation.runner.humidity import validate_humidity

            target = args.run if args.run.exists() else Path("artifacts/runs") / args.run
            print(json.dumps(validate_humidity(target), indent=2))
            return 0
        if args.command == "simulate-thermal":
            from polyhouse.simulation.runner.thermal import simulate as simulate_thermal
            from polyhouse.solvers.native.thermal import solve as solve_thermal

            source = args.light_run if args.light_run.exists() else args.artifacts / args.light_run
            print(simulate_thermal(source, args.config, args.artifacts, solve_thermal))
            return 0
        elif args.command == "validate-thermal":
            from polyhouse.simulation.runner.thermal import validate_thermal

            target = args.run if args.run.exists() else Path("artifacts/runs") / args.run
            print(json.dumps(validate_thermal(target), indent=2))
            return 0
        elif args.command == "simulate-light":
            from polyhouse.simulation.runner.light import simulate as simulate_light
            from polyhouse.solvers.native.shortwave import hourly, solve

            source_mesh = args.mesh_run
            if source_mesh and not source_mesh.exists():
                source_mesh = args.artifacts / source_mesh
            result_run = simulate_light(
                args.case,
                args.profile,
                args.light_config,
                args.artifacts,
                solve,
                mesh_run=source_mesh,
                hourly=hourly if args.hourly else None,
            )
            print(result_run)
            if args.previews:
                from polyhouse.postprocessing.light_views import render as render_light

                render_light(result_run)
            return 0
        if args.command == "simulate-airflow":
            from polyhouse.core.models.airflow import AirflowSettings
            from polyhouse.simulation.runner.airflow import simulate
            from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter

            cfg = AirflowSettings.model_validate_json(args.solver_config.read_bytes())
            run = simulate(
                args.case,
                args.profile,
                args.solver_config,
                args.artifacts,
                OpenFOAMAdapter(args.openfoam, cfg.timeout_s),
                mesh_config=args.mesh_config,
            )
            print(run)
            status = json.loads((run / "manifest.json").read_text())["status"]
            print(f"{status} · {cfg.model} · {cfg.purpose}", file=sys.stderr)
            if args.previews:
                from polyhouse.postprocessing.airflow_views import render

                render([run])
            return 0 if status == "converged" else 2
        if args.command == "check-airflow-mesh":
            from polyhouse.simulation.runner.mesh_import import check_solver_mesh
            from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter

            source = args.run
            if source.parent == Path(".") and not source.exists():
                source = Path("artifacts/runs") / source
            settings = json.loads(args.solver_config.read_text())
            if settings["adapter"] != "openfoam_v2606" or settings["timeout"]["units"] != "s":
                raise ValueError("expected openfoam_v2606 configuration with timeout in s")
            adapter = OpenFOAMAdapter(args.openfoam, float(settings["timeout"]["value"]))
            print(check_solver_mesh(source, adapter, args.solver_config, args.artifacts))
        elif args.command == "compare-profiles":
            from polyhouse.postprocessing.geometry_views import compare_profiles

            print(compare_profiles(args.runs))
        elif args.command == "validate-case":
            document = json.loads(args.case.read_bytes())
            if isinstance(document, dict) and document.get("schema_version") == "1.0.0-channel":
                from polyhouse.core.models.contracts import validate_document

                validate_document(document, "case")
                print(json.dumps(document, indent=2))
            else:
                print(load_case(args.case).model_dump_json(indent=2))
        elif args.command.startswith("generate-"):
            print(
                run_case(
                    args.case,
                    args.mesh_config,
                    args.profile,
                    args.artifacts,
                    geometry_only=args.command == "generate-geometry",
                    previews=args.previews,
                )
            )
        else:
            run = args.run
            if run.parent == Path(".") and not run.exists():
                run = Path("artifacts/runs") / run
            if args.command == "validate-light":
                from polyhouse.simulation.runner.light import validate_light

                print(json.dumps(validate_light(run), indent=2))
                return 0
            if args.command == "visualize" and args.field == "irradiance":
                from polyhouse.postprocessing.light_views import render as render_light

                render_light(
                    run, [p if p.exists() else Path("artifacts/runs") / p for p in args.compare]
                )
                print(run / "visualizations")
                return 0
            if args.command == "visualize" and args.field:
                from polyhouse.postprocessing.airflow_views import render

                render(
                    [run] + [p if p.exists() else Path("artifacts/runs") / p for p in args.compare]
                )
                print(run / "visualizations")
                return 0
            if args.command == "inspect-run":
                print((run / "manifest.json").read_text())
                return 0
            if args.command == "validate-airflow":
                from polyhouse.simulation.runner.airflow import validate_airflow

                report = validate_airflow(run)
                print(json.dumps(report, indent=2))
                return 0 if report["converged"] else 2
            groups = json.loads((run / "mesh/groups.json").read_text())
            if args.command == "inspect":
                print((run / "mesh/generation.json").read_text())
            elif args.command == "validate-mesh":
                result = validate_run(run)
                print(
                    json.dumps(
                        {k: v for k, v in result.items() if not k.endswith("_values")}, indent=2
                    )
                )
            elif args.command == "export":
                print(json.dumps(export_mesh(run / "mesh/mesh.msh", args.output, groups)))
            else:
                from polyhouse.postprocessing.geometry_views import visualize

                print(
                    json.dumps(
                        visualize(
                            run / "mesh/mesh.msh",
                            run / "visualizations",
                            groups,
                            args.interactive,
                            geometry_only=args.mode == "geometry",
                        )
                    )
                )
        return 0
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, ValidationError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
