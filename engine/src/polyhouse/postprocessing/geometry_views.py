"""Actual geometry/mesh figures, independent of future physics field visualization.

Static rendering uses Matplotlib Agg and PyVista's geometric slicing without an
OpenGL window. Interactive inspection uses PyVista and requires a working display.
"""

from __future__ import annotations

import hashlib
import json
from itertools import combinations
from pathlib import Path
from typing import Any

import meshio
import numpy as np
import pyvista as pv
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def _axes(fig: Figure, points: np.ndarray, title: str) -> Any:
    ax = fig.add_subplot(projection="3d")
    low, high = points.min(axis=0), points.max(axis=0)
    ax.set(
        xlim=(low[0], high[0]),
        ylim=(low[1], high[1]),
        zlim=(low[2], high[2]),
        xlabel="East / x (m)",
        ylabel="North / y (m)",
        zlabel="Up / z (m)",
        title=title,
    )
    ax.set_box_aspect(np.maximum(high - low, np.finfo(float).eps))
    ax.view_init(elev=24, azim=-55)
    return ax


def visualize(
    mesh_path: Path,
    output_dir: Path,
    groups: dict[str, dict[str, Any]],
    interactive: bool = False,
    *,
    geometry_only: bool = False,
) -> list[str]:
    """Export boundary, canopy, section and quality figures from an actual mesh.

    Coordinates must be meters. Figures and raw quality CSV retain every tetrahedron.
    Return PNG paths. Raise ValueError for absent tetrahedra, invalid cells or labels;
    filesystem and mesh-reader errors propagate. Interactive display is optional.
    """
    mesh_path, output_dir = Path(mesh_path), Path(output_dir)
    mesh = meshio.read(mesh_path)
    points = np.asarray(mesh.points, dtype=float)
    tets = mesh.get_cells_type("tetra")
    if not len(tets) and not geometry_only:
        raise ValueError("Visualization requires an actual tetrahedral volume mesh")
    triangles = mesh.get_cells_type("triangle")
    if not len(triangles):
        raise ValueError("Boundary triangle labels are required for geometry figures")
    tags = mesh.get_cell_data(
        "gmsh:physical" if "gmsh:physical" in mesh.cell_data else "physical_id", "triangle"
    )
    recognized = {v["physical_id"] for v in groups.values() if v["dimension"] == 2}
    if not set(tags).issubset(recognized):
        raise ValueError("Unknown boundary physical ID")
    output_dir.mkdir(parents=True, exist_ok=True)
    output: list[str] = []
    palette = [
        "#007B68",
        "#80AB36",
        "#8297BD",
        "#A59479",
        "#60BADA",
        "#8378AE",
        "#BC4125",
        "#EB861A",
        "#662151",
        "#1C5674",
    ]
    ordered = [(n, g) for n, g in sorted(groups.items()) if g["dimension"] == 2]

    for filename, title, include_canopy in [
        ("geometry.png", "Generated boundary geometry (m)", True),
        ("boundaries.png", "Named surface groups — actual mesh edges", True),
        ("canopy_vents.png", "Canopy interfaces and ventilation patches", False),
    ]:
        fig = Figure(figsize=(10, 7), layout="constrained")
        FigureCanvasAgg(fig)
        ax = _axes(fig, points, title)
        legend = []
        for i, (name, group) in enumerate(ordered):
            selected = triangles[tags == group["physical_id"]]
            if not len(selected):
                continue
            feature = name.startswith(("vent_", "canopy_"))
            color = palette[i % len(palette)] if include_canopy or feature else "#aaaaaa"
            alpha = 0.85 if feature else (0.25 if include_canopy else 0.08)
            ax.add_collection3d(
                Poly3DCollection(
                    points[selected],
                    facecolors=color,
                    alpha=alpha,
                    edgecolors="#333333" if filename == "boundaries.png" else "none",
                    linewidths=0.15,
                )
            )
            if include_canopy or feature:
                label = f"{i + 1}   {name}" if filename == "canopy_vents.png" else name
                legend.append(Patch(color=color, label=label))
            if feature and filename == "canopy_vents.png":
                center = points[selected].mean(axis=(0, 1))
                ax.text(
                    *center,
                    str(i + 1),
                    fontsize=8,
                    zorder=50,
                    ha="center",
                    bbox={"facecolor": "white", "edgecolor": color, "boxstyle": "circle"},
                )
        if legend:
            ax.legend(handles=legend, loc="upper left", fontsize=9, frameon=False)
        path = output_dir / filename
        fig.savefig(path, dpi=150)
        fig.clear()
        output.append(str(path))

    if geometry_only:
        (output_dir / "geometry_provenance.json").write_text(
            json.dumps(
                {
                    "source_sha256": hashlib.sha256(mesh_path.read_bytes()).hexdigest(),
                    "surface_triangles": len(triangles),
                    "coordinate_units": "m",
                },
                indent=2,
            )
        )
        if interactive:
            _show(points, triangles, tags, ordered, palette)
        return output

    vertices = points[tets]
    volumes = np.linalg.det(vertices[:, 1:] - vertices[:, :1]) / 6
    edges = np.stack(
        [
            np.linalg.norm(vertices[:, i] - vertices[:, j], axis=1)
            for i, j in combinations(range(4), 2)
        ],
        axis=1,
    )
    if not np.isfinite(volumes).all() or np.any(volumes <= 0) or np.any(edges <= 0):
        raise ValueError("Cannot visualize invalid or inverted tetrahedra as valid output")
    ratios = edges.max(axis=1) / edges.min(axis=1)
    connectivity = np.column_stack([np.full(len(tets), 4), tets]).ravel()
    grid = pv.UnstructuredGrid(connectivity, np.full(len(tets), pv.CellType.TETRA), points)
    section = grid.slice(normal="y", origin=grid.center).triangulate()
    fig = Figure(figsize=(10, 7), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot()
    if section.n_cells:
        faces = section.faces.reshape(-1, 4)[:, 1:]
        ax.triplot(
            section.points[:, 0], section.points[:, 2], faces, color="#0072B2", linewidth=0.35
        )
    ax.set(
        xlabel="East / x (m)",
        ylabel="Up / z (m)",
        title=f"Volume mesh section at global y = {grid.center[1]:.6g} m",
    )
    ax.set_aspect("equal")
    path = output_dir / "mesh_section.png"
    fig.savefig(path, dpi=150)
    fig.clear()
    output.append(str(path))

    fig = Figure(figsize=(10, 5), layout="constrained")
    FigureCanvasAgg(fig)
    axes = fig.subplots(1, 2)
    for ax, data, label in zip(
        axes,
        [volumes, ratios],
        ["Tetrahedron volume (m³)", "Longest / shortest edge (1)"],
        strict=True,
    ):
        ax.hist(data, bins=30, color="#0072B2", edgecolor="white")
        ax.set(xlabel=label, ylabel="Cell count", title=f"All {len(tets)} tetrahedra")
    path = output_dir / "mesh_quality.png"
    fig.savefig(path, dpi=150)
    fig.clear()
    output.append(str(path))
    np.savetxt(
        output_dir / "mesh_quality.csv",
        np.column_stack([volumes, ratios]),
        delimiter=",",
        header="volume_m3,longest_shortest_edge_ratio",
        comments="",
    )
    provenance = {
        "source_mesh": str(mesh_path.resolve()),
        "source_sha256": hashlib.sha256(mesh_path.read_bytes()).hexdigest(),
        "cell_count": len(tets),
        "excluded_cells": 0,
        "histogram_bins": 30,
        "coordinate_units": "m",
        "section_normal": [0, 1, 0],
        "section_origin_m": list(grid.center),
        "static_renderer": "Matplotlib Agg; PyVista geometric slicing",
        "interpretation": "Geometry quality only; no CFD fields or accuracy claims.",
    }
    (output_dir / "figure_provenance.json").write_text(json.dumps(provenance, indent=2))
    if interactive:
        _show(points, triangles, tags, ordered, palette, grid, section)
    return output


def _show(
    points: np.ndarray,
    triangles: np.ndarray,
    tags: np.ndarray,
    ordered: list[tuple[str, dict[str, Any]]],
    palette: list[str],
    grid: Any = None,
    section: Any = None,
) -> None:
    plotter: Any = pv.Plotter()
    try:
        if grid is not None:
            plotter.add_mesh(grid, style="wireframe", color="#555555", opacity=0.15)
            plotter.add_mesh(section, show_edges=True, color="#56B4E9")
        for i, (name, group) in enumerate(ordered):
            selected = triangles[tags == group["physical_id"]]
            if len(selected):
                faces = np.column_stack([np.full(len(selected), 3), selected]).ravel()
                patch = pv.PolyData(points, faces)
                plotter.add_mesh(patch, color=palette[i % len(palette)], opacity=0.5, label=name)
        plotter.add_legend()
        plotter.show_axes()
        plotter.show()
    finally:
        plotter.close()


def compare_profiles(runs: list[Path]) -> Path:
    """Plot equal-scale cross-sections in m. Reject mixed cases or incomplete profiles."""
    manifests = [json.loads((run / "manifest.json").read_text()) for run in runs]
    labels = ["coarse", "medium", "fine"]
    if len(runs) != 3 or {m["profile"] for m in manifests} != set(labels):
        raise ValueError("supply one coarse, medium and fine run")
    if (
        len({(m["inputs"]["case_sha256"], m["inputs"]["mesh_config_sha256"]) for m in manifests})
        != 1
    ):
        raise ValueError("runs must use the same case and mesh configuration")
    by_profile = {m["profile"]: r for r, m in zip(runs, manifests, strict=True)}
    fig = Figure(figsize=(14, 5.3), layout="constrained")
    FigureCanvasAgg(fig)
    fig.suptitle("Gable interior   /   mesh refinement at the mid-plane", fontsize=16)
    axes = fig.subplots(1, 3, sharex=True, sharey=True)
    for ax, profile in zip(axes, labels, strict=True):
        run = by_profile[profile]
        manifest = json.loads((run / "manifest.json").read_text())
        if manifest["status"] != "completed" or manifest["kind"] != "mesh":
            raise ValueError("comparison requires completed volume meshes")
        native = run / "mesh/mesh.msh"
        if hashlib.sha256(native.read_bytes()).hexdigest() != manifest["mesh_sha256"]:
            raise ValueError("native mesh changed")
        mesh = meshio.read(native)
        tets = mesh.get_cells_type("tetra")
        grid = pv.UnstructuredGrid(
            np.column_stack([np.full(len(tets), 4), tets]).ravel(),
            np.full(len(tets), pv.CellType.TETRA),
            mesh.points,
        )
        section = grid.slice(normal="y", origin=grid.center).triangulate()
        ax.triplot(
            section.points[:, 0],
            section.points[:, 2],
            section.faces.reshape(-1, 4)[:, 1:],
            color="#145375",
            linewidth=0.36,
        )
        ax.set_aspect("equal")
        generation = json.loads((run / "mesh/generation.json").read_text())
        ax.set_title(f"{profile.title()}   ·   {len(tets):,} cells", fontweight="bold", pad=12)
        ax.set_xlabel(f"East (m)\n{run.name}   ·   {generation['runtime_s']:.3f} s", labelpad=8)
    axes[0].set_ylabel("Height (m)")
    output = by_profile["medium"] / "visualizations/refinement.png"
    fig.savefig(output, dpi=160)
    fig.clear()
    return output
