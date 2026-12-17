"""Single-pass shortwave quadrature. See docs/mathematical_models/phase_03_radiation.md."""

import json
import math
from pathlib import Path
from typing import Any

import meshio
import numpy as np

from polyhouse.core.models.geometry import GeometryCase
from polyhouse.core.models.light import Light
from polyhouse.geometry.orientation.transform import to_local
from polyhouse.physics.radiation.paths import Array, Ids, Scene, path_length

Sources = list[tuple[Array, float, bool]]
Fields = dict[str, np.ndarray[Any, np.dtype[Any]]]


def directions(c: Light, sun: dict[str, Any]) -> Sources:
    """Return local rays toward sun and equal-solid-angle sky, normal beam weights W/m²."""
    src: Sources = []
    if sun["dni_w_m2"] > 0:
        src.append((np.asarray(sun["local_vector"]), sun["dni_w_m2"], True))
    if sun["dhi_w_m2"] > 0:
        m, n = c.sampling.sky_rings, c.sampling.sky_sectors
        for i in range(m):
            z = (i + 0.5) / m
            r = math.sqrt(1 - z * z)
            for j in range(n):
                a = math.tau * (j + 0.5) / n
                src.append(
                    (
                        np.array([r * math.cos(a), r * math.sin(a), z]),
                        2 * sun["dhi_w_m2"] / (m * n),
                        False,
                    )
                )
    return src


def sample(scene: Scene, src: Sources, p: Array) -> Fields:
    """Trace local points in m. Return horizontal W/m², optional photon flux and shadow mask."""
    direct, diffuse, fluence, shadow = np.zeros((4, len(p)))
    for d, w, beam in src:
        tau, blocked = scene.sample(p, d)
        fluence += w * tau
        if beam:
            direct += d[2] * w * tau
            shadow[blocked] = 1
        else:
            diffuse += d[2] * w * tau
    total = direct + diffuse
    out = {
        "direct_w_m2": direct,
        "diffuse_w_m2": diffuse,
        "total_w_m2": total,
        "scalar_w_m2": fluence,
        "shadow": shadow,
    }
    c = scene.cfg
    if c.par_fraction is not None:
        out["par_w_m2"] = total * c.par_fraction
        if c.photons_umol_per_j_par is not None:
            out["ppfd_umol_m2_s"] = out["par_w_m2"] * c.photons_umol_per_j_par
    return out


def _quadrature(tri: Array, order: int) -> Array:
    # Centroids of n² congruent subtriangles in reference triangle coordinates.
    uv = [
        ((i + k) / order, (j + k) / order)
        for k in (1 / 3, 2 / 3)
        for i in range(order)
        for j in range(order - i - int(k > 0.5))
    ]
    a, b, c = tri.transpose(1, 0, 2)
    return np.concatenate([a + u * (b - a) + v * (c - a) for u, v in uv])


