import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
import pytest
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.meshing.generators.gmsh_mesh import generate


@pytest.mark.parametrize("profile", ["coarse", "medium", "fine", "custom"])
def test_real_mesh(tmp_path, profile):
    case = GeometryCase.model_validate_json((ROOT / "cases/baseline/case.json").read_text())
    config = json.loads((ROOT / "configs/meshing/profiles.json").read_text())["profiles"][profile]
    data = generate(case, tmp_path, config)
    assert data["geometry"]["volume_m3"] == pytest.approx(case.structure.volume_m3)
    assert data["cell_count"] > 0
    if profile == "custom":
        assert {"roof", "endwalls"} <= set(data["refined_groups"])
    assert {
        "ground",
        "roof",
        "sidewalls",
        "endwalls",
        "air_domain",
        "canopy_row_1",
        "vent_side_1",
    } <= set(data["groups"])
    assert (tmp_path / "mesh.msh").is_file()
    assert (tmp_path / "geometry.brep").is_file()


def test_reproducible_groups(tmp_path):
    case = GeometryCase(
        case_id="simple",
        structure={"length_m": 8, "width_m": 4, "eave_height_m": 2, "ridge_height_m": 3},
    )
    cfg = json.loads((ROOT / "configs/meshing/profiles.json").read_text())["profiles"]["coarse"]
    a = generate(case, tmp_path / "a", cfg)
    b = generate(case, tmp_path / "b", cfg)
    assert a["groups"] == b["groups"]
    assert a["cell_count"] == b["cell_count"]
