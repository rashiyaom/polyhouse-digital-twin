"""Analytic, numerical and conservation checks for the dry thermal milestone."""

import json
from itertools import permutations, product
from pathlib import Path

import numpy as np
import pytest
from polyhouse.core.models.thermal import Thermal
from polyhouse.physics.thermal.exchange import radiation_coefficient
from polyhouse.postprocessing.field_analysis.temperature import hotspots
from polyhouse.solvers.native.cavity import cavity
from polyhouse.solvers.native.thermal import stiffness, ventilation
from scipy.sparse.linalg import spsolve

CONFIG = Path(__file__).resolve().parents[2] / "configs/thermal"


def _cube(n: int) -> tuple[np.typing.NDArray[np.float64], np.typing.NDArray[np.int64]]:
    points = np.array(list(product(range(n + 1), repeat=3)), dtype=float) / n
    cells = []
    for base in product(range(n), repeat=3):
        for axes in permutations(range(3)):
            vertices = [np.array(base)]
            for axis in axes:
                vertices.append(vertices[-1] + np.eye(3, dtype=int)[axis])
            cells.append(np.ravel_multi_index(np.array(vertices).T, (n + 1,) * 3))
    return points, np.array(cells)


@pytest.mark.parametrize("one_dimensional", [True, False])
def test_conduction(one_dimensional: bool) -> None:
    """Linear x with insulated sides, or a manufactured affine solution on all six faces."""
    points, cells = _cube(4)
    operator = stiffness(points, cells, 2.0)
    x, y, z = points.T
    exact = 320 - 20 * x
    boundary = (x == 0) | (x == 1)
    if not one_dimensional:
        exact += 3 * y + 5 * z
        boundary |= (y == 0) | (y == 1) | (z == 0) | (z == 1)
    free = ~boundary
    result = exact.copy()
    result[free] = spsolve(operator[free][:, free], -operator[free][:, boundary] @ exact[boundary])
    np.testing.assert_allclose(result, exact, rtol=0, atol=1e-10)
    watts = operator @ result
    assert abs(watts.sum()) < 1e-10
    if one_dimensional:
        assert watts[x == 0].sum() == pytest.approx(40, abs=1e-10)


def test_harmonic_cube() -> None:
    """Compare the heated lid sine mode with the separated 3D Laplace solution in K."""
    errors = []
    k = np.sqrt(2) * np.pi
    for n in (4, 8, 16):
        points, cells = _cube(n)
        x, y, z = points.T
        exact = 10 * np.sin(np.pi * x) * np.sin(np.pi * y) * np.sinh(k * z) / np.sinh(k)
        free = np.all((points > 0) & (points < 1), axis=1)
        a = stiffness(points, cells, 2.0)
        solution = spsolve(a[free][:, free], -a[free][:, ~free] @ exact[~free])
        error = float(np.max(np.abs(solution - exact[free])))
        errors.append(error)
        # On this regular tetrahedralization the interior stencil is seven-point.
        # Its discrete vertical decay follows from the two horizontal cosines.
        kd = n * np.arccosh(3 - 2 * np.cos(np.pi / n))
        discrete = 10 * np.sin(np.pi * x) * np.sin(np.pi * y) * np.sinh(kd * z) / np.sinh(kd)
        np.testing.assert_allclose(solution, discrete[free], rtol=0, atol=1e-10)
    print("Maximum nodal errors (K)", errors)
    assert errors[2] < errors[1] < errors[0]


def test_cavity() -> None:
    """Mean dimensionless Nu and continuity, independent of greenhouse stack closure."""
    cfg = json.loads((CONFIG / "cavity.json").read_bytes())
    results = [cavity(n, cfg) for n in cfg["intervals"]]
    nu = [r["mean_nu"] for r in results]
    assert abs(nu[2] - nu[1]) < abs(nu[1] - nu[0])
    for value in (nu[-1], nu[-1] + (nu[-1] - nu[-2]) / 3):
        assert abs(value / cfg["reference_nu"] - 1) <= cfg["relative_limit"]
    assert all(r["max_divergence"] < cfg["iteration_limit"] for r in results)


def test_equal_stack_openings() -> None:
    """Equal 0.5 m² openings 2 m apart share the available buoyancy head equally."""
    c = Thermal.model_validate_json((CONFIG / "baseline.json").read_bytes())
    p = np.array([[0.0, 0, 0], [1.0, 0, 0], [0.0, 1, 0], [0.0, 0, 2], [1.0, 0, 2], [0.0, 1, 2]])
    tet = np.array([[0, 1, 2, 3], [1, 2, 3, 4], [2, 3, 4, 5]])
    op, flow, defect = ventilation(
        p, tet, np.ones(3) / 3, np.array([[0, 1, 2], [3, 4, 5]]), np.array([0.5, 0.5]), c
    )
    rate = (
        c.density_kg_m3 * c.discharge_coefficient * 0.5 * np.sqrt(2 * c.gravity_m_s2 / c.outside_k)
    )
    np.testing.assert_allclose(flow, [-rate, rate], rtol=0, atol=c.mass_limit_kg_s)
    assert defect < c.mass_limit_kg_s
    np.testing.assert_allclose(
        op @ np.ones(6), np.r_[np.full(3, rate / 3), np.zeros(3)], atol=c.mass_limit_kg_s
    )
    np.testing.assert_allclose(
        op.T @ np.ones(6), np.r_[np.zeros(3), np.full(3, rate / 3)], atol=c.mass_limit_kg_s
    )


def test_longwave_and_hotspot() -> None:
    """Check Stefan–Boltzmann signs in W/m² and deterministic K metrics with ties."""
    c = Thermal.model_validate_json((CONFIG / "baseline.json").read_bytes())
    t = np.array([270.0, 300.0, 320.0])
    np.testing.assert_allclose(
        radiation_coefficient(t, 300.0, c) * (t - 300.0),
        c.emissivity * c.sigma_w_m2_k4 * (t**4 - 300.0**4),
    )
    peak = hotspots(np.array([290.0, 310.0, 310.0]), np.array([2.0, 1.0, 1.0]), np.eye(3))
    assert peak["mean_k"] == 300 and peak["cell_index"] == 1 and peak["y_m"] == 1
    with pytest.raises(ValueError):
        hotspots(t, np.zeros(3), np.eye(3))
