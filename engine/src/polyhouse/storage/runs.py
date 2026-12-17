"""Isolated geometry/mesh runs with exact input snapshots and honest failure records."""

import json
import platform
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from typing import Any

from polyhouse.core.models.contracts import validate_document
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.meshing.exporters.files import export_mesh
from polyhouse.meshing.generators.gmsh_mesh import generate
from polyhouse.meshing.quality.verification import check_regions, verify_mesh


def write_json(path: Path, data: Any) -> None:
    """Write finite JSON metadata atomically; filesystem errors propagate."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def load_case(path: Path) -> GeometryCase:
    """Validate a geometry case against its schema and geometric rules; SI units."""
    return _parse_case(path.read_bytes())


def _parse_case(raw: bytes) -> GeometryCase:
    document = json.loads(raw)
    validate_document(document, "case")
    return GeometryCase.model_validate(document)


def create_run(root: Path) -> Path:
    """Atomically reserve a run_XXXXXX directory; never overwrite a prior run."""
    root.mkdir(parents=True, exist_ok=True)
    i = 1
    while True:
        path = root / f"run_{i:06d}"
        try:
            path.mkdir()
            return path
        except FileExistsError:
            i += 1


def run_case(
    case_path: Path,
    config_path: Path,
    profile: str,
    artifacts: Path,
    *,
    geometry_only: bool = False,
    previews: bool = True,
) -> Path:
    """Execute SI geometry/meshing, preserving failure evidence and input bytes."""
    raw_case = case_path.read_bytes()
    raw_config = config_path.read_bytes()
    case = _parse_case(raw_case)
    settings = json.loads(raw_config)
    json.dumps(settings, allow_nan=False)
    limits = settings["tolerances"]
    for key in (
        "area_relative",
        "volume_relative",
        "min_volume_m3",
        "max_non_orthogonality_deg",
        "max_skewness",
        "max_aspect_ratio",
    ):
        if type(limits[key]) not in (float, int) or limits[key] < 0:
            raise ValueError(f"invalid mesh tolerance {key}")
    config = settings["profiles"][profile]
    run = create_run(artifacts)
    for name in ["inputs", "mesh", "diagnostics", "visualizations", "logs"]:
        (run / name).mkdir()
    (run / "inputs/case.json").write_bytes(raw_case)
    (run / "inputs/mesh_config.json").write_bytes(raw_config)
    write_json(run / "inputs/selected_profile.json", {"profile": profile, "settings": config})
    manifest: dict[str, Any] = {
        "profile": profile,
        "kind": "geometry" if geometry_only else "mesh",
        "schema_version": "1.0.0-geometry",
        "run_id": run.name,
        "case_id": case.case_id,
        "status": "initialized",
        "created_at_utc": datetime.now(UTC).isoformat(),
        "inputs": {
            "case_path": "inputs/case.json",
            "case_sha256": sha256(raw_case).hexdigest(),
            "mesh_config_sha256": sha256(raw_config).hexdigest(),
            "mesh_config_path": "inputs/mesh_config.json",
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "dependencies": {
                n: version(n)
                for n in [
                    "gmsh",
                    "numpy",
                    "pydantic",
                    "meshio",
                    "pyvista",
                    "matplotlib",
                    "jsonschema",
                ]
            },
        },
    }
    validate_document(manifest, "run_manifest")
    write_json(run / "manifest.json", manifest)
    try:
        generated = generate(case, run / "mesh", config, volume_mesh=not geometry_only)
        geometry = generated["geometry"]
        relative = abs(geometry["volume_m3"] - case.structure.volume_m3) / case.structure.volume_m3
        if relative > settings["tolerances"]["volume_relative"]:
            raise ValueError("CAD volume differs from analytical gable volume")
        check_regions(case, geometry, limits)
        report = {
            "status": "passed",
            "geometry_volume_m3": geometry["volume_m3"],
            "analytical_volume_m3": case.structure.volume_m3,
            "geometry_relative_volume_error": relative,
            "mesh_verified": False,
        }
        export_mesh(run / "mesh/mesh.msh", run / "mesh/mesh.vtu", generated["groups"])
        if not geometry_only:
            metrics = verify_mesh(
                run / "mesh/mesh.msh",
                case.structure.volume_m3,
                generated["groups"],
                settings["tolerances"],
            )
            imported = verify_mesh(
                run / "mesh/mesh.vtu",
                case.structure.volume_m3,
                generated["groups"],
                settings["tolerances"],
            )
            check_regions(case, metrics, limits)
            if metrics != imported:
                raise ValueError("export/reimport mesh metrics mismatch")
            write_json(run / "diagnostics/quality.json", metrics)
            metadata = {
                "schema_version": "1.0.0-geometry",
                "mesh_id": run.name + "_mesh",
                "case_id": case.case_id,
                "units": "m",
                "coordinate_frame": "cartesian_3d_right_handed_z_up",
                "topology": {
                    "node_count": metrics["node_count"],
                    "cell_count": metrics["cell_count"],
                    "cell_types": ["tetra"],
                },
                "boundaries": generated["boundaries"],
                "groups": generated["groups"],
                "quality_metrics": {k: v for k, v in metrics.items() if not k.endswith("_values")},
            }
            validate_document(metadata, "mesh")
            write_json(run / "mesh/metadata.json", metadata)
            report.update(mesh_verified=True, export_reimport_verified=True)
        if previews:
            from polyhouse.postprocessing.geometry_views import visualize

            visualize(
                run / "mesh/mesh.msh",
                run / "visualizations",
                generated["groups"],
                geometry_only=geometry_only,
            )
        write_json(run / "diagnostics/validation.json", report)
        manifest["mesh_sha256"] = sha256((run / "mesh/mesh.msh").read_bytes()).hexdigest()
        manifest["status"] = "completed"
        (run / "logs/execution.log").write_text(
            f"Completed {'geometry' if geometry_only else 'mesh'} generation; profile={profile}\n"
        )
    except Exception as exc:
        manifest.update(status="failed", error=str(exc))
        (run / "logs/execution.log").write_text(f"{type(exc).__name__}: {exc}\n")
        write_json(run / "diagnostics/validation.json", {"status": "failed", "error": str(exc)})
        raise
    finally:
        validate_document(manifest, "run_manifest")
        write_json(run / "manifest.json", manifest)
    return run


def validate_run(run: Path) -> dict[str, Any]:
    """Recompute mesh checks from immutable SI inputs. Reject changed files or failed runs."""
    manifest = json.loads((run / "manifest.json").read_text())
    validate_document(manifest, "run_manifest")
    if manifest["status"] != "completed" or manifest.get("kind") != "mesh":
        raise ValueError("a completed volume mesh run is required")
    for name in ("case", "mesh_config"):
        data = (run / "inputs" / f"{name}.json").read_bytes()
        if sha256(data).hexdigest() != manifest["inputs"][name + "_sha256"]:
            raise ValueError(f"changed input snapshot: {name}")
    case = load_case(run / "inputs/case.json")
    limits = json.loads((run / "inputs/mesh_config.json").read_text())["tolerances"]
    mesh = run / "mesh"
    metadata = json.loads((mesh / "metadata.json").read_text())
    validate_document(metadata, "mesh")
    groups = json.loads((mesh / "groups.json").read_text())
    if metadata["groups"] != groups or metadata["case_id"] != case.case_id:
        raise ValueError("inconsistent mesh metadata")
    if sha256((mesh / "mesh.msh").read_bytes()).hexdigest() != manifest["mesh_sha256"]:
        raise ValueError("native mesh differs from completed run")
    metrics = verify_mesh(mesh / "mesh.msh", case.structure.volume_m3, groups, limits)
    check_regions(case, metrics, limits)
    if metrics != verify_mesh(mesh / "mesh.vtu", case.structure.volume_m3, groups, limits):
        raise ValueError("export differs from native mesh")
    return metrics
