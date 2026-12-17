"""One-way steady vapor transport. See docs/mathematical_models/phase_05_humidity.md."""

import json
from pathlib import Path
from typing import Any

import meshio
import numpy as np
from numpy.typing import NDArray
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from polyhouse.canopy.transpiration.penman import transpiration
from polyhouse.core.models.humidity import Humidity
from polyhouse.core.models.light import Light
from polyhouse.core.models.thermal import Thermal
from polyhouse.physics.humidity.psychrometrics import (
    latent_heat,
    relative_humidity,
    saturation_pa,
    specific_humidity,
    vapor_pa,
)
from polyhouse.physics.humidity.surfaces import water_rates
from polyhouse.solvers.native.thermal import stiffness, ventilation
from polyhouse.storage.runs import load_case


def solve(run: Path, c: Humidity, history: list[dict[str, float]]) -> dict[str, NDArray[Any]]:
    """Solve q in kg/kg and log water rates in kg/s. Raise on invalid forcing or convergence."""
    inputs = run / "inputs"
    t = Thermal.model_validate_json((inputs / "thermal.json").read_bytes())
    light = Light.model_validate_json((inputs / "solver_config.json").read_bytes())
    g = load_case(inputs / "case.json")
    p = light.site.pressure_pa
    mesh = meshio.read(run / "mesh/mesh.vtu")
    tet = mesh.cells_dict["tetra"]
    with np.load(inputs / "light.npz", allow_pickle=False) as archive:
        f = dict(archive)
    with np.load(inputs / "thermal.npz", allow_pickle=False) as archive:
        h = dict(archive)
    with np.load(inputs / "airflow.npz", allow_pickle=False) as wind:
        if not np.allclose(wind["centers_m"], mesh.points[tet].mean(axis=1), rtol=0, atol=1e-10):
            raise ValueError("incompatible airflow cell ordering")
        speed = np.linalg.norm(wind["velocity_m_s"], axis=1)
    tri = mesh.cells_dict["triangle"][f["triangle_index"]]
    vol = f["volume_m3"]
    vents = h["vent_index"]
    mass = h["outward_kg_s"]
    outside = float(specific_humidity(c.outdoor_rh * saturation_pa(t.outside_k), p))
    op, unit, _ = ventilation(mesh.points, tet, vol, tri[vents], f["area_m2"][vents], t)
    excess = float(np.average(h["air_k"] - t.outside_k, weights=vol))
    scale = np.sign(excess) * np.sqrt(abs(excess))
    if not np.allclose(scale * unit, mass, atol=t.mass_limit_kg_s, rtol=0):
        raise ValueError("vent exchange differs from thermal solve")
    if not np.any(mass):
        raise ValueError("steady ventilated model needs nonzero air exchange")
    operator = stiffness(mesh.points, tet, t.density_kg_m3 * t.diffusivity_m2_s) + abs(scale) * (
        op if scale > 0 else op.T
    )
    n = len(mesh.points)
    inlet = (
        np.bincount(tri[vents].ravel(), weights=np.maximum(-mass, 0).repeat(3) / 3, minlength=n)
        * outside
    )
    faces = h["face_index"]
    ids = tri[faces]
    ground_id = json.loads((run / "mesh/groups.json").read_bytes())["ground"]["physical_id"]
    ground = (f["face_region"][faces] == ground_id).astype(float)
    qs = specific_humidity(saturation_pa(h["inner_face_k"]), p)
    transfer = f["area_m2"][faces] * t.inside_w_m2_k / t.cp_j_kg_k
    # P maps nodal q to the triangle mean. P.T returns the total face load to air.
    project = coo_matrix(
        (np.full(ids.size, 1 / 3), (np.arange(len(ids)).repeat(3), ids.ravel())),
        shape=(len(ids), n),
    ).tocsr()
    leaf = h["leaf_index"]
    area = vol[leaf] * (light.crop.lai / g.canopy.canopy_height_m if g.canopy else 0.0)
    if leaf.size and "par_w_m2" not in f:
        raise ValueError("canopy transpiration needs documented PAR input")
    par = f["par_w_m2"][leaf] if leaf.size else np.empty(0)
    net = f["source_w_m3"][leaf] * vol[leaf] / area - t.emissivity * t.sigma_w_m2_k4 * (
        h["leaf_k"] ** 4 - h["radiant_k"][0] ** 4
    )
    q = np.full(n, outside)
    for iteration in range(1, c.max_iterations + 1):
        cell = q[tet].mean(axis=1)
        crop = area * transpiration(h["air_k"][leaf], cell[leaf], p, par, net, speed[leaf], c, t)
        source = np.bincount(tet[leaf].ravel(), weights=crop.repeat(4) / 4, minlength=n)
        surface = project @ q
        evap, cond = water_rates(surface, qs, ground, transfer, c.soil_wet_fraction)
        rhs = inlet + source + project.T @ (evap - cond)
        residual = rhs - operator @ q
        outlet = float(np.maximum(mass, 0) @ q[tri[vents]].mean(axis=1))
        balance = float(inlet.sum() + crop.sum() + evap.sum() - cond.sum() - outlet)
        defect = float(np.max(abs(residual)))
        history.append(
            {
                "iteration": float(iteration),
                "inlet_kg_s": float(inlet.sum()),
                "outlet_kg_s": outlet,
                "evaporation_kg_s": float(evap.sum()),
                "transpiration_kg_s": float(crop.sum()),
                "condensation_kg_s": float(cond.sum()),
                "residual_kg_s": balance,
                "max_nodal_kg_s": defect,
            }
        )
        if max(abs(balance), defect) <= c.mass_limit_kg_s:
            break
        # Implicit active surface terms, explicit leaf response.
        slope = transfer * np.where(surface > qs, 1.0, ground * c.soil_wet_fraction)
        matrix = operator + project.T @ project.multiply(slope[:, None])
        q += c.relaxation * spsolve(matrix.tocsr(), residual)
    else:
        raise ValueError("moisture balance failed to converge")
    rh = relative_humidity(h["air_k"], cell, p)
    if np.any(rh > 1) or np.any(relative_humidity(h["air_node_k"], q, p) > 1):
        raise ValueError("supersaturated air requires a fog model")
    return {
        "node_q_kg_kg": q,
        "q_kg_kg": cell,
        "rh": rh,
        "vapor_pa": vapor_pa(cell, p),
        "vpd_pa": saturation_pa(h["air_k"]) - vapor_pa(cell, p),
        "leaf_index": leaf,
        "transpiration_kg_s": crop,
        "latent_leaf_w": crop * latent_heat(h["air_k"][leaf]),
        "face_index": faces,
        "evaporation_kg_s": evap,
        "condensation_kg_s": cond,
    }
