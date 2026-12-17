import pytest
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.geometry.generators.session import gmsh_session
from polyhouse.geometry.vents.layout import build_case_geometry

S = {"length_m": 12, "width_m": 6, "eave_height_m": 3, "ridge_height_m": 5}


def vent(**changes):
    return dict(
        vent_id="v1",
        parent_surface="side_left",
        vent_type="area_controlled",
        u_m=2,
        v_m=1,
        width_m=3,
        height_m=1,
        opening_fraction=0.5,
        **changes,
    )


@pytest.mark.parametrize("fraction", [0, 0.5, 1])
@pytest.mark.parametrize("surface", ["side_left", "side_right", "roof_left", "roof_right"])
def test_opening_area(fraction, surface):
    v = vent()
    v.update(opening_fraction=fraction, parent_surface=surface)
    case = GeometryCase(case_id="test", structure=S, vents=[v])
    with gmsh_session():
        result = build_case_geometry(case)
        assert result["volume_m3"] == pytest.approx(288)
        assert result["areas_m2"].get("vent_v1", 0) == pytest.approx(3 * fraction)
        assert result["areas_m2"].get("vent_v1_closed", 0) == pytest.approx(3 * (1 - fraction))


@pytest.mark.parametrize(
    "update",
    [
        {"u_m": 11},
        {"v_m": 3},
        {"width_m": -1},
        {"opening_fraction": 1.1},
        {"parent_surface": "unknown"},
    ],
)
def test_invalid_vent(update):
    v = vent()
    v.update(update)
    with pytest.raises(ValueError):
        GeometryCase(case_id="test", structure=S, vents=[v])


def test_overlap_and_duplicate():
    a = vent()
    b = vent()
    b["vent_id"] = "v2"
    with pytest.raises(ValueError, match="overlap"):
        GeometryCase(case_id="test", structure=S, vents=[a, b])
    with pytest.raises(ValueError, match="unique"):
        GeometryCase(case_id="test", structure=S, vents=[a, a])


def test_reserved_patch_names():
    with pytest.raises(ValueError, match="reserved"):
        GeometryCase(
            case_id="bad", structure=S, vents=[vent(), {**vent(), "vent_id": "v1_closed", "u_m": 6}]
        )
