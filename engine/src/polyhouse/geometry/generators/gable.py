"""OCC gable interior construction in meters, without solid cladding."""

from typing import Any

import gmsh
import numpy as np

from polyhouse.core.models.geometry import Structure
from polyhouse.geometry.orientation.transform import to_local


def polygon(points: list[tuple[float, float, float]]) -> int:
    """Create a planar OCC polygon from ordered SI vertices; OCC errors propagate."""
    p = [gmsh.model.occ.addPoint(*v) for v in points]
    lines = [gmsh.model.occ.addLine(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
    return int(gmsh.model.occ.addPlaneSurface([gmsh.model.occ.addCurveLoop(lines)]))


def build_geometry(structure: Structure) -> dict[str, Any]:
    """Build the enclosed gable volume; return measured m³ and m², or OCC error."""
    s = structure
    w, l, h, r = s.width_m, s.length_m, s.eave_height_m, s.ridge_height_m
    face = polygon([(0, 0, 0), (w, 0, 0), (w, 0, h), (w / 2, 0, r), (0, 0, h)])
    extruded = gmsh.model.occ.extrude([(2, face)], 0, l, 0)
    volume = next(tag for dim, tag in extruded if dim == 3)
    gmsh.model.occ.synchronize()
    groups: dict[str, list[int]] = {
        name: [] for name in ["ground", "roof", "sidewalls", "endwalls"]
    }
    for _, tag in gmsh.model.getBoundary([(3, volume)], oriented=False):
        name = parent_group(s, tag, 0.0)
        groups[name].append(tag)
    return {
        "volumes": [volume],
        "groups": groups,
        "volume_m3": gmsh.model.occ.getMass(3, volume),
        "areas_m2": {
            name: sum(gmsh.model.occ.getMass(2, t) for t in tags) for name, tags in groups.items()
        },
    }


def parent_group(s: Structure, tag: int, azimuth_rad: float) -> str:
    """Classify a planar exterior face by its local centroid (m). OCC errors propagate."""
    center = np.array(gmsh.model.occ.getCenterOfMass(2, tag))
    x, y, z = to_local(center, azimuth_rad)
    # Use the active kernel's length tolerance in m for coplanarity.
    tol = gmsh.option.getNumber("Geometry.Tolerance")
    if abs(z) <= tol:
        return "ground"
    if min(abs(y), abs(y - s.length_m)) <= tol:
        return "endwalls"
    if min(abs(x), abs(x - s.width_m)) <= tol:
        return "sidewalls"
    return "roof"
