"""Native steady laminar verification workflow; no exterior wind inference."""

import csv
import math
import re
from pathlib import Path
from typing import Any

import meshio
import numpy as np

from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.postprocessing.airflow import exchange_rates
from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter, foam_header, read_boundary
from polyhouse.solvers.adapters.openfoam_fields import (
    read_internal,
    read_patch_fluxes,
    read_residuals,
)
from polyhouse.solvers.adapters.openfoam_topology import _labels, _vectors
from polyhouse.storage.runs import write_json


def prepare_airflow(
    workspace: Path, settings: AirflowSettings, *, channel: bool = False
) -> list[str]:
    """Write explicit steady SIMPLE dictionaries and reversible reservoir vents.

    All physical/numerical values come from settings. Raises ValueError for vent
    mismatch. Wall patches are stationary; canopy interface patches have no faces.
    """
    boundary = read_boundary(workspace / "constant/polyMesh/boundary")
    vents = sorted(
        name
        for name, (_, count, _) in boundary.items()
        if count and name.startswith("vent_") and not name.endswith("_closed")
    )
    if set(vents) != set(settings.vent_pressures_pa):
        raise ValueError("prescribed pressures must exactly cover the open vent patches")
    (workspace / "0").mkdir()
    u, p = [], []
    for name in boundary:
        if name in vents:
            u.append(f"{name} {{ type pressureInletOutletVelocity; value uniform (0 0 0); }}")
            pressure = settings.vent_pressures_pa[name] / settings.density_kg_m3
            if channel:
                p.append(f"{name} {{ type fixedValue; value uniform {pressure:.17g}; }}")
                continue
            p.append(
                f"{name} {{ type totalPressure; rho none; p0 uniform {pressure:.17g}; value uniform {pressure:.17g}; }}"
            )
        elif channel and name == "span":
            u.append("span { type symmetry; }")
            p.append("span { type symmetry; }")
        else:
            u.append(f"{name} {{ type fixedValue; value uniform (0 0 0); }}")
            p.append(f"{name} {{ type zeroGradient; }}")
    (workspace / "0/U").write_text(
        foam_header("U", "volVectorField")
        + "dimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\nboundaryField {\n"
        + "\n".join(u)
        + "\n}\n"
    )
    (workspace / "0/p").write_text(
        foam_header("p", "volScalarField")
        + "dimensions [0 2 -2 0 0 0 0];\ninternalField uniform 0;\nboundaryField {\n"
        + "\n".join(p)
        + "\n}\n"
    )
    (workspace / "constant/transportProperties").write_text(
        foam_header("transportProperties")
        + f"transportModel Newtonian;\nnu [0 2 -1 0 0 0 0] {settings.kinematic_viscosity_m2_s:.17g};\n"
    )
    (workspace / "constant/turbulenceProperties").write_text(
        foam_header("turbulenceProperties") + "simulationType laminar;\n"
    )
    (workspace / "system/fvSchemes").write_text(
        foam_header("fvSchemes")
        + """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes { default none; div(phi,U) bounded Gauss upwind;
div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
"""
    )
    (workspace / "system/fvSolution").write_text(
        foam_header("fvSolution")
        + f"""
solvers
{{
p {{ solver GAMG; tolerance {settings.linear_tolerance}; relTol 0; smoother GaussSeidel; }}
U {{ solver smoothSolver; smoother symGaussSeidel; tolerance {settings.linear_tolerance}; relTol 0; }}
}}
SIMPLE {{ nNonOrthogonalCorrectors {settings.nonorthogonal_correctors}; }}
relaxationFactors {{ fields {{ p {settings.pressure_relaxation}; }} equations {{ U {settings.velocity_relaxation}; }} }}
"""
    )
    functions = []
    # Include every external patch, including walls, in the conservation record.
    monitored = sorted(name for name, (_, count, _) in boundary.items() if count)
    for name in monitored:
        for operation in ("sum", "sumMag"):
            functions.append(f"""{name}_{operation}
{{ type surfaceFieldValue; libs (fieldFunctionObjects); fields (phi);
operation {operation}; regionType patch; name {name};
writeFields false; surfaceFormat none; writePrecision 16;
log false; writeControl timeStep; writeInterval 1; }}""")
    (workspace / "system/controlDict").write_text(
        foam_header("controlDict")
        + f"""
application simpleFoam;
startFrom startTime; startTime 0; stopAt endTime; endTime {settings.max_iterations};
deltaT 1; writeControl timeStep; writeInterval {settings.max_iterations};
writeFormat ascii; writePrecision 16; runTimeModifiable false;
functions {{ {chr(10).join(functions)} }}
"""
    )
    if settings.model == "kEpsilon":
        _turbulence(workspace, settings, boundary, vents)
    if settings.nonorthogonal_limiter is not None:
        schemes = workspace / "system/fvSchemes"
        schemes.write_text(
            schemes.read_text().replace(
                "corrected;", f"limited corrected {settings.nonorthogonal_limiter};"
            )
        )
    return monitored


