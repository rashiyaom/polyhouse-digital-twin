import math

import numpy as np
import pytest
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.geometry.generators.session import gmsh_session
from polyhouse.geometry.orientation.transform import to_global, to_local
from polyhouse.geometry.vents.layout import build_case_geometry


@pytest.mark.parametrize("angle", [0, 90, 180, 270, 37.5])
def test_rotation(angle):
    a = math.radians(angle)
    p = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    q = to_global(p, a)
    np.testing.assert_allclose(to_local(q, a), p, rtol=0, atol=1e-12)
    np.testing.assert_allclose(
        to_global(np.array([[0.0, 1.0, 0.0]]), a),
        [[math.sin(a), math.cos(a), 0]],
        rtol=0,
        atol=1e-12,
    )
    case = GeometryCase(
        case_id="rotate",
        structure={"length_m": 12, "width_m": 6, "eave_height_m": 3, "ridge_height_m": 5},
        azimuth_rad=a,
    )
    with gmsh_session():
        assert build_case_geometry(case)["volume_m3"] == pytest.approx(288, rel=1e-10)
