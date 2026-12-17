"""Independent imported linear-tetrahedron geometry and topology verification.

This verifies geometric consistency, not CFD solution accuracy. All lengths are
meters and volumes m³. Acceptance tolerances are supplied by the run configuration.
"""

from collections import defaultdict
from itertools import combinations
from math import hypot, isclose
from pathlib import Path
from typing import Any

import meshio
import numpy as np
from numpy.typing import NDArray

from polyhouse.core.models.geometry import GeometryCase


def _blocks(mesh: Any, kind: str) -> tuple[NDArray[Any], NDArray[Any]]:
    """Collect connectivity and physical IDs, raising ValueError for missing IDs."""
    physical = mesh.cell_data.get("gmsh:physical", mesh.cell_data.get("physical_id"))
    if physical is None or len(physical) != len(mesh.cells):
        raise ValueError("mesh lacks physical IDs for every cell block")
    cells = []
    tags = []
    for block, ids in zip(mesh.cells, physical, strict=True):
        if block.type not in {"triangle", "tetra"}:
            raise ValueError(f"unsupported element type: {block.type}")
        if block.type == kind:
            if len(block.data) != len(ids):
                raise ValueError("physical ID count does not match cell count")
            cells.append(block.data)
            tags.append(ids)
    if not cells:
        raise ValueError(f"mesh has no {kind} elements")
    return np.concatenate(cells), np.concatenate(tags)


