"""Audit existing thermal runs without solving. Print JSON and plot the medium case."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np
import pyvista as pv
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from polyhouse.simulation.runner.thermal import validate_thermal


def plot(run: Path, summary: dict[str, Any]) -> None:
    """Save sections from archived temperatures in K and boundary losses in kW."""
    mesh = pv.read(run / "fields/temperature.vtu")
    hot = summary["hotspot"]
    balance = summary["balance"]
    fig = Figure(figsize=(11, 6), layout="constrained", facecolor="#fbfcfd")
    FigureCanvasAgg(fig)
    fig.suptitle(
        f"Steady dry air    /    {run.name}    /    {summary['timestamp']}    /    controlled inputs",
        weight="bold",
        color="#123954",
    )
    grid = fig.add_gridspec(2, 2, width_ratios=[1, 1.8])
    plane = fig.add_subplot(grid[:, 0])
    side = fig.add_subplot(grid[0, 1])
    losses = fig.add_subplot(grid[1, 1])
    levels = np.asarray(mesh.point_data["air_node_k"]) - 273.15
    crop = json.loads((run / "inputs/solver_config.json").read_text())["crop_plane_m"]
    for ax, height, second, title in (
        (plane, crop, 1, f"Crop plane    z = {crop:g} m"),
        (side, hot["y_m"], 2, f"Section through hottest cell    y = {hot['y_m']:.2f} m"),
    ):
        origin = (0.0, 0.0, height) if second == 1 else (0.0, height, 0.0)
        part = mesh.slice(
            normal="z" if second == 1 else "y", origin=origin, generate_triangles=True
        )
        colors = ax.tripcolor(
            part.points[:, 0],
            part.points[:, second],
            np.asarray(part.point_data["air_node_k"]) - 273.15,
            triangles=part.regular_faces,
            shading="gouraud",
            cmap="inferno",
            vmin=float(np.min(levels)),
            vmax=float(np.max(levels)),
        )
        ax.set(
            xlabel="East (m)",
            ylabel="North (m)" if second == 1 else "Height (m)",
            title=title,
            aspect="equal",
        )
    side.scatter(
        hot["x_m"], hot["z_m"], s=75, marker="x", color="cyan", linewidths=2, clip_on=False
    )
    fig.colorbar(colors, ax=plane, shrink=0.75, label="Air temperature (°C)")
    keys = ["sky_w", "outside_convection_w", "soil_w", "ventilation_w", "surroundings_w"]
    bars = losses.barh(
        ["Sky", "Outside film", "Soil", "Ventilation", "Surroundings"],
        [balance[k] / 1000 for k in keys],
        color="#136b7c",
    )
    losses.bar_label(bars, fmt="%.2f", padding=4)
    losses.margins(x=0.16)
    losses.invert_yaxis()
    losses.set(
        title=f"Heat leaving the enclosure    /    {balance['solar_w'] / 1000:.2f} kW solar input",
        xlabel="Power (kW)",
    )
    fig.savefig(run / "visualizations/thermal.png", dpi=155)


def audit(paths: list[Path]) -> dict[str, Any]:
    """Validate matching coarse, medium and fine archives. Reject mixed inputs."""
    results: dict[str, Any] = {}
    control = None
    for path in paths:
        summary = validate_thermal(path)
        manifest = (path / "manifest.json").read_bytes()
        profile = json.loads(manifest)["profile"]
        inputs = [
            (path / "inputs" / name).read_bytes()
            for name in ("thermal.json", "case.json", "solver_config.json")
        ]
        current = (inputs[:2], json.loads(inputs[2]))
        if profile in results or (control is not None and current != control):
            raise ValueError("expected distinct profiles with the same inputs")
        control = current
        results[profile] = {"manifest_sha256": sha256(manifest).hexdigest(), **summary}
    if set(results) != {"coarse", "medium", "fine"}:
        raise ValueError("supply three thermal runs")
    medium = next(p for p in paths if p.name == results["medium"]["run_id"])
    plot(medium, results["medium"])
    return results


if __name__ == "__main__":
    print(json.dumps(audit([Path(p) for p in sys.argv[1:]]), indent=2, allow_nan=False))
