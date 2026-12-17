"""Steady P1 air and balanced stack ventilation. See docs/mathematical_models/phase_04_thermal.md."""

import json
from pathlib import Path
from typing import Any

import meshio
import numpy as np
from numpy.typing import NDArray
from scipy.optimize import brentq
from scipy.sparse import bmat, coo_matrix, csr_matrix, diags
from scipy.sparse.linalg import spsolve

from polyhouse.core.models.thermal import Thermal
from polyhouse.physics.thermal.exchange import Vector, radiation_coefficient, stack_flux

Ids = NDArray[np.int64]
Fields = dict[str, NDArray[Any]]


def stiffness(points: Vector, tet: Ids, conductivity: float) -> csr_matrix:
    """Assemble constant-k P1 conduction in W/K on tetrahedra in m. Reject zero volumes."""
    vertices = points[tet]
    jac = vertices[:, 1:] - vertices[:, :1]
    volume = np.abs(np.linalg.det(jac)) / 6
    if np.any(volume <= 0) or conductivity <= 0:
        raise ValueError("positive cell volumes and conductivity required")
    grad = np.linalg.inv(jac) @ np.column_stack((-np.ones(3), np.eye(3)))
    local = conductivity * volume[:, None, None] * (grad.transpose(0, 2, 1) @ grad)
    row, col = np.broadcast_arrays(tet[:, :, None], tet[:, None, :])
    return coo_matrix((local.ravel(), (row.ravel(), col.ravel())), shape=(len(points),) * 2).tocsr()


def ventilation(
    points: Vector, tet: Ids, volume: Vector, openings: Ids, area: Vector, c: Thermal
) -> tuple[csr_matrix, Vector, float]:
    """Transport kg/s at +1 K mean excess. Return conservative operator, face rates and kg/s defect."""
    n = len(points)
    z = points[openings, 2].mean(axis=1)
    if not z.size or np.ptp(z) == 0:
        return csr_matrix((n, n)), np.zeros_like(area), 0.0

    def rates(neutral: float) -> Vector:
        return stack_flux(z, area, c.outside_k + 1, neutral, c)

    level = brentq(lambda h: float(rates(h).sum()), z.min(), z.max(), xtol=np.finfo(float).eps)
    rate = rates(level)
    # Equivalent minimum-dissipation paths. The graph potential is not CFD pressure.
    i, j = np.triu_indices(4, k=1)
    a, b = tet[:, i].ravel(), tet[:, j].ravel()
    weights = volume.repeat(6) / np.sum((points[a] - points[b]) ** 2, axis=1)
    edge = np.arange(len(a))
    inc = coo_matrix(
        (np.r_[np.ones(len(a)), -np.ones(len(a))], (np.r_[a, b], np.r_[edge, edge])),
        shape=(n, len(a)),
    ).tocsr()
    exterior = np.bincount(openings.ravel(), weights=rate.repeat(3) / 3, minlength=n)
    lap = inc @ diags(weights) @ inc.T
    potential = np.r_[0.0, spsolve(lap[1:, 1:], -exterior[1:])]
    flux = weights * (inc.T @ potential)
    defect = float(np.max(np.abs(inc @ flux + exterior)))
    up = np.where(flux >= 0, a, b)
    down = np.where(flux >= 0, b, a)
    # Inlet enthalpy is zero relative to outside. Outlets remove local nodal enthalpy.
    out = np.bincount(openings.ravel(), weights=np.maximum(rate, 0).repeat(3) / 3, minlength=n)
    transport = coo_matrix(
        (np.r_[abs(flux), -abs(flux)], (np.r_[up, down], np.r_[up, up])), shape=(n, n)
    )
    return transport.tocsr() + diags(out), rate, defect


