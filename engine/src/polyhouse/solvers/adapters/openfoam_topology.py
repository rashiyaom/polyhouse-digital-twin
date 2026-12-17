"""Semantic audit of native ASCII tetrahedral topology against the Gmsh source."""

import re
from pathlib import Path

import meshio
import numpy as np


def _payload(path: Path) -> tuple[int, str]:
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(), flags=re.DOTALL)
    header = re.match(r"\s*FoamFile\s*\{", text)
    if not header:
        raise ValueError(f"missing native ASCII header: {path.name}")
    depth = 1
    end = header.end()
    while end < len(text) and depth:
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    if depth or not re.search(r"\bformat\s+ascii\s*;", text[:end]):
        raise ValueError(f"invalid native ASCII header: {path.name}")
    match = re.fullmatch(r"\s*(\d+)\s*\((.*)\)\s*;?\s*", text[end:], flags=re.DOTALL)
    if not match:
        raise ValueError(f"malformed native list: {path.name}")
    return int(match[1]), match[2]


def _vectors(path: Path, *, faces: bool = False) -> list[tuple[float, ...]]:
    count, body = _payload(path)
    pattern = r"(\d+)\s*\(([^()]*)\)" if faces else r"\(([^()]*)\)"
    rows: list[tuple[float, ...]] = []
    for match in re.finditer(pattern, body):
        values = tuple(float(value) for value in match[2 if faces else 1].split())
        if len(values) != 3 or (faces and int(match[1]) != 3):
            raise ValueError(f"expected three entries per native {path.name} element")
        if not all(np.isfinite(values)) or (faces and any(value != int(value) for value in values)):
            raise ValueError(f"invalid native {path.name} values")
        rows.append(values)
    if len(rows) != count or re.sub(pattern, "", body).strip():
        raise ValueError(f"native {path.name} list length/content mismatch")
    return rows


def _labels(path: Path) -> list[int]:
    count, body = _payload(path)
    values = [int(value) for value in body.split()]
    if len(values) != count:
        raise ValueError(f"native {path.name} list length mismatch")
    return values


def verify_topology(
    source: Path,
    poly_mesh: Path,
    boundary: dict[str, tuple[str, int, int]],
    zones: dict[str, list[int]],
    face_zones: dict[str, list[int]],
) -> None:
    """Require identical tetrahedra, patch triangles and fluid-zone memberships.

    Coordinates are SI metres. This adapter supports retained source point order;
    reject reordering. Allow eight float64 epsilons times max(1 m, |coordinate|)
    solely for the converter's 16-digit ASCII serialization roundoff. This is not
    a physical or solver convergence tolerance. Interface owner/neighbour cells
    must cross the named canopy row and air_domain. Raise ValueError on malformed
    data or mismatches and OSError on missing/unreadable files. No native mesh
    check or CFD solution is implied by this structural audit.
    """
    mesh = meshio.read(source)
    points = np.asarray(_vectors(poly_mesh / "points"), dtype=float)
    source_points = np.asarray(mesh.points, dtype=float)
    if points.shape != source_points.shape or not np.all(
        np.abs(points - source_points)
        <= 8 * np.finfo(np.float64).eps * np.maximum(1.0, np.abs(source_points))
    ):
        raise ValueError("native coordinates changed or source point order was not preserved")
    faces = [
        tuple(sorted(int(value) for value in face))
        for face in _vectors(poly_mesh / "faces", faces=True)
    ]
    if len(set(faces)) != len(faces) or any(
        len(set(face)) != 3 or min(face) < 0 or max(face) >= len(points) for face in faces
    ):
        raise ValueError("native faces are duplicated or contain invalid point labels")
    owner = _labels(poly_mesh / "owner")
    neighbour = _labels(poly_mesh / "neighbour")
    count = len(mesh.cells_dict["tetra"])
    if (
        len(owner) != len(faces)
        or len(neighbour) > len(faces)
        or any(cell < 0 or cell >= count for cell in owner + neighbour)
    ):
        raise ValueError("native owner/neighbour labels do not cover the source cells")
    cell_faces: list[list[tuple[int, ...]]] = [[] for _ in range(count)]
    for i, face in enumerate(faces):
        cell_faces[owner[i]].append(face)
        if i < len(neighbour):
            if owner[i] == neighbour[i]:
                raise ValueError("native owner and neighbour must differ")
            cell_faces[neighbour[i]].append(face)
    cells = [tuple(sorted({point for face in items for point in face})) for items in cell_faces]
    source_cells = [
        tuple(sorted(int(point) for point in cell)) for cell in mesh.cells_dict["tetra"]
    ]
    if any(
        len(items) != 4 or len(cell) != 4 for items, cell in zip(cell_faces, cells, strict=True)
    ) or sorted(cells) != sorted(source_cells):
        raise ValueError("native tetrahedral topology differs from source")
    physical = mesh.cell_data_dict["gmsh:physical"]
    triangles = [
        tuple(sorted(int(point) for point in face)) for face in mesh.cells_dict["triangle"]
    ]
    cell_names: dict[int, str] = {}
    covered_faces: list[int] = []
    for name, group in mesh.field_data.items():
        tag, dimension = (int(value) for value in group)
        if dimension == 3:
            expected = sorted(
                cell
                for cell, physical_tag in zip(source_cells, physical["tetra"], strict=True)
                if physical_tag == tag
            )
            indices = zones.get(name, [])
            if any(index < 0 or index >= count or index in cell_names for index in indices):
                raise ValueError(f"invalid or overlapping native cell zone: {name}")
            if sorted(cells[index] for index in indices) != expected:
                raise ValueError(f"native cell zone membership changed: {name}")
            cell_names.update((index, name) for index in indices)
        else:
            expected_faces = sorted(
                face
                for face, physical_tag in zip(triangles, physical["triangle"], strict=True)
                if physical_tag == tag
            )
            if name.endswith("_interface"):
                indices = face_zones.get(name, [])
                if any(index < 0 or index >= len(neighbour) for index in indices):
                    raise ValueError(f"native interface contains external faces: {name}")
            else:
                _, length, start = boundary.get(name, ("", 0, 0))
                indices = list(range(start, start + length))
                if start < len(neighbour) or length < 0 or start + length > len(faces):
                    raise ValueError(f"native patch range is invalid: {name}")
                covered_faces.extend(indices)
            if sorted(faces[index] for index in indices) != expected_faces:
                raise ValueError(f"native patch/interface triangle membership changed: {name}")
    if set(cell_names) != set(range(count)) or sorted(covered_faces) != list(
        range(len(neighbour), len(faces))
    ):
        raise ValueError("native zones/patches do not partition the complete source topology")
    for name, indices in face_zones.items():
        if name.endswith("_interface"):
            pair = {name.removesuffix("_interface"), "air_domain"}
            for index in indices:
                if (
                    index < 0
                    or index >= len(neighbour)
                    or {cell_names[owner[index]], cell_names[neighbour[index]]} != pair
                ):
                    raise ValueError(
                        f"native interface does not join the named canopy and air: {name}"
                    )
