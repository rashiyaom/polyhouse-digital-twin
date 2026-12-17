"""Headless views of archived V0.3 fields. No optical or thermal solve."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pyvista as pv
from matplotlib import colormaps
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from polyhouse.core.models.light import Light
from polyhouse.geometry.orientation.transform import to_local
from polyhouse.simulation.runner.light import validate_light
from polyhouse.storage.runs import load_case

_INK = "#15364B"
_BLUE = "#146A90"
_GOLD = "#D38516"


def _figure(title: str, size: tuple[float, float]) -> Figure:
    fig = Figure(figsize=size, layout="constrained", facecolor="#fafbf9")
    FigureCanvasAgg(fig)
    fig.suptitle(title, fontsize=15, color=_INK, fontweight="bold")
    return fig


def _read(run: Path) -> Light:
    return Light.model_validate_json((run / "inputs/solver_config.json").read_bytes())


def render(run: Path, compare: list[Path] | None = None) -> None:
    """Render verified W/m² and W data. Reject changed archives or unmatched shade cases."""
    info = validate_light(run)
    c = _read(run)
    g = load_case(run / "inputs/case.json")
    out = run / "visualizations"
    out.mkdir(exist_ok=True)
    label = (
        f"{c.weather.mode.replace('_', ' ')}  /  {c.timestamp}  /  {c.shade_percent}% nominal net"
    )
    with np.load(run / "fields/light.npz", allow_pickle=False) as f:
        keys = ["top_total_w_m2", "crop_total_w_m2", "ground_total_w_m2", "crop_shadow"]
        maximum = max(float(np.max(f[k])) for k in keys[:3] + ["total_w_m2"]) or 1.0
        fig = _figure(f"Horizontal shortwave   ·   {label}", (13, 7))
        axes = fig.subplots(1, 4, sharey=True)
        top = g.canopy.canopy_height_m if g.canopy else c.crop_plane_m
        names = [
            f"Top plane  /  {top:g} m",
            f"Crop plane  /  {c.crop_plane_m:g} m",
            "Ground  /  0 m",
            "Direct structural shadow",
        ]
        for j, ax in enumerate(axes):
            im = ax.imshow(
                f[keys[j]],
                origin="lower",
                interpolation="nearest",
                aspect="equal",
                extent=(0, g.structure.width_m, 0, g.structure.length_m),
                vmin=0,
                vmax=maximum if j < 3 else 1,
                cmap="inferno" if j < 3 else "Blues",
            )
            ax.set_title(names[j], fontsize=11, color=_INK)
            ax.set_xlabel("Local x  (m)")
            if g.canopy:
                for a, b, _, dx, dy, _ in g.canopy.boxes():
                    ax.add_patch(
                        Rectangle(
                            (a, b),
                            dx,
                            dy,
                            fill=False,
                            lw=0.9,
                            ls="--",
                            ec="white" if j < 3 else _INK,
                        )
                    )
            if j == 2:
                fig.colorbar(
                    im,
                    ax=axes[:3],
                    orientation="horizontal",
                    shrink=0.75,
                    label="Horizontal irradiance  (W/m²)     ·     dashed outlines show crop rows",
                )
            if j == 3:
                bar = fig.colorbar(im, ax=ax, orientation="horizontal", ticks=[0, 1], shrink=0.82)
                bar.set_ticklabels(["No shadow", "Shadow"])
        axes[0].set_ylabel("Local y  (m)")
        fig.savefig(out / "light.png", dpi=160)

    # PyVista preserves cell data in each 3-D section. Keep the triangular facets flat.
    mesh = pv.read(run / "fields/tetra.vtu")
    mesh.points = to_local(np.asarray(mesh.points), g.azimuth_rad)
    fig = _figure(f"Shortwave inside the gable   ·   {label}", (12, 7))
    fig.set_layout_engine("none")
    view: Any = fig.add_axes((0.03, 0.17, 0.42, 0.70), projection="3d")
    w, l, e, r = (
        g.structure.width_m,
        g.structure.length_m,
        g.structure.eave_height_m,
        g.structure.ridge_height_m,
    )
    scale = Normalize(0, maximum)
    for normal, origin in [
        ((0.0, 0.0, 1.0), (0.0, 0.0, c.crop_plane_m)),
        ((0.0, 1.0, 0.0), (0.0, l / 2, 0.0)),
    ]:
        part = mesh.slice(normal=normal, origin=origin, generate_triangles=True)
        faces = part.points[part.regular_faces]
        colors = colormaps["inferno"](scale(part.cell_data["total_w_m2"]))
        view.add_collection3d(Poly3DCollection(faces, facecolors=colors, edgecolors="none"))
    for wall in (0, l):
        view.plot([0, 0, w / 2, w, w], [wall] * 5, [0, e, r, e, 0], color=_INK, lw=1)
    for px, h in ((0, e), (w / 2, r), (w, e)):
        view.plot([px, px], [0, l], [h, h], color=_INK, lw=1)
    d = np.asarray(info["solar"]["local_vector"])
    view.quiver(w / 2, l / 2, r, *d, length=min(w, l) / 3, color=_GOLD, linewidth=2)
    view.set(
        xlim=(0, w),
        ylim=(0, l),
        zlim=(0, r + min(w, l) / 3),
        xlabel="x (m)",
        ylabel="y (m)",
        zlabel="z (m)",
    )
    view.set_box_aspect((w, l, r + min(w, l) / 3))
    view.view_init(elev=27, azim=-44)
    view.set_title("Cell sections   /   arrow points toward sun", fontsize=11, color=_INK)
    fig.colorbar(
        ScalarMappable(norm=scale, cmap="inferno"),
        cax=fig.add_axes((0.065, 0.105, 0.36, 0.026)),
        orientation="horizontal",
        shrink=0.8,
        label="Horizontal irradiance  (W/m²)",
    )
    ax = fig.add_axes((0.58, 0.57, 0.39, 0.30))
    power = info["power_w"]
    items = ["roof", "walls", "net", "structure", "ground", "canopy"]
    ax.bar(items, [power[k] / 1000 for k in items], color=_BLUE)
    ax.set(ylabel="Absorbed power (kW)", title="First-pass absorption")
    ax = fig.add_axes((0.58, 0.11, 0.39, 0.30))
    crop = info["crop"]
    if g.canopy:
        ax.bar(
            ["Row tops", "Crop plane", "Ground"],
            [crop[k + "_row_mean_w_m2"] for k in ("top", "crop", "ground")],
            color=_GOLD,
        )
        ax.set(title="Light over the row footprints", ylabel="Irradiance (W/m²)")
    else:
        ax.axis("off")
        ax.text(0.5, 0.5, "No canopy rows", ha="center")
    fig.savefig(out / "sections.png", dpi=160)

    fig = _figure(f"Absorbed solar sources   ·   {label}", (12, 7))
    face, cell = fig.subplots(1, 2)
    boundary = pv.read(run / "fields/triangle.vtu")
    xyz = to_local(np.asarray(boundary.points), g.azimuth_rad)
    faces = np.asarray(boundary.cells_dict[pv.CellType.TRIANGLE])
    groups = json.loads((run / "mesh/groups.json").read_text())
    floor = boundary.cell_data["face_region"] == groups["ground"]["physical_id"]
    cut = mesh.slice(normal="z", origin=(0.0, 0.0, c.crop_plane_m), generate_triangles=True)
    for axis, coords, triangles, values, title, units in [
        (
            face,
            xyz,
            faces[floor],
            boundary.cell_data["ground_flux_w_m2"][floor],
            "Ground surface",
            "W/m²",
        ),
        (
            cell,
            cut.points,
            cut.regular_faces,
            cut.cell_data["source_w_m3"],
            f"Canopy at z = {c.crop_plane_m:g} m",
            "W/m³",
        ),
    ]:
        art = axis.tripcolor(
            coords[:, 0],
            coords[:, 1],
            triangles,
            facecolors=values,
            cmap="magma",
            vmin=0,
            vmax=float(np.max(values)) or 1.0,
        )
        axis.set(title=title, aspect="equal", xlabel="Local x (m)", ylabel="Local y (m)")
        fig.colorbar(art, ax=axis, shrink=0.8, label=units)
    fig.savefig(out / "absorption.png", dpi=160)

    fig = _figure(f"Shortwave accounting   ·   {label}", (12, 5))
    left, right = fig.subplots(1, 2)
    terms = [
        "incident",
        "reflected",
        "ground",
        "canopy",
        "roof",
        "walls",
        "net",
        "structure",
        "escaped",
        "unresolved_reflection",
    ]
    left.barh(
        [k.replace("_", " ") for k in terms],
        [power[k] / 1000 for k in terms],
        color=[_GOLD] + [_BLUE] * 9,
    )
    left.invert_yaxis()
    left.set(xlabel="Power (kW)", title=f"Balance residual  {power['residual']:.2e} W")
    hourly = run / "diagnostics/hourly.json"
    if hourly.exists():
        records = json.loads(hourly.read_text())
        right.plot(
            range(24),
            [a["solar"]["ghi_w_m2"] for a in records],
            "o-",
            ms=3,
            color=_GOLD,
            label="Outside GHI",
        )
        right.plot(
            range(24),
            [a["mean_w_m2"] for a in records],
            "s-",
            ms=3,
            color=_BLUE,
            label="Crop plane",
        )
        right.set(
            title="Hourly clear sky",
            xlabel="Local hour (fixed UTC offset)",
            ylabel="Irradiance (W/m²)",
            xticks=range(0, 24, 3),
        )
        right.legend(frameon=False)
    else:
        right.bar(
            ["Minimum", "Mean", "Maximum"],
            [crop[k + "_w_m2"] for k in ("min", "mean", "max")],
            color=_BLUE,
        )
        right.set(title="Crop plane", ylabel="Irradiance (W/m²)")
    fig.savefig(out / "balance.png", dpi=160)
    if compare:
        values = {c.shade_percent: crop["mean_w_m2"]}
        for other in compare:
            row = validate_light(other)
            cfg = _read(other)
            if (
                cfg.model_dump(exclude={"shade_percent"}) != c.model_dump(exclude={"shade_percent"})
                or (other / "mesh/mesh.vtu").read_bytes() != (run / "mesh/mesh.vtu").read_bytes()
                or (other / "inputs/case.json").read_bytes()
                != (run / "inputs/case.json").read_bytes()
                or cfg.shade_percent in values
            ):
                raise ValueError(
                    "unique shade percentages with identical mesh and other settings required"
                )
            values[cfg.shade_percent] = row["crop"]["mean_w_m2"]
        fig = _figure(f"Net sensitivity   ·   {c.timestamp}   /   {c.shade_placement}", (8, 4))
        ax = fig.subplots()
        bars = ax.bar(
            [f"{k}%" for k in sorted(values)], [values[k] for k in sorted(values)], color=_BLUE
        )
        ax.bar_label(bars, fmt="%.1f", padding=3)
        ax.margins(y=0.15)
        ax.set(xlabel="Nominal shade rating", ylabel="Crop-plane mean (W/m²)")
        fig.savefig(out / "shade.png", dpi=160)