def verify_mesh(
    path: Path,
    expected_volume: float,
    groups: dict[str, dict[str, Any]],
    tolerances: dict[str, Any],
) -> dict[str, Any]:
    """Verify imported SI mesh; return measured metrics or raise ValueError.

    Require positive oriented tetrahedra, unique cells, a single face-connected
    domain, manifold complete exterior triangles, and labeled canopy interfaces.
    ``volume_relative`` is dimensionless; ``min_volume_m3`` is an absolute floor.
    Native MSH carries names; VTU uses the exported groups sidecar for names.
    """
    relative_limit = float(tolerances["volume_relative"])
    volume_floor = float(tolerances["min_volume_m3"])
    if not np.isfinite([expected_volume, relative_limit, volume_floor]).all():
        raise ValueError("volume and tolerances must be finite")
    if expected_volume <= 0 or relative_limit < 0 or volume_floor < 0:
        raise ValueError("invalid volume or tolerance")
    mesh = meshio.read(path)
    points = np.asarray(mesh.points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError("mesh coordinates must be finite Cartesian 3D meters")
    tetra, volume_ids = _blocks(mesh, "tetra")
    triangles, surface_ids = _blocks(mesh, "triangle")
    for elements in (tetra, triangles):
        if np.any(elements < 0) or np.any(elements >= len(points)):
            raise ValueError("element references an invalid node")
        if len(np.unique(np.sort(elements, axis=1), axis=0)) != len(elements):
            raise ValueError("duplicate mesh elements")
    if path.suffix == ".msh" and set(mesh.field_data) != set(groups):
        raise ValueError(
            "native physical group names missing or inconsistent with interface mapping"
        )
    if path.suffix == ".vtu":
        import json

        if json.loads(path.with_suffix(".groups.json").read_text()) != groups:
            raise ValueError("VTU physical group sidecar mismatch")
    named: dict[tuple[int, int], str] = {}
    for name, group in groups.items():
        pair = (int(group["dimension"]), int(group["physical_id"]))
        if pair[0] not in (2, 3) or pair[1] <= 0 or pair in named:
            raise ValueError("invalid or duplicate physical group mapping")
        named[pair] = name
        ids = surface_ids if pair[0] == 2 else volume_ids
        if pair[1] not in ids:
            raise ValueError(f"physical group {name} has no elements")
        if name in mesh.field_data:
            declared = mesh.field_data[name]
            if tuple(int(v) for v in declared) != (pair[1], pair[0]):
                raise ValueError(f"physical group {name} disagrees with mesh names")
    for dimension, ids in [(2, surface_ids), (3, volume_ids)]:
        if any((dimension, int(tag)) not in named for tag in np.unique(ids)):
            raise ValueError("mesh contains unrecognized physical IDs")
    vertices = points[tetra]
    signed = np.linalg.det(vertices[:, 1:] - vertices[:, :1]) / 6
    if not np.isfinite(signed).all() or np.any(signed <= volume_floor):
        raise ValueError("tetrahedra must have strictly positive signed volume above floor")
    faces: dict[tuple[int, ...], list[int]] = defaultdict(list)
    for index, cell in enumerate(tetra):
        for cell_face in combinations(cell, 3):
            faces[tuple(sorted(int(node) for node in cell_face))].append(index)
    if any(len(owners) > 2 for owners in faces.values()):
        raise ValueError("nonmanifold tetrahedron face")
    exterior = {face for face, owners in faces.items() if len(owners) == 1}
    triangles_by_face = {
        tuple(sorted(int(n) for n in tri)): int(tag)
        for tri, tag in zip(triangles, surface_ids, strict=True)
    }
    if not exterior <= triangles_by_face.keys():
        raise ValueError("exterior boundary is missing tagged triangles")
    neighbors: list[list[int]] = [[] for _ in tetra]
    for face, owners in faces.items():
        if len(owners) == 2:
            a, b = owners
            neighbors[a].append(b)
            neighbors[b].append(a)
            if volume_ids[a] != volume_ids[b] and face not in triangles_by_face:
                raise ValueError("fluid subdomain interface lacks a tagged triangle")
    for face, tag in triangles_by_face.items():
        owners = faces.get(face, [])
        name = named[(2, tag)]
        interface = name.startswith("canopy_") and name.endswith("_interface")
        if interface:
            if len(owners) != 2 or volume_ids[owners[0]] == volume_ids[owners[1]]:
                raise ValueError("canopy interface must join two distinct fluid subdomains")
            canopy_name = name.removesuffix("_interface")
            owner_names = {named[(3, int(volume_ids[o]))] for o in owners}
            if canopy_name not in owner_names or "air_domain" not in owner_names:
                raise ValueError("canopy interface physical group does not match its volumes")
        elif len(owners) != 1:
            raise ValueError("exterior physical group triangle is not an exterior face")
    visited = {0}
    frontier = [0]
    while frontier:
        for adjacent in neighbors[frontier.pop()]:
            if adjacent not in visited:
                visited.add(adjacent)
                frontier.append(adjacent)
    if len(visited) != len(tetra):
        raise ValueError("mesh must form one face-connected fluid domain")
    measured_volume = float(signed.sum())
    discrepancy = abs(measured_volume - expected_volume) / expected_volume
    if discrepancy > relative_limit:
        raise ValueError(
            f"mesh volume relative error {discrepancy:.6g} exceeds {relative_limit:.6g}"
        )
    edge_lengths = np.stack(
        [
            np.linalg.norm(vertices[:, i] - vertices[:, j], axis=1)
            for i, j in combinations(range(4), 2)
        ],
        axis=1,
    )
    edge_ratio = edge_lengths.max(axis=1) / edge_lengths.min(axis=1)
    # Circumcentre relative to vertex 0, obtained by equating squared distances.
    offsets = vertices[:, 1:] - vertices[:, :1]
    center = np.linalg.solve(2 * offsets, (offsets**2).sum(axis=2)[..., None])[..., 0]
    radius = np.linalg.norm(center, axis=1)
    skewness = 1 - signed / (8 * radius**3 / (9 * np.sqrt(3)))
    internal = [(face, owners) for face, owners in faces.items() if len(owners) == 2]
    max_angle = 0.0
    if internal:
        face_nodes, owner_pairs = zip(*internal, strict=True)
        a, b, c = points[np.asarray(face_nodes)].transpose(1, 0, 2)
        normal = np.cross(b - a, c - a)
        centroids = vertices.mean(axis=1)
        left, right = centroids[np.asarray(owner_pairs)].transpose(1, 0, 2)
        if np.any(((left - a) * normal).sum(axis=1) * ((right - a) * normal).sum(axis=1) >= 0):
            raise ValueError("cells overlap on the same side of a shared face")
        delta = right - left
        cosine = np.abs((normal * delta).sum(axis=1)) / (
            np.linalg.norm(normal, axis=1) * np.linalg.norm(delta, axis=1)
        )
        max_angle = float(np.degrees(np.arccos(np.clip(cosine, 0, 1))).max())
    quality = {
        "max_non_orthogonality_deg": max_angle,
        "max_skewness": float(skewness.max()),
        "max_aspect_ratio": float(edge_ratio.max()),
    }
    for metric, value in quality.items():
        if not np.isfinite(value) or (
            metric in tolerances
            and (not np.isfinite(tolerances[metric]) or value > tolerances[metric])
        ):
            raise ValueError(f"{metric} {value:.8g} exceeds configured limit or is invalid")
    a, b, c = points[triangles].transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    return {
        **quality,
        "areas_m2": {
            n: float(areas[surface_ids == tag].sum()) for (d, tag), n in named.items() if d == 2
        },
        "volumes_m3": {
            n: float(signed[volume_ids == tag].sum()) for (d, tag), n in named.items() if d == 3
        },
        "passed": True,
        "node_count": len(points),
        "cell_count": len(tetra),
        "surface_triangle_count": len(triangles),
        "exterior_face_count": len(exterior),
        "connected_components": 1,
        "cell_types": ["tetra"],
        "volume_m3": measured_volume,
        "min_cell_volume_m3": float(signed.min()),
        "relative_volume_error": discrepancy,
        "max_edge_ratio": float(edge_ratio.max()),
        "edge_ratio_values": edge_ratio.tolist(),
        "cell_volume_m3_values": signed.tolist(),
        "bounding_box_m": {"min": points.min(axis=0).tolist(), "max": points.max(axis=0).tolist()},
        "boundary_face_counts": {
            name: int(np.count_nonzero(surface_ids == tag))
            for (dimension, tag), name in named.items()
            if dimension == 2
        },
    }


def check_regions(
    case: GeometryCase, measured: dict[str, Any], tolerances: dict[str, float]
) -> None:
    """Compare exact planar areas (m²) and fluid partitions (m³), raising ValueError on mismatch."""
    house = case.structure
    w, l, h, r = house.width_m, house.length_m, house.eave_height_m, house.ridge_height_m
    areas = {
        "ground": w * l,
        "sidewalls": 2 * l * h,
        "endwalls": w * (h + r),
        "roof": 2 * l * hypot(w / 2, r - h),
    }
    volumes = {"air_domain": house.volume_m3}
    for v in case.vents:
        name = "vent_" + v.vent_id
        area = v.width_m * v.height_m
        areas["roof" if v.parent_surface.startswith("roof") else "sidewalls"] -= area
        if v.opening_fraction > 0:
            areas[name] = area * v.opening_fraction
        if v.opening_fraction < 1:
            areas[name + "_closed"] = area * (1 - v.opening_fraction)
    if case.canopy:
        for i, (_, _, _, width, length, height) in enumerate(case.canopy.boxes(), 1):
            row = f"canopy_row_{i}"
            volumes[row] = width * length * height
            volumes["air_domain"] -= volumes[row]
            areas[row + "_interface"] = width * length + 2 * (width + length) * height
    for key, expected, limit in [
        ("areas_m2", areas, "area_relative"),
        ("volumes_m3", volumes, "volume_relative"),
    ]:
        actual = measured[key]
        if actual.keys() != expected.keys():
            raise ValueError(f"{key} group mismatch: {sorted(actual.keys() ^ expected.keys())}")
        for name, reference in expected.items():
            if reference <= 0 or not isclose(reference, actual[name], rel_tol=tolerances[limit]):
                raise ValueError(f"{name} {key}: measured {actual[name]}, expected {reference}")
