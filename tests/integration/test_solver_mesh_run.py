"""Isolated native import provenance and CLI integration checks."""

import json
import os
from pathlib import Path

import pytest
from polyhouse.storage.runs import run_case

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(
    not os.environ.get("POLYHOUSE_OPENFOAM"), reason="native OpenFOAM launcher required"
)
def test_mesh_import_run_is_isolated(tmp_path: Path) -> None:
    from polyhouse.simulation.runner.mesh_import import check_solver_mesh
    from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter

    source = run_case(
        ROOT / "cases/baseline/case.json",
        ROOT / "configs/meshing/profiles.json",
        "coarse",
        tmp_path,
        previews=False,
    )
    before = (source / "manifest.json").read_bytes()
    adapter = OpenFOAMAdapter(Path(os.environ["POLYHOUSE_OPENFOAM"]), 120.0)
    checked = check_solver_mesh(source, adapter, ROOT / "configs/solvers/openfoam.json", tmp_path)
    assert checked != source
    assert (source / "manifest.json").read_bytes() == before
    manifest = json.loads((checked / "manifest.json").read_text())
    assert manifest["status"] == "completed"
    assert manifest["kind"] == "mesh"
    assert (checked / "solver_workspace/constant/polyMesh/owner").exists()
    assert (
        json.loads((checked / "diagnostics/solver_mesh.json").read_text())["native_mesh_check"]
        == "passed"
    )