def solve(run: Path, c: Thermal, lad: float, history: list[dict[str, float]]) -> Fields:
    """Solve dry-air and solid temperatures in K. Raise on unresolved inputs or nonconvergence."""
    mesh = meshio.read(run / "mesh/mesh.vtu")
    groups = json.loads((run / "mesh/groups.json").read_text())
    with np.load(run / "inputs/light.npz", allow_pickle=False) as data:
        f = dict(data)
    p = mesh.points
    tet = mesh.cells_dict["tetra"]
    tri = mesh.cells_dict["triangle"][f["triangle_index"]]
    vents = [
        v["physical_id"]
        for k, v in groups.items()
        if k.startswith("vent_") and not k.endswith("_closed")
    ]
    aperture = np.isin(f["face_region"], vents)
    ground = f["face_region"] == groups["ground"]["physical_id"]
    cover = ~(aperture | ground)
    # Surface nodes are ordered ground then envelope, followed by leaf nodes.
    faces = np.r_[np.flatnonzero(ground), np.flatnonzero(cover)]
    leaves = np.flatnonzero((f["cell_region"] != groups["air_domain"]["physical_id"]) & (lad > 0))
    volume = f["volume_m3"]
    area = f["area_m2"]
    if np.any(f["surface_flux_w_m2"][aperture]) or (lad <= 0 and np.any(f["source_w_m3"])):
        raise ValueError("source lacks thermal receiver")
    n, ng, nf = len(p), int(ground.sum()), len(faces)
    ns = nf + len(leaves)
    env = slice(ng, nf)
    skin_area = np.r_[area[faces], lad * volume[leaves]]
    conv = skin_area * np.r_[np.full(nf, c.inside_w_m2_k), np.full(len(leaves), c.leaf_w_m2_k)]
    # Positive lumped convection exchange with adjacent air vertices.
    row = np.r_[np.arange(nf).repeat(3), np.arange(nf, ns).repeat(4)]
    col = np.r_[tri[faces].ravel(), tet[leaves].ravel()]
    weights = np.r_[conv[:nf].repeat(3) / 3, conv[nf:].repeat(4) / 4]
    film = coo_matrix((weights, (row, col)), shape=(ns, n)).tocsr()
    gsoil = skin_area[:ng] / c.soil_resistance_m2_k_w
    shell = skin_area[env] / c.cover_resistance_m2_k_w
    geom = p[tri[cover]]
    normals = np.cross(geom[:, 1] - geom[:, 0], geom[:, 2] - geom[:, 0])
    sky = (1 + np.abs(normals[:, 2]) / (2 * area[cover])) / 2
    sky = np.minimum(sky, 1)
    solar = f["surface_flux_w_m2"] * area
    crop = f["source_w_m3"] * volume
    input_w = float(solar.sum() + crop.sum())
    ref = c.outside_k
    # Solve temperature increments from the incoming reservoir temperature.
    rhs_core = np.r_[solar[ground] + gsoil * (c.soil_k - ref), np.zeros(len(shell)), crop[leaves]]
    diffusion = stiffness(p, tet, c.density_kg_m3 * c.cp_j_kg_k * c.diffusivity_m2_s)
    base = diffusion + diags(np.asarray(film.sum(axis=0)).ravel())
    network, unit, defect = ventilation(p, tet, volume, tri[aperture], area[aperture], c)
    out = np.maximum(unit, 0)
    inc = np.minimum(unit, 0)
    air = np.zeros(n)
    skin = np.zeros(ns)
    exterior = np.zeros_like(shell)
    radiant = 0.0
    for step in range(1, c.max_iterations + 1):
        mean = float(np.average(air[tet].mean(axis=1), weights=volume))
        scale = float(np.sign(mean) * np.sqrt(abs(mean)))
        # Reversing all flows transposes the conservative upwind operator.
        transport = network if scale >= 0 else network.T
        mix = base + c.cp_j_kg_k * abs(scale) * transport
        ir = skin_area * radiation_coefficient(skin + ref, ref + radiant, c)
        sky_g = skin_area[env] * sky * radiation_coefficient(exterior + ref, c.sky_k, c)
        surroundings = skin_area[env] * (1 - sky) * radiation_coefficient(exterior + ref, ref, c)
        h_out = skin_area[env] * c.outside_w_m2_k
        # Eliminate the outer cover temperature from the linearized system.
        den = shell + sky_g + surroundings + h_out
        outer_rhs = solar[cover] + sky_g * (c.sky_k - ref)
        sink = np.r_[gsoil, shell * (1 - shell / den), np.zeros(len(leaves))]
        rhs = rhs_core.copy()
        rhs[env] += shell * outer_rhs / den
        coupling = csr_matrix(-ir[:, None])
        matrix = bmat(
            [
                [mix, -film.T, None],
                [-film, diags(conv + ir + sink), coupling],
                [None, coupling.T, csr_matrix([[ir.sum()]])],
            ],
            format="csc",
        )
        load = np.r_[np.zeros(n), rhs, 0.0]
        x = spsolve(matrix, load)
        new_air, new_skin, new_rad = x[:n], x[n:-1], float(x[-1])
        new_ext = (outer_rhs + shell * new_skin[env]) / den
        change = max(
            float(np.max(np.abs(x - np.r_[air, skin, radiant]))),
            float(np.max(np.abs(new_ext - exterior))),
        )
        if not np.all(np.isfinite(x)) or min(x.min(), new_ext.min()) <= -ref:
            raise ValueError("invalid thermal iterate")
        # Audit the CURRENT iterate with its own unrelaxed coefficients.
        local = float(np.max(np.abs(matrix @ np.r_[air, skin, radiant] - load)))
        through = air[tri[aperture]].mean(axis=1)
        ventilation_w = float(c.cp_j_kg_k * abs(scale) * ((out if scale >= 0 else -inc) @ through))
        losses = {
            "soil_w": float(gsoil @ (skin[:ng] + ref - c.soil_k)),
            "outside_convection_w": float(h_out @ exterior),
            "sky_w": float(sky_g @ (exterior + ref - c.sky_k)),
            "surroundings_w": float(surroundings @ exterior),
            "ventilation_w": ventilation_w,
        }
        residual = input_w - sum(losses.values())
        limit = max(
            c.power_absolute_w, c.power_relative * (input_w + sum(map(abs, losses.values())))
        )
        mass = abs(scale) * max(abs(float(unit.sum())), defect)
        history.append(
            dict(
                iteration=float(step),
                change_k=change,
                solar_w=input_w,
                **losses,
                residual_w=residual,
                limit_w=limit,
                max_equation_w=local,
                mass_defect_kg_s=mass,
                exchange_kg_s=abs(scale) * float(out.sum()),
            )
        )
        if (
            change <= c.temperature_limit_k
            and max(abs(residual), local) <= limit
            and mass <= c.mass_limit_kg_s
        ):
            break
        air += c.relaxation * (new_air - air)
        skin += c.relaxation * (new_skin - skin)
        exterior += c.relaxation * (new_ext - exterior)
        radiant += c.relaxation * (new_rad - radiant)
    else:
        raise ValueError(f"thermal iteration failed: {history[-1]}")
    return {
        "air_node_k": air + ref,
        "air_k": air[tet].mean(axis=1) + ref,
        "inner_face_k": skin[:nf] + ref,
        "outer_cover_k": exterior + ref,
        "leaf_k": skin[nf:] + ref,
        "radiant_k": np.array([radiant + ref]),
        "face_index": faces,
        "cover_index": np.flatnonzero(cover),
        "leaf_index": leaves,
        "vent_index": np.flatnonzero(aperture),
        "outward_kg_s": scale * unit,
    }
