"""Adapter parser fixtures are syntax tests, not CFD results."""

from pathlib import Path

import pytest
from polyhouse.solvers.adapters.openfoam import read_boundary, read_zones


def test_boundary_and_zone_lists(tmp_path: Path) -> None:
    boundary = tmp_path / "boundary"
    boundary.write_text(
        "FoamFile { format ascii; }\n2\n(\nwall\n{type wall; nFaces 4; startFace 8;}\nvent\n{type patch; nFaces 2; startFace 12;}\n)"
    )
    assert read_boundary(boundary) == {"wall": ("wall", 4, 8), "vent": ("patch", 2, 12)}
    zones = tmp_path / "cellZones"
    zones.write_text(
        "FoamFile { format ascii; meta { names (air_domain); } }\n1\n(air_domain { type cellZone; cellLabels List<label> 3(0 1 2); })"
    )
    assert read_zones(zones, "cellLabels") == {"air_domain": [0, 1, 2]}


def test_truncated_zone_is_rejected(tmp_path: Path) -> None:
    zones = tmp_path / "cellZones"
    zones.write_text("1(air_domain { cellLabels List<label> 3(0 1); })")
    with pytest.raises(ValueError, match="length"):
        read_zones(zones, "cellLabels")
