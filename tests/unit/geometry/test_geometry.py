import pytest
from polyhouse.core.models.geometry import Structure
from polyhouse.geometry.generators.gable import build_geometry
from polyhouse.geometry.generators.session import gmsh_session


@pytest.mark.parametrize(
    "key,value",
    [
        ("length_m", 0),
        ("width_m", -1),
        ("eave_height_m", float("nan")),
        ("ridge_height_m", 2),
        ("width_m", True),
        ("width_m", 1e308),
    ],
)
def test_invalid_structure(key, value):
    args = {"length_m": 12, "width_m": 6, "eave_height_m": 3, "ridge_height_m": 5}
    args[key] = value
    with pytest.raises(ValueError):
        Structure(**args)


def test_gable_volume_and_areas(tmp_path):
    import gmsh

    s = Structure(length_m=12, width_m=6, eave_height_m=3, ridge_height_m=5)
    assert s.volume_m3 == 288
    with gmsh_session():
        result = build_geometry(s)
        assert result["volume_m3"] == pytest.approx(288, rel=1e-10)
        assert result["areas_m2"]["ground"] == pytest.approx(72)
        assert result["areas_m2"]["sidewalls"] == pytest.approx(72)
        assert result["areas_m2"]["endwalls"] == pytest.approx(48)
        assert result["areas_m2"]["roof"] == pytest.approx(24 * 13**0.5)
        gmsh.write(str(tmp_path / "geometry.brep"))
    assert (tmp_path / "geometry.brep").stat().st_size > 0
