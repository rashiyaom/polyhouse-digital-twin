"""Geometry contracts reject invalid metadata without inventing physics fields."""

import copy

import pytest
from jsonschema import ValidationError
from polyhouse.core.models.contracts import validate_document


def geometry_case():
    return {
        "schema_version": "1.0.0-geometry",
        "case_id": "baseline",
        "units_system": "SI",
        "coordinate_system": "cartesian_3d_right_handed_z_up",
        "azimuth_rad": 0.7,
        "structure": {
            "roof_type": "gable",
            "length_m": 12,
            "width_m": 6,
            "eave_height_m": 3,
            "ridge_height_m": 5,
        },
        "vents": [],
        "canopy": None,
    }


def manifest():
    return {
        "schema_version": "1.0.0-geometry",
        "run_id": "run_000001",
        "case_id": "baseline",
        "status": "completed",
        "created_at_utc": "2026-12-16T12:00:00Z",
        "inputs": {
            "case_path": "inputs/case.json",
            "case_sha256": "a" * 64,
            "mesh_config_path": "inputs/mesh_config.json",
        },
        "environment": {},
    }


def test_geometry_case_without_physics():
    validate_document(geometry_case(), "case")


def test_geometry_case_rejects_negative_dimensions():
    case = geometry_case()
    case["structure"]["length_m"] = -1
    with pytest.raises(ValidationError):
        validate_document(case, "case")


def test_geometry_manifest_without_solver():
    validate_document(manifest(), "run_manifest")


@pytest.mark.parametrize(
    "change",
    [{"run_id": "bad"}, {"created_at_utc": "yesterday"}, {"status": "converged"}],
)
def test_manifest_invalid(change):
    value = manifest()
    value.update(change)
    with pytest.raises(ValidationError):
        validate_document(value, "run_manifest")


def test_geometry_mesh():
    value = {
        "schema_version": "1.0.0-geometry",
        "mesh_id": "mesh",
        "case_id": "baseline",
        "units": "m",
        "coordinate_frame": "cartesian_3d_right_handed_z_up",
        "topology": {"node_count": 4, "cell_count": 1, "cell_types": ["tetra"]},
        "boundaries": [
            {
                "boundary_id": "ground",
                "patch_role": "ground",
                "face_count": 1,
                "area_m2": 0.5,
            }
        ],
        "groups": {"air_domain": {"dimension": 3, "physical_id": 1, "entities": [1]}},
        "quality_metrics": {"volume_m3": 1 / 6},
    }
    validate_document(value, "mesh")
    invalid = copy.deepcopy(value)
    invalid["topology"]["cell_count"] = 0
    with pytest.raises(ValidationError):
        validate_document(invalid, "mesh")
