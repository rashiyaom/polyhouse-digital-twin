import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "polyhouse.cli", *map(str, args)],
        env={**os.environ, "PYTHONPATH": str(ROOT / "engine/src")},
        capture_output=True,
        check=False,
        text=True,
    )


def test_cli_roundtrip(tmp_path):
    case = ROOT / "cases/baseline/case.json"
    assert cli("validate-case", "--case", case).returncode == 0
    result = cli("generate-mesh", "--case", case, "--profile", "coarse", "--artifacts", tmp_path)
    assert result.returncode == 0, result.stderr
    runs = list(tmp_path.glob("run_*"))
    assert len(runs) == 1
    run = runs[0]
    manifest = json.loads((run / "manifest.json").read_text())
    assert manifest["status"] == "completed"
    assert cli("validate-mesh", "--run", run).returncode == 0
    assert cli("inspect", "--run", run).returncode == 0
    assert (run / "mesh/mesh.vtu").is_file()
    assert (run / "inputs/case.json").read_bytes() == case.read_bytes()
    # An edited snapshot with unchanged total volume must not pass a later audit.
    document = json.loads(case.read_text())
    document["vents"][0]["opening_fraction"] = 0
    (run / "inputs/case.json").write_text(json.dumps(document))
    assert cli("validate-mesh", "--run", run).returncode != 0


def test_cli_invalid(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{}")
    result = cli("validate-case", "--case", p)
    assert result.returncode != 0
    assert "error" in result.stderr.lower()


def test_geometry_only_preview(tmp_path):
    result = cli(
        "generate-geometry",
        "--case",
        ROOT / "cases/baseline/case.json",
        "--artifacts",
        tmp_path,
        "--previews",
    )
    assert result.returncode == 0, result.stderr
    run = next(tmp_path.glob("run_*"))
    assert (run / "visualizations/geometry.png").stat().st_size > 0
    assert (run / "mesh/mesh.vtu").exists()
    assert not (run / "visualizations/mesh_quality.png").exists()
