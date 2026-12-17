"""Mesh interchange preserving physical IDs and explicit group-name sidecars."""

import json
from pathlib import Path
from typing import Any

import meshio
import numpy as np


def export_mesh(
    source: Path, destination: Path, groups: dict[str, dict[str, Any]]
) -> dict[str, str]:
    """Export MSH to VTU plus JSON names; raise ValueError on lost cell data.

    Coordinates remain SI meters. VTU does not preserve Gmsh field-data names,
    so its required ``.groups.json`` sidecar maps names to physical IDs.
    Filesystem/read/write failures propagate; existing outputs are not replaced.
    """
    destination = Path(destination)
    if destination.suffix != ".vtu":
        raise ValueError("visualization export requires a .vtu destination")
    sidecar = destination.with_suffix(".groups.json")
    if destination.exists() or sidecar.exists():
        raise FileExistsError(f"export already exists: {destination}")
    mesh = meshio.read(source)
    if "gmsh:physical" not in mesh.cell_data:
        raise ValueError("source mesh lacks physical IDs")
    destination.parent.mkdir(parents=True, exist_ok=True)
    exported = meshio.Mesh(
        mesh.points,
        mesh.cells,
        cell_data={"physical_id": mesh.cell_data["gmsh:physical"]},
    )
    meshio.write(destination, exported)
    imported = meshio.read(destination)
    if not np.array_equal(mesh.points, imported.points):
        raise ValueError("coordinates changed during mesh export")
    for kind in mesh.cells_dict:
        if not np.array_equal(mesh.cells_dict[kind], imported.cells_dict[kind]):
            raise ValueError("cell connectivity changed during mesh export")
        if not np.array_equal(
            mesh.cell_data_dict["gmsh:physical"][kind], imported.cell_data_dict["physical_id"][kind]
        ):
            raise ValueError("physical IDs changed during mesh export")
    sidecar.write_text(json.dumps(groups, indent=2, sort_keys=True) + "\n")
    return {"mesh": str(destination), "groups": str(sidecar)}
