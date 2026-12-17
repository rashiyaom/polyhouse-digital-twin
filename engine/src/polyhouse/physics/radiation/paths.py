"""Convex rays and layer optics. See docs/{mathematical_models,assumptions}/phase_03_radiation.md."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from polyhouse.core.models.geometry import GeometryCase
from polyhouse.core.models.light import Layer, Light

Array = NDArray[np.float64]
Ids = NDArray[np.int64]


def transmission(material: Layer, mu: Array) -> Array:
    """Return bounded broadband transmission at incidence cosine mu, zero at grazing."""
    return np.asarray(
        material.tau
        * np.maximum(0.0, 1 - material.b * (1 / np.where(mu > 0, mu, 1.0) - 1))
        * (mu > 0)
    )


def path_length(p: Array, d: Array, box: tuple[float, ...]) -> Array:
    """Forward length in a finite row (m) for each point and common unit direction."""
    lo, hi = np.zeros(len(p)), np.full(len(p), np.inf)
    for j in range(3):
        a, b = box[j], box[j] + box[j + 3]
        if d[j] == 0:
            hi[(p[:, j] < a) | (p[:, j] > b)] = 0
        else:
            x, y = (a - p[:, j]) / d[j], (b - p[:, j]) / d[j]
            lo = np.maximum(lo, np.minimum(x, y))
            hi = np.minimum(hi, np.maximum(x, y))
    return np.maximum(0.0, hi - lo)


@dataclass
class Hit:
    """Local intersection in m, incidence cosine and physical patch index for each ray."""

    points: Array
    mu: Array
    patch: Ids
    roof: NDArray[np.bool_]
    strip: NDArray[np.bool_]
    opening: NDArray[np.bool_]
    ground: NDArray[np.bool_]


class Scene:
    """Analytical equivalent of Phase 01 gable surfaces. Reject incompatible SI settings."""

    def __init__(self, case: GeometryCase, c: Light):
        self.case = case
        self.cfg = c
        s = case.structure
        self.width = s.width_m
        self.length = s.length_m
        if c.structure_x_m and c.structure_x_m[1] > self.width:
            raise ValueError("roof strip exceeds house")
        if c.crop_plane_m >= s.eave_height_m:
            raise ValueError("full crop slice must be below eave")
        self.slope = (s.ridge_height_m - s.eave_height_m) / (self.width / 2)
        self.normals = np.array(
            [
                [0.0, 0, -1],
                [-1, 0, 0],
                [1, 0, 0],
                [0, -1, 0],
                [0, 1, 0],
                [-self.slope, 0, 1],
                [self.slope, 0, 1],
            ]
        )
        mag = np.linalg.norm(self.normals, axis=1)
        self.normals /= mag[:, None]
        self.offsets = (
            np.array(
                [
                    0,
                    0,
                    self.width,
                    0,
                    self.length,
                    s.eave_height_m,
                    s.eave_height_m + self.slope * self.width,
                ]
            )
            / mag
        )
        self.names = ["ground", "sidewalls", "endwalls", "roof"]
        for v in case.vents:
            self.names.extend([f"vent_{v.vent_id}", f"vent_{v.vent_id}_closed"])
        self.rows = case.canopy.boxes() if case.canopy else []
        self.beta = (
            c.crop.projection * c.crop.lai / case.canopy.canopy_height_m if case.canopy else 0.0
        )

    def hit(self, p: Array, d: Array) -> Hit:
        """Intersect unit rays starting inside the gable with the first outward plane in m."""
        cos = self.normals @ d
        dist = np.full(len(p), np.inf)
        plane = np.zeros(len(p), dtype=np.int64)
        for i in np.flatnonzero(cos > np.finfo(float).eps):
            t = (self.offsets[i] - (p * self.normals[i]).sum(axis=1)) / cos[i]
            mask = t < dist
            plane[mask] = i
            dist[mask] = t[mask]
        if not np.isfinite(dist).all():
            raise ValueError("invalid direction or starting points")
        return self.classify(p + dist[:, None] * d, plane, cos[plane])

    def classify(self, p: Array, plane: Ids, mu: Array) -> Hit:
        """Identify open/closed regions via V0.1 surface coordinates in m. Return layer masks."""
        x, y, z = p.T
        roof = plane >= 5
        patch = np.array([0, 1, 1, 2, 2, 3, 3])[plane]
        opening = np.zeros(len(p), dtype=bool)
        parents = {"side_left": 1, "side_right": 2, "roof_left": 5, "roof_right": 6}
        for i, v in enumerate(self.case.vents):
            height = (
                (z - self.case.structure.eave_height_m) * np.hypot(1, self.slope) / self.slope
                if v.parent_surface.startswith("roof")
                else z
            )
            inside = (
                (plane == parents[v.parent_surface])
                & (y >= v.u_m)
                & (y < v.u_m + v.width_m)
                & (height >= v.v_m)
                & (height < v.v_m + v.height_m)
            )
            opened = inside & (height < v.v_m + v.height_m * v.opening_fraction)
            patch[inside] = 5 + 2 * i
            patch[opened] = 4 + 2 * i
            opening |= opened
        strip = np.zeros(len(p), dtype=bool)
        if self.cfg.structure_x_m:
            a, b = self.cfg.structure_x_m
            strip = roof & ~opening & (x >= a) & (x < b)
        return Hit(p, mu, patch, roof, strip, opening, plane == 0)

    def layers(self, h: Hit, *, inside: bool = False) -> tuple[Array, dict[str, Array], Array]:
        """Return transmitted, absorbed by component and reflected fractions. Single pass."""
        c = self.cfg
        net = c.shade_layers[str(c.shade_percent)]
        cover = c.materials[c.cover]
        solid = ~(h.opening | h.ground | h.strip)
        screen = solid.copy()
        if c.shade_placement != "all":
            screen &= h.roof if c.shade_placement == "roof" else ~h.roof
        tn = np.where(screen, transmission(net, h.mu), 1.0)
        tc = np.where(solid, transmission(cover, h.mu), 1.0)
        ac = cover.alpha * solid * (1.0 if inside else tn)
        absorbed = {
            "roof": ac * h.roof,
            "walls": ac * ~h.roof,
            "net": net.alpha * screen * (tc if inside else 1.0),
            "ground": c.materials["ground"].alpha * h.ground,
            "structure": c.materials["structure"].alpha * h.strip,
        }
        tau = tn * tc * ~(h.strip | h.ground)
        # Lost angular transmission goes to reflection. No reflected ray is tracked again.
        rc = np.maximum(0.0, 1 - tc - cover.alpha * solid)
        rn = np.maximum(0.0, 1 - tn - net.alpha * screen)
        rho = (
            (rc + tc * rn if inside else rn + tn * rc)
            + c.materials["structure"].rho * h.strip
            + c.materials["ground"].rho * h.ground
        )
        return tau, {k: np.asarray(v, dtype=np.float64) for k, v in absorbed.items()}, rho

    def sample(self, p: Array, d: Array) -> tuple[Array, NDArray[np.bool_]]:
        """Trace toward sky. Return directional transmission and structural shadow mask."""
        h = self.hit(p, d)
        t = self.layers(h)[0]
        for row in self.rows:
            t *= np.exp(-self.beta * path_length(p, d, row))
        return t, h.strip
