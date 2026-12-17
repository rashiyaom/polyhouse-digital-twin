"""OpenCFD plane Poiseuille benchmark. Run this module from the repository root."""

import json
import os
import platform
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Any

import numpy as np

from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.core.models.contracts import validate_document
from polyhouse.simulation.runner.airflow import evidence_hashes
from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter, foam_header, read_boundary
from polyhouse.solvers.adapters.openfoam_airflow import flow_report, prepare_airflow
from polyhouse.solvers.adapters.openfoam_fields import read_internal, read_residuals
from polyhouse.storage.runs import create_run, write_json


def channel(root: Path, launcher: Path | None) -> dict[str, Any]:
    """Compare steady plane-channel velocity (m/s) to Poiseuille flow. Preserve failures."""
    raw = Path("cases/benchmarks/airflow/channel.json").read_bytes()
    case = json.loads(raw)
    validate_document(case, "case")
    config = Path("configs/solvers/airflow_channel.json").read_bytes()
    cfg = AirflowSettings.model_validate_json(config)
    run = create_run(root)
    w = run / "solver_workspace"
    logs = run / "logs"
    for folder in (
        "mesh",
        "inputs",
        "diagnostics",
        "logs",
        "fields",
        "visualizations",
        "solver_workspace/system",
        "solver_workspace/constant",
    ):
        (run / folder).mkdir(parents=True)
    (run / "inputs/case.json").write_bytes(raw)
    (run / "inputs/solver_config.json").write_bytes(config)
    adapter = OpenFOAMAdapter(launcher, cfg.timeout_s)
    m = {
        "schema_version": "1.0.0-airflow",
        "run_id": run.name,
        "case_id": case["case_id"],
        "kind": "airflow",
        "profile": "channel",
        "status": "running",
        "created_at_utc": datetime.now(UTC).isoformat(),
        "solver": adapter.name,
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "inputs": {
            "case_sha256": sha256(raw).hexdigest(),
            "mesh_config_sha256": sha256(raw).hexdigest(),
            "solver_config_sha256": sha256(config).hexdigest(),
        },
    }
    validate_document(m, "run_manifest")
    write_json(run / "manifest.json", m)
    try:
        adapter.probe(w, logs / "version.log")
        x, y, z = case["length_m"], case["span_m"], case["height_m"]
        nx, ny, nz = case["nx"], case["ny"], case["nz"]
        (w / "system/controlDict").write_text(
            foam_header("controlDict")
            + "application simpleFoam; startFrom startTime; startTime 0; stopAt endTime; endTime 1; deltaT 1; writeControl timeStep; writeInterval 1; writeFormat ascii; writePrecision 16;"
        )
        # Orthonormal right-handed basis. Every global momentum component now
        # has a finite reference signal for the normalized residual test.
        axes = np.asarray(case["basis"], dtype=float)
        if not np.allclose(axes @ axes.T, np.eye(3), rtol=0, atol=8 * np.finfo(float).eps):
            raise ValueError("channel basis must be orthonormal")
        if np.linalg.det(axes) <= 0:
            raise ValueError("channel basis must be right handed")
        corners = (
            np.asarray(
                [
                    [0, 0, 0],
                    [x, 0, 0],
                    [x, y, 0],
                    [0, y, 0],
                    [0, 0, z],
                    [x, 0, z],
                    [x, y, z],
                    [0, y, z],
                ]
            )
            @ axes
        )
        vertices = " ".join("(" + " ".join(f"{v:.17g}" for v in pt) + ")" for pt in corners)
        (w / "system/blockMeshDict").write_text(
            foam_header("blockMeshDict")
            + f"""
scale 1;
vertices ({vertices});
blocks (hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1));
boundary (
vent_left {{ type patch; faces ((0 4 7 3)); }}
vent_right {{ type patch; faces ((1 2 6 5)); }}
plates {{ type wall; faces ((0 3 2 1)(4 5 6 7)); }}
span {{ type symmetry; faces ((0 1 5 4)(3 7 6 2)); }}
);
"""
        )
        adapter.command("blockMesh", [], w, logs / "blockMesh.log")
        patches = prepare_airflow(w, cfg, channel=True)
        adapter.command("checkMesh", ["-allTopology", "-allGeometry"], w, logs / "checkMesh.log")
        if "Mesh OK." not in (logs / "checkMesh.log").read_text():
            raise ValueError("channel mesh failed native checks")
        boundary = read_boundary(w / "constant/polyMesh/boundary")
        metadata = {
            "schema_version": "0.1.0-provisional",
            "mesh_id": run.name + "_mesh",
            "case_id": case["case_id"],
            "units": "m",
            "coordinate_frame": "cartesian_3d_right_handed_z_up",
            "format": "openfoam_polymesh",
            "artifact_path": "solver_workspace/constant/polyMesh",
            "topology": {
                "cell_count": nx * ny * nz,
                "node_count": (ny + 1) * (nx + 1) * (nz + 1),
                "cell_types": ["hexahedron"],
            },
            "boundaries": [
                {"boundary_id": k, "patch_role": v[0], "face_count": v[1]}
                for k, v in boundary.items()
            ],
        }
        validate_document(metadata, "mesh")
        write_json(run / "mesh/metadata.json", metadata)
        process = adapter.command("simpleFoam", [], w, logs / "simpleFoam.log")
        adapter.command(
            "postProcess", ["-func", "writeCellCentres", "-latestTime"], w, logs / "centres.log"
        )
        final = w / str(cfg.max_iterations)
        centers = read_internal(final / "C", nx * ny * nz, 3, [0, 1, 0, 0, 0, 0, 0])
        u = read_internal(final / "U", nx * ny * nz, 3, [0, 1, -1, 0, 0, 0, 0])
        p = cfg.density_kg_m3 * read_internal(final / "p", nx * ny * nz, 1, [0, 2, -2, 0, 0, 0, 0])
        drop = cfg.vent_pressures_pa["vent_left"] - cfg.vent_pressures_pa["vent_right"]
        h = centers @ axes[2]
        ref = drop * h * (z - h) / (2 * cfg.dynamic_viscosity_pa_s * x)
        error = float(np.linalg.norm(u - ref[:, None] * axes[0]) / np.linalg.norm(ref))
        np.savez_compressed(
            run / "fields/airflow.npz",
            velocity_m_s=u,
            pressure_gauge_pa=p,
            centers_m=centers,
            reference_m_s=ref,
        )
        expected = drop * y * z**3 / (12 * cfg.dynamic_viscosity_pa_s * x)
        report = flow_report(
            w,
            run,
            cfg,
            patches,
            read_residuals(logs / "simpleFoam.log"),
            ["Ux", "Uy", "Uz", "p"],
            x * y * z,
            process.runtime_s,
            {
                "relative_l2": error,
                "expected_m3_s": expected,
                "mean_speed_m_s": float(np.mean(np.linalg.norm(u, axis=1))),
            },
        )
        report["checks"]["profile"] = error <= case["max_relative_l2"]
        report["converged"] = all(report["checks"].values())
        report["pressure_definition"] = "static gauge Pa"
        write_json(run / "diagnostics/airflow.json", report)
        fields = {
            key: {
                "units": unit,
                "location": "cell_center",
                "artifact_path": "fields/airflow.npz",
                "array": array,
            }
            for key, unit, array in [
                ("velocity", "m/s", "velocity_m_s"),
                ("pressure", "Pa", "pressure_gauge_pa"),
            ]
        }
        summary = {
            "schema_version": m["schema_version"],
            "case_id": m["case_id"],
            "run_id": run.name,
            "fields": fields,
            "diagnostics": report,
            "timestamp_utc": datetime.now(UTC).isoformat(),
        }
        validate_document(summary, "results")
        write_json(run / "summary.json", summary)
        m["sha256"] = evidence_hashes(run, channel=True)
        m["status"] = "converged" if report["converged"] else "not_converged"
        print(run)
        return report
    except (Exception, KeyboardInterrupt) as exc:
        m.update(
            status="cancelled" if isinstance(exc, KeyboardInterrupt) else "failed", error=str(exc)
        )
        raise
    finally:
        validate_document(m, "run_manifest")
        write_json(run / "manifest.json", m)
        write_json(run / "diagnostics/validation.json", {"status": m["status"]})


if __name__ == "__main__":
    launcher = os.getenv("POLYHOUSE_OPENFOAM")
    result = channel(Path("artifacts/runs"), Path(launcher) if launcher else None)
    print(result["metrics"], result["checks"])
    raise SystemExit(0 if result["converged"] else 2)