def _transport(
    scene: Scene, src: Sources, tri: Array, patch: Ids
) -> tuple[Fields, dict[str, float], Array, int]:
    """Integrate over tagged incoming triangles. Track interior absorption and exit power."""
    order = scene.cfg.sampling.face_order
    a, b, c = tri.transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    plane = np.argmin(np.abs(scene.offsets - tri.mean(axis=1) @ scene.normals.T), axis=1)
    points = _quadrature(tri, order)
    idx = np.tile(np.arange(len(tri)), order**2)
    facets = plane[idx]
    check = scene.classify(points, facets, np.ones(len(points)))
    if not np.array_equal(check.patch, patch[idx]):
        raise ValueError("ray geometry disagrees with tagged exterior triangles")
    components = ("roof", "walls", "net", "structure", "ground")
    outside = {k: np.zeros(len(tri)) for k in components}
    receiver = {k: np.zeros(len(tri)) for k in components}
    inside = {k: np.zeros(len(scene.names)) for k in components}
    row_w = np.zeros(len(scene.rows))
    power = dict.fromkeys(
        ("incident", "reflected", "transmitted", "escaped", "unresolved_reflection"), 0.0
    )
    count = 0
    for d, w, _ in src:
        cos = scene.normals @ d
        # Evaluate interior illumination at receiving subtriangle centroids.
        # Normalize these spatial weights to forward-traced patch watts below.
        back = cos[facets] < -np.finfo(float).eps
        dest = idx[back]
        mu_back = -cos[facets[back]]
        recv = scene.classify(points[back], facets[back], mu_back)
        incoming = scene.sample(recv.points, d)[0] * area[dest] * mu_back * w / order**2
        for key, fraction in scene.layers(recv, inside=True)[1].items():
            receiver[key] += np.bincount(dest, weights=incoming * fraction, minlength=len(tri))
        mask = cos[facets] > np.finfo(float).eps
        face = idx[mask]
        start = points[mask]
        count += len(start)
        mu = cos[facets[mask]]
        h = scene.classify(start, facets[mask], mu)
        energy = w * area[face] * mu / order**2
        power["incident"] += float(energy.sum())
        tau, absorbed, rho = scene.layers(h)
        power["reflected"] += float(energy @ rho)
        for k in components:
            outside[k] += np.bincount(face, weights=energy * absorbed[k], minlength=len(tri))
        energy *= tau
        power["transmitted"] += float(energy.sum())
        # Rows have disjoint x intervals. Propagation is along -d.
        rows = range(len(scene.rows))
        for j in reversed(rows) if d[0] > 0 else iter(rows):
            intercepted = energy * (-np.expm1(-scene.beta * path_length(start, -d, scene.rows[j])))
            absorbed_w = float(intercepted.sum()) * scene.cfg.crop.intercepted_absorptance
            row_w[j] += absorbed_w
            power["unresolved_reflection"] += float(intercepted.sum()) - absorbed_w
            energy -= intercepted
        end = scene.hit(start, -d)
        tau, absorbed, rho = scene.layers(end, inside=True)
        power["escaped"] += float(energy @ tau)
        power["unresolved_reflection"] += float(energy @ rho)
        for k in components:
            inside[k] += np.bincount(
                end.patch, weights=energy * absorbed[k], minlength=len(scene.names)
            )

    # Preserve each component's watts independently.
    fluxes: Fields = {"area_m2": area}
    total = np.zeros(len(tri))
    for k in components:
        for i in np.flatnonzero(inside[k]):
            use = patch == i
            weights = receiver[k][use]
            if not weights.sum():
                raise ValueError("unresolved receiver footprint, increase face_order")
            outside[k][use] += inside[k][i] * weights / weights.sum()
        power[k] = float(outside[k].sum())
        fluxes[k + "_flux_w_m2"] = outside[k] / area
        total += outside[k]
    fluxes["surface_flux_w_m2"] = total / area
    power["canopy"] = float(row_w.sum())
    power["residual"] = power["incident"] - math.fsum(
        power[k] for k in (*components, "canopy", "reflected", "escaped", "unresolved_reflection")
    )
    return fluxes, power, row_w, count


def grid(scene: Scene) -> tuple[Array, Array]:
    """Return cell-centred local x,y plane coordinates (m) at configured resolution."""
    nx = scene.cfg.sampling.across
    ny = max(1, round(nx * scene.length / scene.width))
    x, y = np.meshgrid(
        (np.arange(nx) + 0.5) * scene.width / nx, (np.arange(ny) + 0.5) * scene.length / ny
    )
    return x, y


