"""Rendering checks using a single analytical tetrahedron, not a CFD prediction."""

import json
from pathlib import Path

import meshio
import numpy as np
from PIL import Image
from polyhouse.postprocessing.geometry_views import visualize


def test_headless_actual_mesh_figures(tmp_path: Path) -> None:
    points = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [0.0, 3.0, 0.0], [0.0, 0.0, 4.0]])
    cells = [
        ("triangle", np.array([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]])),
        ("tetra", np.array([[0, 1, 2, 3]])),
    ]
    mesh = meshio.Mesh(
        points,
        cells,
        cell_data={"gmsh:physical": [np.array([1, 1, 1, 1]), np.array([2])]},
    )
    mesh_path = tmp_path / "fixture.vtu"
    meshio.write(mesh_path, mesh)
    groups = {
        "ground": {"dimension": 2, "physical_id": 1, "entities": [1]},
        "air_domain": {"dimension": 3, "physical_id": 2, "entities": [1]},
    }
    outputs = visualize(mesh_path, tmp_path / "figures", groups)
    assert len(outputs) >= 3
    for output in outputs:
        with Image.open(output) as im:
            assert im.width >= 600 and im.height >= 400
            assert np.asarray(im).std() > 0
    data = np.loadtxt(tmp_path / "figures" / "mesh_quality.csv", delimiter=",", skiprows=1)
    assert np.isclose(data[0], 4.0)
    metadata = json.loads((tmp_path / "figures" / "figure_provenance.json").read_text())
    assert metadata["cell_count"] == 1
    assert metadata["source_mesh"] == str(mesh_path.resolve())


def test_refinement_comparison_requires_same_case(tmp_path: Path) -> None:
    import pytest
    from polyhouse.postprocessing.geometry_views import compare_profiles

    runs = []
    for profile in ("coarse", "medium", "fine"):
        run = tmp_path / profile
        run.mkdir()
        (run / "manifest.json").write_text(
            json.dumps(
                {
                    "profile": profile,
                    "status": "completed",
                    "kind": "mesh",
                    "inputs": {"case_sha256": profile, "mesh_config_sha256": "shared"},
                }
            )
        )
        runs.append(run)
    with pytest.raises(ValueError, match="same case"):
        compare_profiles(runs)
