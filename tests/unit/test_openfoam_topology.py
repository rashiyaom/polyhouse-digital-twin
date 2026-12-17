"""Two-tetrahedron syntax fixtures; no fixture values are CFD predictions."""

from pathlib import Path

import pytest


def _list(path: Path, entries: list[str]) -> None:
    path.write_text(
        "FoamFile { format ascii; }\n" + str(len(entries)) + "\n(\n" + "\n".join(entries) + "\n)\n"
    )


@pytest.fixture
def topology(tmp_path: Path):
    points = ["0 0 0", "1 0 0", "0 1 0", "0 0 1", "0 0 -1"]
    faces = ["0 1 2", "0 1 3", "0 2 3", "1 2 3", "0 1 4", "0 2 4", "1 2 4"]
    source = tmp_path / "source.msh"
    source.write_text(
        "$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$PhysicalNames\n5\n"
        '2 1 "roof"\n2 2 "ground"\n2 3 "canopy_row_1_interface"\n'
        '3 4 "air_domain"\n3 5 "canopy_row_1"\n$EndPhysicalNames\n'
        "$Nodes\n5\n"
        + "\n".join(f"{i + 1} {p}" for i, p in enumerate(points))
        + "\n$EndNodes\n$Elements\n9\n"
        "1 2 2 3 3 1 2 3\n2 2 2 1 1 1 2 4\n3 2 2 1 1 1 3 4\n"
        "4 2 2 1 1 2 3 4\n5 2 2 2 2 1 2 5\n6 2 2 2 2 1 3 5\n"
        "7 2 2 2 2 2 3 5\n8 4 2 4 4 1 2 3 4\n9 4 2 5 5 1 3 2 5\n"
        "$EndElements\n"
    )
    native = tmp_path / "polyMesh"
    native.mkdir()
    _list(native / "points", [f"({point})" for point in points])
    _list(native / "faces", [f"3({face})" for face in faces])
    _list(native / "owner", ["0", "0", "0", "0", "1", "1", "1"])
    _list(native / "neighbour", ["1"])
    boundary = {"roof": ("patch", 3, 1), "ground": ("patch", 3, 4)}
    zones = {"air_domain": [0], "canopy_row_1": [1]}
    interfaces = {"canopy_row_1_interface": [0]}
    return source, native, boundary, zones, interfaces


def test_actual_memberships_match(topology) -> None:
    from polyhouse.solvers.adapters.openfoam_topology import verify_topology

    verify_topology(*topology)


def test_same_size_cell_zone_swap_is_rejected(topology) -> None:
    from polyhouse.solvers.adapters.openfoam_topology import verify_topology

    topology[3].update(air_domain=[1], canopy_row_1=[0])
    with pytest.raises(ValueError, match="cell zone"):
        verify_topology(*topology)


def test_same_size_surface_swap_is_rejected(topology) -> None:
    from polyhouse.solvers.adapters.openfoam_topology import verify_topology

    topology[2].update(roof=("patch", 3, 4), ground=("patch", 3, 1))
    with pytest.raises(ValueError, match="patch"):
        verify_topology(*topology)


def test_interface_replaced_by_external_face_is_rejected(topology) -> None:
    from polyhouse.solvers.adapters.openfoam_topology import verify_topology

    topology[4]["canopy_row_1_interface"] = [1]
    with pytest.raises(ValueError, match="interface"):
        verify_topology(*topology)


def test_broken_neighbour_is_rejected(topology) -> None:
    from polyhouse.solvers.adapters.openfoam_topology import verify_topology

    _list(topology[1] / "neighbour", ["0"])
    with pytest.raises(ValueError, match="owner|neighbour|topology"):
        verify_topology(*topology)


def test_point_reordering_is_rejected(topology) -> None:
    from polyhouse.solvers.adapters.openfoam_topology import verify_topology

    path = topology[1] / "points"
    path.write_text(path.read_text().replace("(1 0 0)", "(0 1 0)"))
    with pytest.raises(ValueError, match="coordinates"):
        verify_topology(*topology)


def test_truncated_native_faces_are_rejected(topology) -> None:
    from polyhouse.solvers.adapters.openfoam_topology import verify_topology

    path = topology[1] / "faces"
    path.write_text(path.read_text().replace("3(0 1 2)", "3(0 1)"))
    with pytest.raises(ValueError, match="face"):
        verify_topology(*topology)
