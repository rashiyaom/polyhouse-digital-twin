"""Partition enclosed computational boundaries into open and closed vent patches."""

from math import hypot
from typing import Any

import gmsh

from polyhouse.core.models.geometry import GeometryCase, Structure, Vent
from polyhouse.geometry.generators.gable import build_geometry, parent_group, polygon


def vent_point(s: Structure, v: Vent, u: float, height: float) -> tuple[float, float, float]:
    """Map surface-local (u,v), in m, into local Cartesian meters."""
    right = v.parent_surface.endswith("right")
    if v.parent_surface.startswith("side"):
        return (s.width_m if right else 0, u, height)
    rise = s.ridge_height_m - s.eave_height_m
    slope = hypot(s.width_m / 2, rise)
    dx = height * s.width_m / (2 * slope)
    return (s.width_m - dx if right else dx, u, s.eave_height_m + height * rise / slope)


def build_case_geometry(case: GeometryCase) -> dict[str, Any]:
    """Create OCC fluid and vent regions; return SI metrics, propagate OCC errors."""
    base = build_geometry(case.structure)
    tools = []
    names = []
    for v in case.vents:
        opening = v.height_m * v.opening_fraction
        for name, start, height in [
            (f"vent_{v.vent_id}", v.v_m, opening),
            (f"vent_{v.vent_id}_closed", v.v_m + opening, v.height_m - opening),
        ]:
            if height > 0:
                pts = [
                    vent_point(case.structure, v, u, z)
                    for u, z in [
                        (v.u_m, start),
                        (v.u_m + v.width_m, start),
                        (v.u_m + v.width_m, start + height),
                        (v.u_m, start + height),
                    ]
                ]
                tools.append((2, polygon(pts)))
                names.append(name)
    if case.canopy:
        for i, box in enumerate(case.canopy.boxes(), 1):
            tools.append((3, gmsh.model.occ.addBox(*box)))
            names.append(f"canopy_row_{i}")
    groups: dict[str, list[int]] = {}
    volume_groups: dict[str, list[int]] = {}
    # Rotate unfragmented tools together. Rotating a conformal partition later
    # can renumber its OCC faces and invalidate the fragment-to-patch map.
    if case.azimuth_rad:
        gmsh.model.occ.rotate(
            [(3, t) for t in base["volumes"]] + tools, 0, 0, 0, 0, 0, 1, -case.azimuth_rad
        )
        gmsh.model.occ.synchronize()
    if tools:
        _, mapping = gmsh.model.occ.fragment([(3, t) for t in base["volumes"]], tools)
        gmsh.model.occ.synchronize()
        for name, entities in zip(names, mapping[1:], strict=True):
            target = volume_groups if name.startswith("canopy_") else groups
            dimension = 3 if name.startswith("canopy_") else 2
            target[name] = [t for d, t in entities if d == dimension]
    volumes = [t for d, t in gmsh.model.getEntities(3)]
    canopy_tags = {t for ts in volume_groups.values() for t in ts}
    volume_groups["air_domain"] = [t for t in volumes if t not in canopy_tags]
    for name, tags in list(volume_groups.items()):
        if name.startswith("canopy_"):
            groups[name + "_interface"] = [
                t
                for _, t in gmsh.model.getBoundary([(3, t) for t in tags], oriented=False)
                if len(gmsh.model.getAdjacencies(2, t)[0]) == 2
            ]
    assigned = {t for ts in groups.values() for t in ts}
    s = case.structure
    for _, tag in gmsh.model.getBoundary([(3, t) for t in volumes], combined=True, oriented=False):
        if tag in assigned:
            continue
        name = parent_group(s, tag, case.azimuth_rad)
        groups.setdefault(name, []).append(tag)
    return {
        "volumes": volumes,
        "groups": groups,
        "volume_groups": volume_groups,
        "volumes_m3": {
            n: sum(gmsh.model.occ.getMass(3, t) for t in ts) for n, ts in volume_groups.items()
        },
        "volume_m3": sum(gmsh.model.occ.getMass(3, t) for t in volumes),
        "areas_m2": {n: sum(gmsh.model.occ.getMass(2, t) for t in ts) for n, ts in groups.items()},
    }
