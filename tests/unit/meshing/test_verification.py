"""Analytical tetrahedron fixtures verify topology, not physical simulation output."""

import json
from pathlib import Path

import meshio
import numpy as np
import pytest
from polyhouse.meshing.exporters.files import export_mesh
from polyhouse.meshing.quality.verification import verify_mesh

GROUPS = {
    "ground": {"dimension": 2, "physical_id": 1, "entities": [1]},
    "air_domain": {"dimension": 3, "physical_id": 2, "entities": [1]},
}
TOL = {"volume_relative": 1e-8, "min_volume_m3": 0.0}


def tetra_file(path: Path, change: str = "") -> Path:
    points = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    tetra = np.array([[0, 1, 2, 3]])
    triangles = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]])
    if change == "negative":
        tetra = tetra[:, [1, 0, 2, 3]]
    if change == "degenerate":
        points[3] = points[2]
    if change == "missing":
        triangles = triangles[:-1]
    if change == "duplicate":
        tetra = np.vstack([tetra, tetra])
    if change == "disconnected":
        points = np.vstack([points, points + [3, 0, 0]])
        tetra = np.vstack([tetra, tetra + 4])
        triangles = np.vstack([triangles, triangles + 4])
    tri_ids = np.full(len(triangles), 99 if change == "unknown" else 1)
    meshio.write(
        path,
        meshio.Mesh(
            points,
            [("triangle", triangles), ("tetra", tetra)],
            cell_data={
                "gmsh:physical": [tri_ids, np.full(len(tetra), 2)],
                "gmsh:geometrical": [
                    np.ones(len(triangles), dtype=int),
                    np.ones(len(tetra), dtype=int),
                ],
            },
            field_data={"ground": np.array([1, 2]), "air_domain": np.array([2, 3])},
        ),
        file_format="gmsh22",
    )
    return path


def test_analytical_tetrahedron(tmp_path):
    result = verify_mesh(tetra_file(tmp_path / "tet.msh"), 1 / 6, GROUPS, TOL)
    assert result["cell_count"] == 1
    assert result["node_count"] == 4
    assert result["volume_m3"] == pytest.approx(1 / 6)
    assert result["max_edge_ratio"] == pytest.approx(2**0.5)
    assert result["connected_components"] == 1
    assert result["max_aspect_ratio"] == pytest.approx(2**0.5)
    assert result["max_non_orthogonality_deg"] == pytest.approx(0)
    assert result["max_skewness"] == pytest.approx(0.5)
    with pytest.raises(ValueError, match="max_skewness"):
        verify_mesh(tmp_path / "tet.msh", 1 / 6, GROUPS, {**TOL, "max_skewness": 0.2})


@pytest.mark.parametrize(
    "change,match",
    [
        ("negative", "positive"),
        ("degenerate", "positive"),
        ("missing", "exterior"),
        ("duplicate", "duplicate"),
        ("disconnected", "connected"),
        ("unknown", "physical"),
    ],
)
def test_rejects_invalid_mesh(tmp_path, change, match):
    with pytest.raises(ValueError, match=match):
        verify_mesh(tetra_file(tmp_path / "bad.msh", change), 1 / 6, GROUPS, TOL)


def test_rejects_wrong_reference_volume(tmp_path):
    with pytest.raises(ValueError, match="volume"):
        verify_mesh(tetra_file(tmp_path / "tet.msh"), 1, GROUPS, TOL)


def test_export_reimport(tmp_path):
    source = tetra_file(tmp_path / "tet.msh")
    result = export_mesh(source, tmp_path / "mesh.vtu", GROUPS)
    assert Path(result["mesh"]).is_file()
    assert json.loads(Path(result["groups"]).read_text()) == GROUPS
    imported = verify_mesh(tmp_path / "mesh.vtu", 1 / 6, GROUPS, TOL)
    assert imported["cell_count"] == 1


def test_conformal_internal_interface(tmp_path):
    groups = {
        **GROUPS,
        "canopy_row_1": {"dimension": 3, "physical_id": 3, "entities": [2]},
        "canopy_row_1_interface": {"dimension": 2, "physical_id": 4, "entities": [2]},
    }
    points = [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
        [0.0, 0.0, -1.0],
    ]
    cells = [
        (
            "triangle",
            [
                [0, 1, 3],
                [0, 2, 3],
                [1, 2, 3],
                [0, 1, 4],
                [0, 2, 4],
                [1, 2, 4],
                [0, 1, 2],
            ],
        ),
        ("tetra", [[0, 1, 2, 3], [0, 2, 1, 4]]),
    ]
    mesh = meshio.Mesh(
        points,
        cells,
        cell_data={
            "gmsh:physical": [np.array([1] * 6 + [4]), np.array([2, 3])],
            "gmsh:geometrical": [np.ones(7, dtype=int), np.ones(2, dtype=int)],
        },
        field_data={
            name: np.array([g["physical_id"], g["dimension"]]) for name, g in groups.items()
        },
    )
    path = tmp_path / "conformal.msh"
    meshio.write(path, mesh, file_format="gmsh22")
    result = verify_mesh(path, 1 / 3, groups, TOL)
    assert result["cell_count"] == 2
    assert result["max_non_orthogonality_deg"] == pytest.approx(0)
    points[4][0] = 2
    mesh.points = np.array(points)
    meshio.write(path, mesh, file_format="gmsh22")
    assert verify_mesh(path, 1 / 3, groups, TOL)["max_non_orthogonality_deg"] == pytest.approx(45)
    mesh.cell_data["gmsh:physical"][0][-1] = 1
    meshio.write(path, mesh, file_format="gmsh22")
    with pytest.raises(ValueError, match="physical group"):
        verify_mesh(path, 1 / 3, groups, TOL)


def test_rejects_exterior_mislabeled_as_interface(tmp_path):
    groups = {
        "canopy_row_1_interface": GROUPS["ground"],
        "air_domain": GROUPS["air_domain"],
    }
    with pytest.raises(ValueError, match="interface"):
        verify_mesh(tetra_file(tmp_path / "tet.msh"), 1 / 6, groups, TOL)


def test_rejects_invalid_tolerances(tmp_path):
    with pytest.raises(ValueError, match="tolerance"):
        verify_mesh(
            tetra_file(tmp_path / "tet.msh"),
            1 / 6,
            GROUPS,
            {**TOL, "volume_relative": -1},
        )


def test_export_refuses_overwrite(tmp_path):
    source = tetra_file(tmp_path / "tet.msh")
    export_mesh(source, tmp_path / "mesh.vtu", GROUPS)
    with pytest.raises(FileExistsError):
        export_mesh(source, tmp_path / "mesh.vtu", GROUPS)