def solve(
    run: Path, case: GeometryCase, c: Light, sun: dict[str, Any]
) -> tuple[Fields, dict[str, Any]]:
    """Compute shortwave and thermal arrays in SI on a verified mesh. Reject unmapped power."""
    scene = Scene(case, c)
    src = directions(c, sun)
    mesh = meshio.read(run / "mesh/mesh.vtu")
    groups = json.loads((run / "mesh/groups.json").read_text())
    ids = mesh.cell_data_dict["physical_id"]
    vertices = to_local(mesh.points, case.azimuth_rad)
    tet = vertices[mesh.cells_dict["tetra"]]
    volume = np.abs(np.linalg.det(tet[:, 1:] - tet[:, :1])) / 6
    centers = tet.mean(axis=1)
    lookup = {groups[k]["physical_id"]: j for j, k in enumerate(scene.names) if k in groups}
    exterior = np.flatnonzero(np.isin(ids["triangle"], list(lookup)))
    patch = np.array([lookup[int(i)] for i in ids["triangle"][exterior]])
    tri = vertices[mesh.cells_dict["triangle"][exterior]]
    flux, power, watts, count = _transport(scene, src, tri, patch)
    x, y = grid(scene)
    top = case.canopy.canopy_height_m if case.canopy else c.crop_plane_m
    heights = {"crop": c.crop_plane_m, "top": top, "ground": 0.0}
    planes = [np.column_stack((x.ravel(), y.ravel(), np.full(x.size, z))) for z in heights.values()]
    light = sample(scene, src, np.vstack([centers, *planes]))
    fields: Fields = {k: v[: len(tet)] for k, v in light.items()}
    fields.update(
        flux,
        volume_m3=volume,
        plane_x_m=x,
        plane_y_m=y,
        triangle_index=exterior,
        cell_region=ids["tetra"],
        face_region=ids["triangle"][exterior],
    )
    for j, key in enumerate(heights):
        start = len(tet) + j * x.size
        for k, v in light.items():
            fields[f"{key}_{k}"] = v[start : start + x.size].reshape(x.shape)
    source = np.zeros(len(tet))
    rows = {}
    for j, w in enumerate(watts, 1):
        name = f"canopy_row_{j}"
        rows[name] = float(w)
        use = ids["tetra"] == groups[name]["physical_id"]
        shape = fields["scalar_w_m2"][use] * scene.beta * c.crop.intercepted_absorptance
        raw = float(shape @ volume[use])
        if w > 0 and not raw:
            raise ValueError("unresolved canopy source on this mesh")
        if raw:
            source[use] = w * shape / raw
    fields["source_w_m3"] = source
    plane = fields["crop_total_w_m2"]
    mean = float(plane.mean())
    crop = {
        "mean_w_m2": mean,
        "min_w_m2": float(np.min(plane)),
        "max_w_m2": float(np.max(plane)),
        "uniformity": float(np.min(plane) / mean) if mean else None,
    }
    if case.canopy:
        mask = np.zeros(x.shape, dtype=bool)
        for a, b, _, dx, dy, _ in scene.rows:
            mask |= (x >= a) & (x < a + dx) & (y >= b) & (y < b + dy)
        if not mask.any():
            raise ValueError("increase across to resolve canopy footprint")
        for key in heights:
            crop[key + "_row_mean_w_m2"] = float(fields[key + "_total_w_m2"][mask].mean())
    return fields, {
        "power_w": power,
        "row_absorbed_w": rows,
        "crop": crop,
        "sampling": {
            "sky_directions": sum(not beam for _, _, beam in src),
            "entry_rays": count,
            "cells": len(tet),
        },
    }


def hourly(case: GeometryCase, c: Light) -> list[dict[str, Any]]:
    """Clear-sky crop plane means in W/m² at local fixed-offset hours. Reject measured replay."""
    from datetime import datetime

    from polyhouse.physics.radiation.solar_position import forcing

    scene = Scene(case, c)
    x, y = grid(scene)
    p = np.column_stack((x.ravel(), y.ravel(), np.full(x.size, c.crop_plane_m)))
    day = datetime.fromisoformat(c.timestamp)
    result = []
    for hour in range(24):
        stamp = day.replace(hour=hour, minute=0, second=0, microsecond=0).isoformat()
        sun = forcing(c, case.azimuth_rad, stamp)
        fields = sample(scene, directions(c, sun), p)
        result.append(
            {"timestamp": stamp, "solar": sun, "mean_w_m2": float(fields["total_w_m2"].mean())}
        )
    return result
