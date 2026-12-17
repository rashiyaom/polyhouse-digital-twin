"""Real Gmsh interchange checks; these do not establish native CFD compatibility."""

import json
import os
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path

import meshio
import numpy as np
import pytest
from polyhouse.core.models.geometry import GeometryCase
from polyhouse.meshing.generators.gmsh_mesh import generate

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def coarse_mesh(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Generate the actual canopy-containing baseline once for interchange tests."""
    directory = tmp_path_factory.mktemp("gmsh22_baseline")
    case = GeometryCase.model_validate_json((ROOT / "cases/baseline/case.json").read_text())
    profiles = json.loads((ROOT / "configs/meshing/profiles.json").read_text())["profiles"]
    generate(case, directory, profiles["coarse"])
    return directory / "mesh.msh"


def test_gmsh22_preserves_cells_groups_and_internal_interfaces(
    coarse_mesh: Path, tmp_path: Path
) -> None:
    from polyhouse.solvers.adapters.openfoam_mesh import export_gmsh22

    before = sha256(coarse_mesh.read_bytes()).hexdigest()
    destination = tmp_path / "solver_mesh.msh"
    export_gmsh22(coarse_mesh, destination)
    assert sha256(coarse_mesh.read_bytes()).hexdigest() == before
    assert destination.read_text().splitlines()[:3] == [
        "$MeshFormat",
        "2.2 0 8",
        "$EndMeshFormat",
    ]
    original = meshio.read(coarse_mesh)
    converted = meshio.read(destination)
    np.testing.assert_array_equal(converted.points, original.points)
    assert converted.field_data.keys() == original.field_data.keys()
    for name in original.field_data:
        np.testing.assert_array_equal(converted.field_data[name], original.field_data[name])
    assert set(converted.cells_dict) == {"triangle", "tetra"}
    for kind in original.cells_dict:
        np.testing.assert_array_equal(converted.cells_dict[kind], original.cells_dict[kind])
        for tag in ("gmsh:physical", "gmsh:geometrical"):
            np.testing.assert_array_equal(
                converted.cell_data_dict[tag][kind], original.cell_data_dict[tag][kind]
            )

    faces = Counter(
        tuple(sorted(face))
        for cell in converted.cells_dict["tetra"]
        for face in combinations(cell, 3)
    )
    surface_tags = converted.cell_data_dict["gmsh:physical"]["triangle"]
    for name in ("canopy_row_1_interface", "canopy_row_2_interface"):
        tag, dimension = converted.field_data[name]
        assert dimension == 2
        triangles = converted.cells_dict["triangle"][surface_tags == tag]
        assert len(triangles) > 0
        assert all(faces[tuple(sorted(face))] == 2 for face in triangles)
    volume_tags = converted.cell_data_dict["gmsh:physical"]["tetra"]
    assert set(volume_tags) == {
        converted.field_data[name][0] for name in ("air_domain", "canopy_row_1", "canopy_row_2")
    }


def test_source_and_existing_destination_are_never_overwritten(
    coarse_mesh: Path, tmp_path: Path
) -> None:
    from polyhouse.solvers.adapters.openfoam_mesh import export_gmsh22

    before = coarse_mesh.read_bytes()
    with pytest.raises(FileExistsError):
        export_gmsh22(coarse_mesh, coarse_mesh)
    destination = tmp_path / "existing.msh"
    destination.write_text("retain existing file")
    with pytest.raises(FileExistsError):
        export_gmsh22(coarse_mesh, destination)
    assert destination.read_text() == "retain existing file"
    assert coarse_mesh.read_bytes() == before


@pytest.mark.parametrize("content", ["not a mesh", "$MeshFormat\n4.1 0 8\n$EndMeshFormat\n"])
def test_malformed_source_is_explicit_failure(tmp_path: Path, content: str) -> None:
    from polyhouse.solvers.adapters.openfoam_mesh import export_gmsh22

    source = tmp_path / "bad.msh"
    source.write_text(content)
    destination = tmp_path / "converted.msh"
    with pytest.raises(ValueError, match="source"):
        export_gmsh22(source, destination)
    assert not destination.exists()


def test_missing_physical_names_are_rejected(coarse_mesh: Path, tmp_path: Path) -> None:
    from polyhouse.solvers.adapters.openfoam_mesh import export_gmsh22

    source = tmp_path / "unnamed.msh"
    original = coarse_mesh.read_text()
    start = original.index("$PhysicalNames")
    end = original.index("$EndPhysicalNames") + len("$EndPhysicalNames")
    source.write_text(original[:start] + original[end:])
    destination = tmp_path / "converted.msh"
    with pytest.raises(ValueError, match="physical"):
        export_gmsh22(source, destination)
    assert not destination.exists()


def test_surface_only_mesh_is_rejected(tmp_path: Path) -> None:
    from polyhouse.solvers.adapters.openfoam_mesh import export_gmsh22

    case = GeometryCase.model_validate_json((ROOT / "cases/baseline/case.json").read_text())
    profiles = json.loads((ROOT / "configs/meshing/profiles.json").read_text())["profiles"]
    generate(case, tmp_path / "surface", profiles["coarse"], volume_mesh=False)
    with pytest.raises(ValueError, match="tetra"):
        export_gmsh22(tmp_path / "surface/mesh.msh", tmp_path / "converted.msh")
    assert not (tmp_path / "converted.msh").exists()


@pytest.mark.skipif(
    not os.environ.get("POLYHOUSE_OPENFOAM"), reason="native OpenFOAM launcher required"
)
def test_native_import_preserves_fluid_domain(coarse_mesh: Path, tmp_path: Path) -> None:
    """Run the real converter/checkMesh; no mock solver or predicted fields."""
    from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter

    adapter = OpenFOAMAdapter(Path(os.environ["POLYHOUSE_OPENFOAM"]), 120.0)
    report = adapter.import_mesh(coarse_mesh, tmp_path / "native", tmp_path / "logs")
    assert report["native_mesh_check"] == "passed"
    assert report["cell_count"] == sum(report["fluid_cell_zones"].values())
    assert set(report["fluid_cell_zones"]) == {"air_domain", "canopy_row_1", "canopy_row_2"}
    assert len(report["external_patches"]) == 7
    assert set(report["internal_face_zones"]) == {
        "canopy_row_1_interface",
        "canopy_row_2_interface",
    }
