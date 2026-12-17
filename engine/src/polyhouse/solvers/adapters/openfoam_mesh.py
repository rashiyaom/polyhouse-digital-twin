"""Lossless tagged mesh interchange before native OpenFOAM import/checking.

This module does not establish solver compatibility or mesh-quality acceptance.
See docs/architecture/geometry_mesh_handoff.md for fluid-region semantics.
"""

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import meshio
import numpy as np


def _read_source(source: Path) -> Any:
    raw = source.read_bytes()
    if not raw.startswith(b"$MeshFormat\n") or any(
        marker not in raw for marker in (b"$Nodes", b"$Elements", b"$EndElements")
    ):
        raise ValueError("invalid source: a complete Gmsh volume mesh is required")
    try:
        mesh = meshio.read(source, file_format="gmsh")
    except OSError:
        raise
    except (Exception, SystemExit) as exc:
        raise ValueError(f"invalid Gmsh source: {source}") from exc
    if set(mesh.cells_dict) != {"triangle", "tetra"}:
        raise ValueError("source must contain linear triangle boundaries and tetra fluid cells")
    if mesh.points.shape[1:] != (3,) or not np.isfinite(mesh.points).all():
        raise ValueError("source coordinates must be finite Cartesian 3D metres")
    if not mesh.field_data or "gmsh:physical" not in mesh.cell_data:
        raise ValueError("source lacks named physical surface and volume groups")
    named: set[tuple[int, int]] = set()
    for name, data in mesh.field_data.items():
        if len(data) != 2 or int(data[0]) <= 0 or int(data[1]) not in (2, 3):
            raise ValueError(f"source has invalid physical group: {name}")
        identity = (int(data[0]), int(data[1]))
        if identity in named:
            raise ValueError("source has ambiguous physical group names")
        named.add(identity)
    used: set[tuple[int, int]] = set()
    for kind, dimension in (("triangle", 2), ("tetra", 3)):
        cells = mesh.cells_dict[kind]
        if not len(cells) or np.any(cells < 0) or np.any(cells >= len(mesh.points)):
            raise ValueError("source contains empty or invalid cell connectivity")
        tags = mesh.cell_data_dict["gmsh:physical"].get(kind)
        if tags is None or len(tags) != len(cells):
            raise ValueError("source physical tags do not cover every cell")
        used.update((int(tag), dimension) for tag in np.unique(tags))
    if used != named:
        raise ValueError("source physical names and cell tags disagree")
    return mesh


def export_gmsh22(source: Path, destination: Path) -> None:
    """Export tagged triangles/tetrahedra to ASCII MSH 2.2, retaining SI metres.

    Preserve all fluid volumes and internal interface triangles without assigning
    boundary conditions. Never overwrite the source or an existing destination.
    Raise ValueError for invalid source/round-trip data, FileExistsError for an
    existing destination, and OSError for filesystem failures. Native solver
    import and mesh-quality checks remain the caller's responsibility.
    """
    source, destination = Path(source), Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"mesh destination already exists: {destination}")
    original = _read_source(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="gmsh22-", dir=destination.parent) as temporary:
        staged = Path(temporary) / "mesh.msh"
        meshio.write(staged, original, file_format="gmsh22", binary=False)
        converted = _read_source(staged)
        if not np.array_equal(converted.points, original.points):
            raise ValueError("mesh coordinates changed during MSH 2.2 export")
        if set(converted.field_data) != set(original.field_data) or any(
            not np.array_equal(converted.field_data[name], data)
            for name, data in original.field_data.items()
        ):
            raise ValueError("physical group names changed during MSH 2.2 export")
        for kind, cells in original.cells_dict.items():
            if not np.array_equal(converted.cells_dict[kind], cells):
                raise ValueError("cell connectivity changed during MSH 2.2 export")
            for tag in ("gmsh:physical", "gmsh:geometrical"):
                if tag in original.cell_data_dict and not np.array_equal(
                    converted.cell_data_dict[tag][kind], original.cell_data_dict[tag][kind]
                ):
                    raise ValueError(f"{tag} changed during MSH 2.2 export")
        # Atomic no-overwrite publication on the destination filesystem.
        destination.hardlink_to(staged)