def _turbulence(
    w: Path, c: AirflowSettings, boundary: dict[str, tuple[str, int, int]], vents: list[str]
) -> None:
    assert c.turbulence_intensity and c.turbulence_length_m and c.turbulence_relaxation
    values = list(c.vent_pressures_pa.values())
    k = 3 * (max(values) - min(values)) / c.density_kg_m3 * c.turbulence_intensity**2
    # Standard model Cmu from the v2606 kEpsilon closure.
    epsilon = 0.09**0.75 * k**1.5 / c.turbulence_length_m
    path = w / "constant/polyMesh/boundary"
    text = path.read_text()
    walls = {name for name, (_, count, _) in boundary.items() if count and name not in vents}
    for name in walls:
        text, n = re.subn(rf"(\b{name}\s*\{{\s*type\s+)patch;", r"\g<1>wall;", text)
        if n != 1:
            raise ValueError(f"cannot classify wall {name}")
    path.write_text(text)
    for key, initial, unit, wall in [
        ("k", k, "0 2 -2", "kqRWallFunction"),
        ("epsilon", epsilon, "0 2 -3", "epsilonWallFunction"),
        ("nut", 0.0, "0 2 -1", "nutkWallFunction"),
    ]:
        lines = []
        for name in boundary:
            condition = wall if name in walls else "calculated"
            if key != "nut" and name not in walls:
                condition = f"inletOutlet; inletValue uniform {initial}"
            lines.append(f"{name} {{ type {condition}; value uniform {initial}; }}")
        (w / "0" / key).write_text(
            foam_header(key, "volScalarField")
            + f"dimensions [{unit} 0 0 0 0];\ninternalField uniform {initial};\nboundaryField {{\n"
            + "\n".join(lines)
            + "\n}\n"
        )
    (w / "constant/turbulenceProperties").write_text(
        foam_header("turbulenceProperties")
        + "simulationType RAS; RAS { RASModel kEpsilon; turbulence on; printCoeffs on; }\n"
    )
    path = w / "system/fvSolution"
    path.write_text(
        path.read_text()
        .replace("U { solver", '"(U|k|epsilon)" { solver')
        .replace("equations {", f'equations {{ "(k|epsilon)" {c.turbulence_relaxation};')
    )
    path = w / "system/fvSchemes"
    path.write_text(
        path.read_text().replace(
            "div(phi,U)",
            "div(phi,k) bounded Gauss upwind; div(phi,epsilon) bounded Gauss upwind; div(phi,U)",
        )
        + "wallDist { method meshWave; }\n"
    )


def _flux_history(
    workspace: Path, name: str, operation: str
) -> np.ndarray[Any, np.dtype[np.float64]]:
    files = list(
        (workspace / "postProcessing" / f"{name}_{operation}").glob("*/surfaceFieldValue.dat")
    )
    if len(files) != 1:
        raise ValueError(f"missing or ambiguous flux history: {name} {operation}")
    values = np.loadtxt(files[0], comments="#", ndmin=2)
    if values.shape[1] != 2 or not np.isfinite(values).all():
        raise ValueError("invalid native flux history")
    return np.asarray(values, dtype=np.float64)


