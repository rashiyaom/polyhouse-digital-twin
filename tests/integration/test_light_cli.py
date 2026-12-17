"""CLI, SI field and integrity tests using real meshes and optical transfer."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest
from polyhouse.cli.__main__ import main

ROOT = Path(__file__).resolve().parents[2]


def test_light_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def call(*args: str) -> int:
        monkeypatch.setattr(sys, "argv", ["polyhouse", *args])
        return main()

    case = ROOT / "cases/baseline/case.json"
    cfg = json.loads((ROOT / "configs/radiation/baseline.json").read_text())
    cfg["sampling"].update(across=12, sky_rings=2, sky_sectors=4)
    path = tmp_path / "c.json"
    path.write_text(json.dumps(cfg))
    args = [
        "simulate-light",
        "--case",
        str(case),
        "--profile",
        "coarse",
        "--light-config",
        str(path),
        "--artifacts",
        str(tmp_path),
        "--no-previews",
    ]
    assert call(*args) == 0
    run = tmp_path / "run_000001"
    assert call("validate-light", "--run", str(run)) == 0
    assert call("visualize", "--run", str(run), "--field", "irradiance") == 0
    assert (run / "visualizations/light.png").stat().st_size > 0
    report = json.loads((run / "summary.json").read_text())
    assert report["fields"]["source_w_m3"]["units"] == "W/m^3"
    assert report["fields"]["surface_flux_w_m2"]["units"] == "W/m^2"
    w = report["power_w"]
    with np.load(run / "fields/light.npz") as f:
        assert f["volume_m3"].sum() == pytest.approx(288.0)
        assert f["source_w_m3"] @ f["volume_m3"] == pytest.approx(w["canopy"])
        assert w["canopy"] > 0
        assert f["surface_flux_w_m2"] @ f["area_m2"] == pytest.approx(
            w["incident"] - w["reflected"] - w["escaped"] - w["unresolved_reflection"] - w["canopy"]
        )
        assert np.all(f["source_w_m3"] >= 0)
        ground = f["ground_flux_w_m2"]
        assert not np.allclose(ground[ground > 0], ground.max())
    (run / "fields/light.npz").write_bytes(b"changed")
    assert call("validate-light", "--run", str(run)) == 1
    cfg["crop_plane_m"] = 12.0
    path.write_text(json.dumps(cfg))
    assert call(*args) == 1
    assert json.loads((tmp_path / "run_000002/manifest.json").read_text())["status"] == "failed"
