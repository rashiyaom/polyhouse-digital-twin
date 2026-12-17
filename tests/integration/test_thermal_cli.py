"""Real mesh, zero-forcing equilibrium and immutable thermal archive checks."""

import json
import sys
from pathlib import Path

import pytest
from polyhouse.cli.__main__ import main

ROOT = Path(__file__).resolve().parents[2]


def test_dry_equilibrium(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No heating when every boundary is at 300 K and shortwave is zero."""

    def call(*args: str) -> int:
        monkeypatch.setattr(sys, "argv", ["polyhouse", *args])
        return main()

    light = json.loads((ROOT / "configs/radiation/baseline.json").read_bytes())
    light["timestamp"] = "2026-03-20T00:00:00+05:30"
    path = tmp_path / "night.json"
    path.write_text(json.dumps(light))
    assert (
        call(
            "simulate-light",
            "--case",
            str(ROOT / "cases/baseline/case.json"),
            "--profile",
            "coarse",
            "--light-config",
            str(path),
            "--artifacts",
            str(tmp_path),
            "--no-previews",
        )
        == 0
    )
    cfg = json.loads((ROOT / "configs/thermal/baseline.json").read_bytes())
    cfg.update(outside_k=300.0, sky_k=300.0, soil_k=300.0)
    config = tmp_path / "thermal.json"
    config.write_text(json.dumps(cfg))
    args = (
        "simulate-thermal",
        "--light-run",
        "run_000001",
        "--config",
        str(config),
        "--artifacts",
        str(tmp_path),
    )
    assert call(*args) == 0
    run = tmp_path / "run_000002"
    assert call("validate-thermal", "--run", str(run)) == 0
    result = json.loads((run / "summary.json").read_bytes())
    assert result["hotspot"]["max_k"] == result["hotspot"]["min_k"] == 300.0
    assert result["balance"]["exchange_kg_s"] == result["balance"]["residual_w"] == 0
    (run / "fields/thermal.npz").write_bytes(b"changed")
    assert call("validate-thermal", "--run", str(run)) == 1
    cfg.update(max_iterations=1, sky_k=280.0)
    config.write_text(json.dumps(cfg))
    assert call(*args) == 1
    assert (tmp_path / "run_000003/diagnostics/energy_balance.csv").is_file()
    assert json.loads((tmp_path / "run_000003/manifest.json").read_bytes())["status"] == "failed"
