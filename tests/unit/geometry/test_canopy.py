import gmsh
import pytest
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.geometry.generators.session import gmsh_session
from polyhouse.geometry.vents.layout import build_case_geometry

S = {"length_m": 12, "width_m": 6, "eave_height_m": 3, "ridge_height_m": 5}
ROWS = {
    "number_of_rows": 2,
    "row_width_m": 1,
    "row_length_m": 8,
    "row_spacing_m": 1,
    "canopy_height_m": 2,
    "stage": "mature",
    "x_m": 1,
    "y_m": 2,
}


def test_conformal_canopy():
    case = GeometryCase(case_id="rows", structure=S, canopy=ROWS)
    with gmsh_session():
        g = build_case_geometry(case)
        assert g["volume_m3"] == pytest.approx(288)
        assert set(g["volume_groups"]) == {"air_domain", "canopy_row_1", "canopy_row_2"}
        for name in ["canopy_row_1", "canopy_row_2"]:
            assert sum(
                gmsh.model.occ.getMass(3, t) for t in g["volume_groups"][name]
            ) == pytest.approx(16)
            assert g["groups"][name + "_interface"]
            for tag in g["groups"][name + "_interface"]:
                assert len(gmsh.model.getAdjacencies(2, tag)[0]) == 2


@pytest.mark.parametrize(
    "change",
    [{"row_spacing_m": -1}, {"number_of_rows": 0}, {"x_m": 5}, {"y_m": 10}, {"canopy_height_m": 5}],
)
def test_invalid_rows(change):
    rows = {**ROWS, **change}
    with pytest.raises(ValueError):
        GeometryCase(case_id="rows", structure=S, canopy=rows)
