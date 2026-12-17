"""Headless PyVista slicing and Matplotlib figures for verified airflow archives."""

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np
import pyvista as pv
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

from polyhouse.simulation.runner.airflow import validate_airflow


def _save(fig: Figure, path: Path) -> None:
    FigureCanvasAgg(fig)
    fig.savefig(path, dpi=150)
    fig.clear()


def render(runs: list[Path]) -> None:
    """Render SI sections, vectors, streamlines and residuals with common field scales.

    Raise on missing or changed inputs. Nonconverged results carry a visible label.
    Streamlines use interpolated cell velocities solely for display.
    """
    cases = []
    for run in runs:
        report = validate_airflow(run)
        settings = json.loads((run / "inputs/solver_config.json").read_text())
        state = "converged" if report["converged"] else "NOT CONVERGED"
        if json.loads((run / "manifest.json").read_text())["profile"] == "channel":
            _channel(run, state)
            _residuals(run, settings, f"{run.name} · plane channel · {state}")
            continue
        grid = pv.read(run / "fields/airflow.vtu")
        forcing = (
            "supplied coefficients"
            if settings["purpose"] == "supplied_pressure_coefficients"
            else "prescribed pressure"
        )
        cases.append(
            (
                run,
                grid,
                settings,
                f"{run.name} · {settings['model']} · {forcing} · {state}",
            )
        )
    if not cases:
        return
    vmax = max(float(np.max(g.cell_data["speed_m_s"])) for _, g, _, _ in cases)
    pmax = max(float(np.max(np.abs(g.cell_data["pressure_gauge_pa"]))) for _, g, _, _ in cases)
    for run, g, cfg, title in cases:
        out = run / "visualizations"
        z = cfg["crop_height_m"]
        threshold = cfg["stagnant_threshold_m_s"]
        fig = Figure(figsize=(12, 8), layout="constrained")
        fig.suptitle(title)
        horizontal = g.slice(normal="z", origin=(0, 0, z), generate_triangles=True)
        vertical = g.slice(normal="y", origin=g.center, generate_triangles=True)
        for i, (section, axes, array, label, limits, cmap) in enumerate(
            [
                (
                    horizontal,
                    [0, 1],
                    "speed_m_s",
                    f"Crop height z = {z:g} m · speed (m/s)",
                    (0, vmax),
                    "viridis",
                ),
                (
                    vertical,
                    [0, 2],
                    "speed_m_s",
                    f"Section y = {g.center[1]:.3g} m · speed (m/s)",
                    (0, vmax),
                    "viridis",
                ),
                (
                    horizontal,
                    [0, 1],
                    "pressure_gauge_pa",
                    "Gauge pressure (Pa)",
                    (-pmax, pmax),
                    "RdBu_r",
                ),
                (
                    horizontal,
                    [0, 1],
                    "slow",
                    f"Speed below {threshold:g} m/s · 1 = yes",
                    (0, 1),
                    "cividis",
                ),
            ]
        ):
            ax = fig.add_subplot(2, 2, i + 1)
            tri = np.asarray(section.faces).reshape(-1, 4)[:, 1:]
            xy = np.asarray(section.points)[:, axes][tri]
            values = np.asarray(
                section.cell_data[array]
                if array != "slow"
                else section.cell_data["speed_m_s"] < threshold,
                dtype=float,
            )
            art = PolyCollection(
                list(xy), array=values, cmap=cmap, edgecolors="none", antialiased=False
            )
            ax.add_collection(art)
            ax.autoscale_view()
            ax.set(
                aspect="equal",
                xlabel="East x (m)",
                ylabel="North y (m)" if axes[1] == 1 else "Height z (m)",
                title=label,
            )
            if limits[0] != limits[1]:
                art.set_clim(*limits)
                fig.colorbar(art, ax=ax, shrink=0.78)
            else:
                ax.text(
                    0.5, 0.5, "Uniform zero", transform=ax.transAxes, ha="center", color="white"
                )
            if i < 2 and vmax:
                center = xy.mean(axis=1)
                vel = np.asarray(section.cell_data["velocity_m_s"])[:, axes]
                step = max(1, len(center) // 180)
                ax.quiver(
                    *center[::step].T,
                    *vel[::step].T,
                    color="white",
                    angles="xy",
                    scale_units="xy",
                    scale=vmax,
                    width=0.004,
                )
        _save(fig, out / "sections.png")
        _residuals(run, cfg, title)
        _streamlines(g, title, out, vmax)


def _streamlines(grid: Any, title: str, out: Path, vmax: float) -> None:
    field = grid.cell_data_to_point_data()
    speed = np.asarray(grid.cell_data["speed_m_s"])
    fig = Figure(figsize=(10, 7), layout="constrained")
    ax = fig.add_subplot(projection="3d")
    ax.set(
        title=title + "\nStreamlines · interpolated velocity",
        xlabel="East x (m)",
        ylabel="North y (m)",
        zlabel="Height z (m)",
    )
    limits = np.asarray(grid.bounds).reshape(3, 2)
    ax.set(xlim=limits[0], ylim=limits[1], zlim=limits[2])
    ax.set_box_aspect(np.ptp(limits, axis=1))
    if np.max(speed) > 0:
        centers = np.asarray(grid.cell_centers().points)
        order = np.argsort(speed)
        seeds = pv.PolyData(centers[order[np.linspace(0, len(order) - 1, 80, dtype=int)]])
        lines = field.streamlines_from_source(
            seeds,
            vectors="velocity_m_s",
            max_length=2 * grid.length,
            max_steps=450,
            terminal_speed=float(np.max(speed)) * 1e-6,
        )
        if lines.n_lines:
            from mpl_toolkits.mplot3d.art3d import Line3DCollection

            segments: list[Any] = []
            colors = []
            values = np.linalg.norm(lines.point_data["velocity_m_s"], axis=1)
            ids = np.asarray(lines.lines)
            start = 0
            while start < len(ids):
                end = start + 1 + int(ids[start])
                path = ids[start + 1 : end]
                segments.extend(np.stack([lines.points[path[:-1]], lines.points[path[1:]]], axis=1))
                colors.extend(values[path[:-1]])
                start = end
            artist = Line3DCollection(segments, cmap="viridis", linewidths=1.1)
            artist.set_array(np.asarray(colors))
            artist.set_clim(0, vmax)
            ax.add_collection3d(artist)
            fig.colorbar(artist, ax=ax, label="Speed (m/s)", shrink=0.65)
        else:
            ax.text2D(0.1, 0.9, "No resolved streamlines", transform=ax.transAxes)
    else:
        ax.text2D(0.1, 0.9, "Zero velocity · no streamlines", transform=ax.transAxes)
    _save(fig, out / "streamlines.png")


def _channel(run: Path, state: str) -> None:
    case = json.loads((run / "inputs/case.json").read_text())
    axes = np.asarray(case["basis"])
    with np.load(run / "fields/airflow.npz") as data:
        xyz = data["centers_m"] @ axes.T
        u = data["velocity_m_s"] @ axes[0]
        fig = Figure(figsize=(10, 4), layout="constrained")
        fig.suptitle(f"{run.name} · plane Poiseuille benchmark · {state}")
        profile, pressure = fig.subplots(1, 2)
        profile.scatter(
            xyz[:, 2],
            data["reference_m_s"],
            s=25,
            label="Analytical",
            facecolors="none",
            edgecolors="black",
        )
        profile.scatter(xyz[:, 2], u, s=7, label="OpenFOAM")
        profile.set(xlabel="Wall-normal distance (m)", ylabel="Axial speed (m/s)")
        profile.legend()
        pressure.scatter(xyz[:, 0], data["pressure_gauge_pa"], s=6)
        pressure.set(xlabel="Axial distance (m)", ylabel="Gauge pressure (Pa)")
        _save(fig, run / "visualizations/channel.png")


def _residuals(run: Path, cfg: dict[str, Any], title: str) -> None:
    out = run / "visualizations"
    fig = Figure(figsize=(9, 5), layout="constrained")
    ax = fig.add_subplot()
    with (run / "diagnostics/residuals.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for key in ("p", "Ux", "Uy", "Uz", "k", "epsilon"):
        if key in rows[0]:
            ax.plot([float(r["iteration"]) for r in rows], [float(r[key]) for r in rows], label=key)
    ax.set_yscale("symlog", linthresh=cfg["linear_tolerance"])
    ax.axhline(cfg["residual_tolerance"], color="black", ls="--", label="acceptance limit")
    ax.set(
        xlabel="SIMPLE iteration",
        ylabel="Initial residual (dimensionless, symlog)",
        title=title,
    )
    ax.legend()
    _save(fig, out / "residuals.png")
