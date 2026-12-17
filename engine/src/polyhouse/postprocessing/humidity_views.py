"""Headless spatial comparisons from validated Phase 05 snapshots."""

import json
from pathlib import Path
from typing import Any

import meshio
import numpy as np
import pyvista as pv
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from polyhouse.geometry.orientation.transform import to_local
from polyhouse.storage.runs import load_case


def _sections(run: Path) -> tuple[float, list[tuple[Any, Any, Any]]]:
    case = load_case(run / "inputs/case.json")
    mesh = meshio.read(run / "mesh/mesh.vtu")
    points = to_local(mesh.points, case.azimuth_rad)
    height = float(json.loads((run / "inputs/solver_config.json").read_bytes())["crop_plane_m"])
    grid = pv.read(run / "mesh/mesh.vtu")
    grid.points = points
    grid = grid.extract_cells(np.flatnonzero(grid.celltypes == pv.CellType.TETRA).tolist())
    if not np.array_equal(
        grid.point_data["vtkOriginalPointIds"][grid.cells.reshape(-1, 5)[:, 1:]],
        mesh.cells_dict["tetra"],
    ):
        raise ValueError("VTK tetrahedron ordering differs from stored fields")
    with np.load(run / "fields/humidity.npz") as f, np.load(run / "inputs/light.npz") as light:
        grid.cell_data["relative"] = 100 * f["rh"]
        grid.cell_data["deficit"] = f["vpd_pa"] / 1000
        leaf = f["leaf_index"]
        crop = np.zeros(len(f["rh"]))
        crop[leaf] = 3.6e6 * f["transpiration_kg_s"] / light["volume_m3"][leaf]
        grid.cell_data["crop"] = crop
        grid.cell_data["inside"] = np.isin(np.arange(len(crop)), leaf).astype(float)
        cut = grid.slice(normal="z", origin=(0.0, 0.0, height), generate_triangles=True)
        if not cut.n_cells:
            raise ValueError("empty crop section")
        sections = [
            (cut.points, cut.regular_faces, cut.cell_data[k]) for k in ("relative", "deficit")
        ]
        rows = cut.cell_data["inside"] > 0
        sections.append((cut.points, cut.regular_faces[rows], cut.cell_data["crop"][rows]))
        face = f["face_index"]
        tri = mesh.cells_dict["triangle"][light["triangle_index"][face]]
        # Sloping roof triangles have a nonzero projection and lie above the eaves.
        roof = np.all(points[tri, 2] >= case.structure.eave_height_m, axis=1)
        deposition = 3.6e6 * f["condensation_kg_s"] / light["area_m2"][face]
        sections.append((points, tri[roof], deposition[roof]))
    return height, sections


def render(day: Path, night: Path) -> None:
    """Save a paired crop-plane and roof map. Raise ValueError for inconsistent heights."""
    a, first = _sections(day)
    b, second = _sections(night)
    if a != b:
        raise ValueError("incompatible section elevations")
    fig = Figure(figsize=(12, 11), facecolor="white", layout="constrained")
    FigureCanvasAgg(fig)
    axes = fig.subplots(2, 4)
    fig.suptitle(
        f"Greenhouse moisture    /    crop plane at {a:g} m and roof deposition",
        weight="bold",
        color="#163a51",
        fontsize=17,
    )
    for j, (title, unit, cmap) in enumerate(
        [
            ("Relative humidity", "%", "viridis"),
            ("Vapor pressure deficit", "kPa", "magma"),
            ("Transpiration", "g / (m³ canopy h)", "YlGn"),
            ("Roof condensation", "g / (m² roof h)", "Blues"),
        ]
    ):
        upper = (
            100.0 if j == 0 else max(float(np.max(s[j][2], initial=0.0)) for s in (first, second))
        )
        for i, section in enumerate((first, second)):
            ax = axes[i, j]
            xyz, tri, values = section[j]
            if not len(tri):
                raise ValueError("no cells for " + title)
            art = ax.tripcolor(
                xyz[:, 0],
                xyz[:, 1],
                triangles=tri,
                facecolors=values,
                cmap=cmap,
                vmin=0,
                vmax=upper,
                edgecolors="none",
            )
            ax.set(
                aspect="equal",
                xlim=axes[i, 0].get_xlim() if j else (xyz[:, 0].min(), xyz[:, 0].max()),
                ylim=axes[i, 0].get_ylim() if j else (xyz[:, 1].min(), xyz[:, 1].max()),
                facecolor="#dce2e8",
                xlabel="Width (m)",
            )
            if i == 0:
                ax.set_title(title, weight="bold", fontsize=12, pad=9)
            if j == 0:
                label = ("DAY", day) if i == 0 else ("NIGHT", night)
                stamp = json.loads((label[1] / "summary.json").read_bytes())["timestamp"]
                ax.set_ylabel(
                    f"{label[0]}   {stamp[11:16]} local    /    Length (m)", weight="bold"
                )
        fig.colorbar(
            art, ax=list(axes[:, j]), orientation="horizontal", label=unit, shrink=0.9, pad=0.04
        )
    fig.savefig(day / "visualizations/humidity.png", dpi=160)
