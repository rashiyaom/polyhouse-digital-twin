"""Real OCC and Gmsh baseline meshing followed by independent reimport checks."""

import json
from pathlib import Path

import pytest
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.meshing.exporters.files import export_mesh
from polyhouse.meshing.generators.gmsh_mesh import generate
from polyhouse.meshing.quality.verification import verify_mesh

ROOT = Path(__file__).resolve().parents[2]


def test_real_baseline_mesh_roundtrip(tmp_path):
    case = GeometryCase.model_validate_json((ROOT / "cases/baseline/case.json").read_text())
    config = json.loads((ROOT / "configs/meshing/profiles.json").read_text())
    generated = generate(case, tmp_path, config["profiles"]["coarse"])
    original = verify_mesh(
        tmp_path / "mesh.msh", case.structure.volume_m3, generated["groups"], config["tolerances"]
    )
    assert original["volume_m3"] == pytest.approx(288, rel=1e-8)
    assert original["cell_count"] == generated["cell_count"]
    assert original["min_cell_volume_m3"] > 0
    assert original["boundary_face_counts"]["canopy_row_1_interface"] > 0
    export_mesh(tmp_path / "mesh.msh", tmp_path / "mesh.vtu", generated["groups"])
    imported = verify_mesh(
        tmp_path / "mesh.vtu", case.structure.volume_m3, generated["groups"], config["tolerances"]
    )
    assert imported == original
    from polyhouse.meshing.quality.verification import check_regions

    check_regions(case, original, config["tolerances"])
    original["areas_m2"]["vent_side_1"] = 1.6
    with pytest.raises(ValueError, match="vent_side_1"):
        check_regions(case, original, config["tolerances"])


@pytest.mark.parametrize("opening", [0.0, 1.0])
def test_rotated_partition(tmp_path, opening):
    data = json.loads((ROOT / "cases/baseline/case.json").read_text())
    data["azimuth_rad"] = 0.7
    for vent in data["vents"]:
        vent["opening_fraction"] = opening
    case = GeometryCase.model_validate(data)
    config = json.loads((ROOT / "configs/meshing/profiles.json").read_text())
    info = generate(case, tmp_path, config["profiles"]["coarse"])
    result = verify_mesh(tmp_path / "mesh.msh", 288, info["groups"], config["tolerances"])
    assert result["volumes_m3"] == pytest.approx(
        {"air_domain": 256, "canopy_row_1": 16, "canopy_row_2": 16}
    )
    name = "vent_side_1" if opening else "vent_side_1_closed"
    assert result["areas_m2"][name] == pytest.approx(3)
    assert result["areas_m2"]["sidewalls"] == pytest.approx(69)


def test_custom_refinement_and_failure_record(tmp_path):
    from polyhouse.storage.runs import run_case

    config = json.loads((ROOT / "configs/meshing/profiles.json").read_text())
    config["profiles"]["custom"]["refine_groups"] = ["unknown"]
    profile = tmp_path / "config.json"
    profile.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="unknown"):
        run_case(ROOT / "cases/baseline/case.json", profile, "custom", tmp_path, previews=False)
    manifest = json.loads((tmp_path / "run_000001/manifest.json").read_text())
    assert manifest["status"] == "failed"
