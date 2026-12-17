"""V0.3 controlled numerical verification. SI, no observed weather."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs/radiation/baseline.json"


def test_spa_reference() -> None:
    """Reda & Andreas SPA appendix A reference, apparent zenith and north azimuth."""
    from polyhouse.core.models.light import Site
    from polyhouse.physics.radiation.solar_position import position

    site = Site(
        latitude_deg=39.742476,
        longitude_deg=-105.1786,
        elevation_m=1830.14,
        pressure_pa=82000.0,
        temperature_k=284.15,
        delta_t_s=67.0,
    )
    sun = position(site, "2003-10-17T12:30:30-07:00", math.pi / 2)
    assert abs(math.degrees(sun["zenith_rad"]) - 50.111622) < 0.1
    assert abs(math.degrees(sun["azimuth_rad"]) - 194.340241) < 0.1
    x, y, z = sun["global_vector"]
    np.testing.assert_allclose(sun["local_vector"], [-y, x, z])
    assert np.linalg.norm(sun["local_vector"]) == pytest.approx(1)
    assert position(site, "2003-10-17T19:30:30Z", math.pi / 2) == sun
    with pytest.raises(ValueError):
        position(site, "2003-10-17T19:30:30", 0)


def test_sunrise_to_night() -> None:
    from polyhouse.core.models.light import Light
    from polyhouse.physics.radiation.solar_position import forcing

    c = Light.model_validate_json(CONFIG.read_bytes())
    results = [
        forcing(c, 0, f"2026-03-20T{h:02}:00:00+05:30") for h in (0, 6, 7, 9, 12, 16, 18, 19)
    ]
    assert [r["ghi_w_m2"] > 0 for r in results] == [
        False,
        False,
        True,
        True,
        True,
        True,
        True,
        False,
    ]
    assert results[3]["global_vector"][0] > 0 > results[5]["global_vector"][0]
    assert results[4]["ghi_w_m2"] > results[3]["ghi_w_m2"]
    for r in results:
        assert r["ghi_w_m2"] == pytest.approx(
            r["dhi_w_m2"] + r["dni_w_m2"] * max(0, r["local_vector"][2])
        )


def test_weather_consistency() -> None:
    from polyhouse.core.models.light import Light
    from polyhouse.physics.radiation.solar_position import forcing

    raw = json.loads(CONFIG.read_text())
    raw["weather"] = {
        "mode": "measured",
        "source": "unit-test inputs only",
        "ghi_w_m2": 200.0,
        "dhi_w_m2": 200.0,
        "dni_w_m2": 0.0,
        "uncertainty_w_m2": 1.0,
    }
    c = Light.model_validate(raw)
    assert forcing(c, 0)["ghi_w_m2"] == 200
    raw["weather"]["dni_w_m2"] = 600.0
    with pytest.raises(ValueError, match="closure"):
        forcing(Light.model_validate(raw), 0)
    raw["weather"]["dni_w_m2"] = -1.0
    with pytest.raises(ValueError):
        Light.model_validate(raw)
    raw["timestamp"] = "2026-03-20T01:00:00+05:30"
    raw["weather"]["dni_w_m2"] = 0.0
    with pytest.raises(ValueError, match="night"):
        forcing(Light.model_validate(raw), 0)


def test_optics_and_paths() -> None:
    from polyhouse.core.models.light import Layer, Light
    from polyhouse.physics.radiation.paths import Scene, path_length, transmission
    from polyhouse.storage.runs import load_case

    c = Light.model_validate_json(CONFIG.read_bytes())
    g = load_case(ROOT / "cases/baseline/case.json")
    scene = Scene(g, c)
    with pytest.raises(ValueError):
        Layer(tau=0.7, rho=0.2, alpha=0.2, b=0.0)
    glass = Layer(tau=0.8, rho=0.1, alpha=0.1, b=0.1)
    np.testing.assert_allclose(transmission(glass, np.array([1.0, 0.5, 0.0])), [0.8, 0.72, 0.0])
    # Ray from the floor intersects the opaque ridge strip, intact roof, open roof vent.
    p = np.array([[3.0, 4.0, 0.0], [2.0, 4.0, 0.0], [4.8, 6.0, 0.0]])
    hit = scene.hit(p, np.array([0.0, 0.0, 1.0]))
    t = scene.layers(hit)[0]
    assert t[0] == 0 and t[2] == 1
    assert t[1] == pytest.approx(0.75 * 0.85 * (1 - 0.05 * (math.sqrt(13) / 3 - 1)))
    # A nonzero angular modifier on the net must affect only covered roof.
    c.shade_layers["25"] = Layer(tau=0.75, rho=0.15, alpha=0.10, b=0.1)
    angled, absorbed, reflected = scene.layers(hit)
    np.testing.assert_allclose(angled, [0, t[1] * (1 - 0.1 * (math.sqrt(13) / 3 - 1)), 1])
    np.testing.assert_allclose(angled + sum(absorbed.values()) + reflected, 1)
    # Side aperture covers z=1..1.5 m. Above it is closed cladding.
    side = scene.hit(np.array([[1.0, 3.0, 1.25], [1.0, 3.0, 1.75]]), np.array([-1.0, 0.0, 0.0]))
    np.testing.assert_allclose(scene.layers(side)[0], [1.0, 0.85])
    box = (1.0, 2.0, 0.0, 1.0, 8.0, 2.0)
    np.testing.assert_allclose(
        path_length(
            np.array([[1.5, 3, 0], [0.0, 3, 0], [1.5, 3, 1]]), np.array([0.0, 0.0, 1.0]), box
        ),
        [2.0, 0.0, 1.0],
    )


def test_sky_and_canopy() -> None:
    from polyhouse.core.models.light import Layer, Light
    from polyhouse.physics.radiation.paths import Scene
    from polyhouse.solvers.native.shortwave import directions, sample
    from polyhouse.storage.runs import load_case

    g = load_case(ROOT / "cases/baseline/case.json")
    c = Light.model_validate_json(CONFIG.read_bytes())
    c.structure_x_m = None
    c.materials[c.cover] = Layer(tau=1.0, rho=0.0, alpha=0.0, b=0.0)
    c.shade_percent = 0
    sun = {"local_vector": [0.0, 0.0, 1.0], "dni_w_m2": 800.0, "dhi_w_m2": 100.0}
    src = directions(c, sun)
    assert len(src) == 1 + c.sampling.sky_rings * c.sampling.sky_sectors
    points = np.array([[1.5, 4.0, 2.0], [1.5, 4.0, 1.0], [1.5, 4.0, 0.0], [0.5, 4.0, 0.0]])
    fields = sample(Scene(g, c), src, points)
    np.testing.assert_allclose(fields["direct_w_m2"], 800 * np.exp([0.0, -0.75, -1.5, 0.0]))
    assert fields["diffuse_w_m2"][0] == pytest.approx(100.0)
    assert fields["total_w_m2"][0] == pytest.approx(900.0)
    assert fields["ppfd_umol_m2_s"][0] == pytest.approx(900 * 0.45 * 4.57)
    c.crop.stage = "seedling"
    c.crop.lai = 0.25
    assert sample(Scene(g, c), src, points)["direct_w_m2"][2] > fields["direct_w_m2"][2]
    for shade in [0, 25, 50, 75, 100]:
        c.shade_percent = shade
        assert sample(Scene(g, c), src, points)["direct_w_m2"][0] == pytest.approx(
            800 * (1 - shade / 100)
        )


def test_transparent_budget(tmp_path: Path) -> None:
    from polyhouse.core.models.light import Layer, Light
    from polyhouse.solvers.native.shortwave import solve
    from polyhouse.storage.runs import load_case, run_case

    g = load_case(ROOT / "cases/baseline/case.json")
    g.vents = []
    case = tmp_path / "sealed.json"
    case.write_text(g.model_dump_json())
    run = run_case(case, ROOT / "configs/meshing/profiles.json", "coarse", tmp_path, previews=False)
    c = Light.model_validate_json(CONFIG.read_bytes())
    c.structure_x_m = None
    c.materials[c.cover] = Layer(tau=1.0, rho=0.0, alpha=0.0, b=0.0)
    c.shade_percent = 0
    c.crop.lai = 0.0
    sun = {"local_vector": [0.0, 0.0, 1.0], "dni_w_m2": 800.0, "dhi_w_m2": 0.0}
    for tau, rho, alpha in [(1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.6, 0.25, 0.15)]:
        c.materials[c.cover] = Layer(tau=tau, rho=rho, alpha=alpha, b=0.0)
        fields, info = solve(run, g, c, sun)
        power = info["power_w"]
        assert power["incident"] == pytest.approx(72 * 800)
        assert power["ground"] == pytest.approx(72 * 800 * tau * 0.8)
        assert power["roof"] == pytest.approx(72 * 800 * alpha)
        assert power["reflected"] == pytest.approx(72 * 800 * rho)
        assert abs(power["residual"]) < c.sampling.balance_absolute_w
        np.testing.assert_allclose(fields["total_w_m2"], 800 * tau)
    c.materials[c.cover] = Layer(tau=1.0, rho=0.0, alpha=0.0, b=0.0)
    c.structure_x_m = [2.0, 3.0]
    fields, info = solve(run, g, c, sun)
    assert fields["crop_shadow"].mean() == pytest.approx(1 / 6)
    x = fields["plane_x_m"]
    expected_par = np.where((x >= 2) & (x < 3), 0.0, 800 * 0.45)
    np.testing.assert_array_equal(fields["crop_par_w_m2"], expected_par)
    sun["dni_w_m2"] = 0.0
    fields, info = solve(run, g, c, sun)
    assert all(v == 0 for v in info["power_w"].values())
    assert not fields["total_w_m2"].any()


def test_orientation_and_optical_limits() -> None:
    """Rotate the gable 90° beneath the same sun. Retain the ENU sun and move the shadow."""
    from polyhouse.core.models.light import Light
    from polyhouse.physics.radiation.paths import Scene
    from polyhouse.physics.radiation.solar_position import forcing
    from polyhouse.solvers.native.shortwave import directions, sample
    from polyhouse.storage.runs import load_case

    c = Light.model_validate_json(CONFIG.read_bytes())
    c.par_fraction = None
    c.photons_umol_per_j_par = None
    g = load_case(ROOT / "cases/baseline/case.json")
    a = forcing(c, 0.0)
    b = forcing(c, math.pi / 2)
    assert a["global_vector"] == b["global_vector"]
    p = np.array([[2.32, 6.0, 1.5], [1.85, 6.0, 1.5]])
    before = sample(Scene(g, c), directions(c, a), p)
    g.azimuth_rad = math.pi / 2
    after = sample(Scene(g, c), directions(c, b), p)
    np.testing.assert_array_equal(before["shadow"], [1, 0])
    np.testing.assert_array_equal(after["shadow"], [0, 1])
    assert "par_w_m2" not in before and "ppfd_umol_m2_s" not in before
    assert np.all(after["total_w_m2"] <= b["ghi_w_m2"])
    c.shade_percent = 100
    c.shade_placement = "all"
    g.vents = []
    assert not sample(Scene(g, c), directions(c, b), p)["total_w_m2"].any()
