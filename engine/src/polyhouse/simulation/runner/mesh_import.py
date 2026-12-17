"""Solver-independent, isolated mesh handoff through the public adapter contract."""

import json
import shutil
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from polyhouse.core.models.contracts import validate_document
from polyhouse.solvers.base import MeshAdapter
from polyhouse.storage.runs import create_run, validate_run, write_json


def check_solver_mesh(source: Path, adapter: MeshAdapter, config: Path, root: Path) -> Path:
    """Check a verified geometry mesh in a new run, preserving SI inputs and failures.

    Remains a geometry-contract mesh run; no computed flow fields or convergence
    are claimed. Raises validation, filesystem or adapter errors after recording
    failed native execution. KeyboardInterrupt is recorded and then propagated.
    """
    validate_run(source)
    settings = config.read_bytes()
    json.dumps(json.loads(settings), allow_nan=False)
    run = create_run(root)
    for directory in ("inputs", "mesh", "diagnostics"):
        shutil.copytree(source / directory, run / directory)
    for directory in ("logs", "visualizations"):
        (run / directory).mkdir()
    (run / "inputs/solver_config.json").write_bytes(settings)
    (run / "inputs/source_manifest.json").write_bytes((source / "manifest.json").read_bytes())
    manifest = json.loads((source / "manifest.json").read_text())
    manifest.update(
        run_id=run.name,
        status="initialized",
        created_at_utc=datetime.now(UTC).isoformat(),
        source_mesh_run=source.name,
        purpose="native_solver_mesh_check_only",
    )
    manifest["inputs"].update(
        solver_config_path="inputs/solver_config.json",
        solver_config_sha256=sha256(settings).hexdigest(),
    )
    validate_document(manifest, "run_manifest")
    write_json(run / "manifest.json", manifest)
    try:
        report = adapter.import_mesh(run / "mesh/mesh.msh", run / "solver_workspace", run / "logs")
        write_json(run / "diagnostics/solver_mesh.json", report)
        manifest["status"] = "completed"
    except (Exception, KeyboardInterrupt) as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        write_json(run / "diagnostics/solver_mesh.json", {"status": "failed", "error": str(exc)})
        raise
    finally:
        manifest["completed_at_utc"] = datetime.now(UTC).isoformat()
        validate_document(manifest, "run_manifest")
        write_json(run / "manifest.json", manifest)
    return run
