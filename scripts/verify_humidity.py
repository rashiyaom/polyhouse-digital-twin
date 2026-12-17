"""Audit a pair of archived Phase 05 controls and plot matched spatial sections."""

import json
import math
import sys
from hashlib import sha256
from pathlib import Path
from typing import Any

import meshio
import numpy as np
from polyhouse.core.models.humidity import Humidity
from polyhouse.core.models.light import Light
from polyhouse.core.models.thermal import Thermal
from polyhouse.physics.humidity.psychrometrics import (
    EPSILON,
    dew_point_k,
    latent_heat,
    saturation_pa,
    slope_pa_k,
    specific_humidity,
    vapor_pa,
)
from polyhouse.postprocessing.humidity_views import render
from polyhouse.simulation.runner.humidity import validate_humidity
from polyhouse.storage.runs import load_case


def audit(run: Path) -> dict[str, Any]:
    """Rebuild all five water flows in kg/s. Raise if archive or local rate checks fail."""
    result = validate_humidity(run)
    inp = run / "inputs"
    cfg = Humidity.model_validate_json((inp / "humidity.json").read_bytes())
    t = Thermal.model_validate_json((inp / "thermal.json").read_bytes())
    light = Light.model_validate_json((inp / "solver_config.json").read_bytes())
    canopy = load_case(inp / "case.json").canopy
    if canopy is None:
        raise ValueError("Phase 05 controls require canopy rows")
    mesh = meshio.read(run / "mesh/mesh.vtu")
    with (
        np.load(inp / "thermal.npz") as dry,
        np.load(inp / "light.npz") as solar,
        np.load(inp / "airflow.npz") as wind,
        np.load(run / "fields/humidity.npz") as water,
    ):
        tri = mesh.cells_dict["triangle"][solar["triangle_index"]]
        face = water["face_index"]
        q = water["node_q_kg_kg"][tri].mean(axis=1)
        pressure = light.site.pressure_pa
        cover = np.isin(face, dry["cover_index"])
        delta = dry["inner_face_k"] - np.array(
            [dew_point_k(float(e)) for e in vapor_pa(q[face], pressure)]
        )
        sat = specific_humidity(saturation_pa(dry["inner_face_k"]), pressure)
        net = solar["area_m2"][face] * (q[face] - sat) * t.inside_w_m2_k / t.cp_j_kg_k
        cond = np.maximum(net, 0)
        evap = np.where(cover, 0, np.maximum(-net, 0) * cfg.soil_wet_fraction)
        if not np.array_equal(delta < 0, water["condensation_kg_s"] > 0):
            raise ValueError("dew point and deposition mask disagree")

        # Resistance form of Penman–Monteith, independent of the conductance code.
        leaf = water["leaf_index"]
        area = solar["volume_m3"][leaf] * light.crop.lai / canopy.canopy_height_m
        air = dry["air_k"][leaf]
        vpd = water["vpd_pa"][leaf]
        par = solar["par_w_m2"][leaf]
        available = solar["source_w_m3"][leaf] * canopy.canopy_height_m / light.crop.lai
        available -= (
            t.emissivity * t.sigma_w_m2_k4 * (dry["leaf_k"] ** 4 - dry["radiant_k"][0] ** 4)
        )
        speed = np.linalg.norm(wind["velocity_m_s"][leaf], axis=1)
        ra = cfg.leaf_boundary_s_m / np.sqrt(np.maximum(speed, cfg.speed_floor_m_s))
        lit = par > 0
        rs = (
            cfg.stomatal_min_s_m
            * (1 + cfg.par_half_w_m2 / par[lit])
            * (1 + vpd[lit] / cfg.vpd_half_pa)
        )
        heat = latent_heat(air[lit])
        slope = slope_pa_k(air[lit])
        gamma = t.cp_j_kg_k * pressure / (EPSILON * heat)
        numerator = slope * available[lit] + t.density_kg_m3 * t.cp_j_kg_k * vpd[lit] / ra[lit]
        crop = np.zeros_like(area)
        crop[lit] = (
            area[lit] * np.maximum(0, numerator) / (heat * (slope + gamma * (1 + rs / ra[lit])))
        )
        mass = dry["outward_kg_s"]
        inlet_q = float(specific_humidity(cfg.outdoor_rh * saturation_pa(t.outside_k), pressure))
        rates = {
            "inlet_kg_s": inlet_q * math.fsum(-mass[mass < 0]),
            "outlet_kg_s": math.fsum(np.maximum(mass, 0) * q[dry["vent_index"]]),
        }
        local = {}
        for key, calc in [
            ("evaporation_kg_s", evap),
            ("condensation_kg_s", cond),
            ("transpiration_kg_s", crop),
        ]:
            rates[key] = math.fsum(calc)
            local[key] = math.fsum(abs(water[key] - calc))
        surplus = math.fsum(
            (
                rates["inlet_kg_s"],
                rates["evaporation_kg_s"],
                rates["transpiration_kg_s"],
                -rates["condensation_kg_s"],
                -rates["outlet_kg_s"],
            )
        )
        discrepancy = max(abs(rates[k] - result["balance"][k]) for k in rates)
        if not max(abs(surplus), discrepancy, *local.values()) <= cfg.mass_limit_kg_s:
            raise ValueError("failed independent moisture audit")
        return {
            "run": run.name,
            "timestamp": result["timestamp"],
            "rh": result["rh"],
            "manifest_sha256": sha256((run / "manifest.json").read_bytes()).hexdigest(),
            "balance": result["balance"],
            "reconstructed": rates,
            "residual_kg_s": surplus,
            "local_absolute_error_sums": local,
            "max_rate_difference_kg_s": discrepancy,
            "solid_faces": len(face),
            "wet_cover_faces": int(np.sum(cover & (cond > 0))),
            "wet_cover_area_m2": math.fsum(solar["area_m2"][face[cover & (cond > 0)]]),
            "cover_condensation_kg_s": math.fsum(cond[cover]),
            "ground_condensation_kg_s": math.fsum(cond[~cover]),
            "min_cover_minus_dew_k": float(np.min(delta[cover])),
            "vpd_range_pa": [float(np.min(water["vpd_pa"])), float(np.max(water["vpd_pa"]))],
        }


if __name__ == "__main__":
    day, night = map(Path, sys.argv[1:])
    for name in ("mesh/mesh.vtu", "inputs/case.json"):
        if (day / name).read_bytes() != (night / name).read_bytes():
            raise ValueError("compare runs on the same mesh and case")
    reports = {"day": audit(day), "night": audit(night)}
    if not (
        reports["day"]["reconstructed"]["transpiration_kg_s"] > 0
        and reports["night"]["cover_condensation_kg_s"] > 0
        and reports["night"]["reconstructed"]["transpiration_kg_s"] == 0
    ):
        raise ValueError("expected a transpiring day and a condensing night")
    render(day, night)
    print(json.dumps(reports, indent=2, allow_nan=False))