def solve_airflow(
    adapter: OpenFOAMAdapter, source: Path, workspace: Path, run: Path, settings: AirflowSettings
) -> dict[str, Any]:
    """Execute native import and steady solve, export genuine SI fields/diagnostics.

    Returns convergence evidence; a completed process can still be nonconverged.
    Raise on mesh, execution, parsing or flow-regime failures. No thermal/moisture
    equation is solved; their conservation diagnostics are explicitly inapplicable.
    """
    mesh_report = adapter.import_mesh(source, workspace, run / "logs")
    write_json(run / "diagnostics/solver_mesh.json", mesh_report)
    native = workspace / "constant/polyMesh"
    points = np.asarray(_vectors(native / "points"), dtype=float)
    # The longest local plan dimension is invariant to the house azimuth.
    # Use the Phase 01 inputs when present instead of a rotated bounding box.
    length = float(np.max(np.ptp(points, axis=0)))
    if (run / "inputs/case.json").exists():
        from polyhouse.storage.runs import load_case

        structure = load_case(run / "inputs/case.json").structure
        length = max(structure.width_m, structure.length_m, structure.ridge_height_m)
    pressures = list(settings.vent_pressures_pa.values())
    scale = math.sqrt(2 * (max(pressures) - min(pressures)) / settings.density_kg_m3)
    reynolds = scale * length / settings.kinematic_viscosity_m2_s
    if settings.model == "laminar" and reynolds > settings.laminar_reynolds_limit:
        raise ValueError(
            f"verification pressure-scale Reynolds number {reynolds:g} exceeds configured laminar bound"
        )
    patches = prepare_airflow(workspace, settings)
    process = adapter.command("simpleFoam", [], workspace, run / "logs/simpleFoam.log")
    residuals = read_residuals(run / "logs/simpleFoam.log")
    count = mesh_report["cell_count"]
    final = workspace / str(int(residuals[-1]["iteration"]))
    velocity = read_internal(final / "U", count, 3, [0, 1, -1, 0, 0, 0, 0])
    pressure = settings.density_kg_m3 * read_internal(final / "p", count, 1, [0, 2, -2, 0, 0, 0, 0])
    faces = [[int(v) for v in row] for row in _vectors(native / "faces", faces=True)]
    cells: list[set[int]] = [set() for _ in range(count)]
    for index, cell in enumerate(_labels(native / "owner")):
        cells[cell].update(faces[index])
    for index, cell in enumerate(_labels(native / "neighbour")):
        cells[cell].update(faces[index])
    tetra = np.asarray([sorted(cell) for cell in cells], dtype=int)
    # Preserve positive orientation in the visualization mesh as well.
    flipped = np.linalg.det(points[tetra[:, 1:]] - points[tetra[:, :1]]) < 0
    tetra[flipped, :2] = tetra[flipped, :2][:, ::-1]
    vertices = points[tetra]
    volumes = np.abs(np.linalg.det(vertices[:, 1:] - vertices[:, :1])) / 6
    centers = vertices.mean(axis=1)
    volume = float(volumes.sum())
    speed = np.linalg.norm(velocity, axis=1)
    (run / "fields").mkdir(exist_ok=True)
    extra = {}
    required = ["p", "Ux", "Uy", "Uz"]
    if settings.model == "kEpsilon":
        required.extend(["k", "epsilon"])
        for key, unit, dim in [
            ("k", "k_m2_s2", -2),
            ("epsilon", "epsilon_m2_s3", -3),
            ("nut", "nut_m2_s", -1),
        ]:
            extra[unit] = read_internal(final / key, count, 1, [0, 2, dim, 0, 0, 0, 0])
            if np.any(extra[unit] < 0):
                raise ValueError(f"negative final turbulence field {key}")
    np.savez_compressed(
        run / "fields/airflow.npz",
        velocity_m_s=velocity,
        pressure_gauge_pa=pressure,
        centers_m=centers,
        volumes_m3=volumes,
        allow_pickle=False,
        **extra,
    )
    direction = np.divide(
        velocity, speed[:, None], out=np.zeros_like(velocity), where=speed[:, None] > 0
    )
    meshio.write(
        run / "fields/airflow.vtu",
        meshio.Mesh(
            points,
            [("tetra", tetra)],
            cell_data={
                **{name: [data] for name, data in extra.items()},
                "velocity_m_s": [velocity],
                "speed_m_s": [speed],
                "pressure_gauge_pa": [pressure],
                "direction": [direction],
                "direction_defined": [(speed > 0).astype(int)],
            },
        ),
    )
    extra_metrics = {
        "min_speed_m_s": float(np.min(speed)),
        "max_speed_m_s": float(np.max(speed)),
        "mean_speed_m_s": float(np.average(speed, weights=volumes)),
        "stagnant_volume_fraction": float(
            volumes[speed < settings.stagnant_threshold_m_s].sum() / volume
        ),
        "volume_m3": volume,
        "pressure_scale_reynolds": reynolds,
    }
    return flow_report(
        workspace,
        run,
        settings,
        patches,
        residuals,
        required,
        volume,
        process.runtime_s,
        extra_metrics,
    )


def flow_report(
    workspace: Path,
    run: Path,
    settings: AirflowSettings,
    patches: list[str],
    residuals: list[dict[str, float]],
    required: list[str],
    volume: float,
    runtime: float,
    extra_metrics: dict[str, float],
) -> dict[str, Any]:
    """Check native fluxes (m³/s), balances and residuals. Reject missing or invalid data."""
    histories = {
        name: (_flux_history(workspace, name, "sum"), _flux_history(workspace, name, "sumMag"))
        for name in patches
    }
    times = np.asarray([row["iteration"] for row in residuals])
    for net, magnitude in histories.values():
        if not np.array_equal(net[:, 0], times) or not np.array_equal(magnitude[:, 0], times):
            raise ValueError("flux and residual histories do not align")
        if np.any(magnitude[:, 1] + 1e-14 * np.abs(net[:, 1]) < np.abs(net[:, 1])):
            raise ValueError("sumMag flux smaller than absolute net flux")
    balances = []
    for i, iteration in enumerate(times):
        signed = []
        for net, magnitude in histories.values():
            signed.extend([(net[i, 1] - magnitude[i, 1]) / 2, (net[i, 1] + magnitude[i, 1]) / 2])
        balances.append(
            {
                "iteration": float(iteration),
                **exchange_rates(signed, volume, settings.density_kg_m3),
            }
        )
    for filename, rows in (("residuals.csv", residuals), ("mass_balance.csv", balances)):
        with (run / "diagnostics" / filename).open("w") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    metrics = balances[-1].copy()
    metrics.update(extra_metrics)
    checks = {
        "residuals": all(
            0 <= row[key] <= settings.residual_tolerance
            for row in residuals[-settings.stability_window :]
            for key in required
        ),
        "mass_absolute": metrics["mass_imbalance_kg_s"] <= settings.mass_absolute_tolerance_kg_s,
        "mass_relative": metrics["mass_imbalance_relative"] <= settings.mass_relative_tolerance,
        "flow_stability": len(times) >= settings.stability_window,
    }
    patch_rates = {}
    for name, (net, magnitude) in histories.items():
        for series in ((magnitude[:, 1] - net[:, 1]) / 2, (magnitude[:, 1] + net[:, 1]) / 2):
            tail = series[-settings.stability_window :]
            checks["flow_stability"] &= (
                float(np.ptp(tail))
                <= settings.stability_absolute_tolerance_m3_s
                + settings.stability_relative_tolerance * float(np.max(np.abs(tail)))
            )
        patch_rates[name] = {
            "inflow_m3_s": float((magnitude[-1, 1] - net[-1, 1]) / 2),
            "outflow_m3_s": float((magnitude[-1, 1] + net[-1, 1]) / 2),
        }
    fluxes = read_patch_fluxes(
        workspace / str(settings.max_iterations) / "phi",
        {
            name: n
            for name, (_, n, _) in read_boundary(workspace / "constant/polyMesh/boundary").items()
            if n
        },
    )
    for name, values in fluxes.items():
        native = exchange_rates(values, volume, settings.density_kg_m3)
        for key, value in patch_rates[name].items():
            if not math.isclose(
                native[key], value, rel_tol=0, abs_tol=settings.stability_absolute_tolerance_m3_s
            ):
                raise ValueError(f"native face flux disagrees with integrated history for {name}")
    report = {
        "converged": all(checks.values()),
        "checks": checks,
        "metrics": metrics,
        "patch_rates": patch_rates,
        "iterations": len(times),
        "runtime_s": runtime,
        "final_residuals": residuals[-1],
        "pressure_definition": "gauge Pa = rho * OpenFOAM kinematic pressure; reference pressure recorded in inputs",
        "energy_conservation": "not_applicable_isothermal_no_energy_equation",
        "moisture_conservation": "not_applicable_no_moisture_equation",
    }
    write_json(run / "diagnostics/airflow.json", report)
    return report
