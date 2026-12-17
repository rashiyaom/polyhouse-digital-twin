"""Offline validation against the repository's canonical JSON contracts."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from jsonschema import Draft202012Validator, FormatChecker

ContractKind = Literal["case", "mesh", "run_manifest", "results"]


def validate_document(document: dict[str, Any], kind: ContractKind) -> None:
    """Validate SI metadata; raise ValidationError, SchemaError, or OSError.

    Reads canonical contracts from packaged resources; does not resolve remote
    references or validate physical predictions. Cross-field geometry checks
    additionally require GeometryCase validation.
    """
    if kind not in ("case", "mesh", "run_manifest", "results"):
        raise ValueError(f"Unknown contract kind: {kind}")
    # Reject IEEE NaN/Infinity, which Python JSON otherwise permits by default.
    json.dumps(document, allow_nan=False)
    path = Path(__file__).resolve().parents[2] / "resources" / f"{kind}.schema.json"
    schema = json.loads(path.read_text())
    Draft202012Validator.check_schema(schema)
    checker = FormatChecker()

    def valid_datetime(value: Any) -> bool:
        if not isinstance(value, str):
            return True
        # A timezone is mandatory for reproducible timestamps. This explicit
        # check works without jsonschema's optional RFC3339 extra installed.
        return "T" in value.upper() and datetime.fromisoformat(value).tzinfo is not None

    checker.checks("date-time", raises=(ValueError, TypeError))(valid_datetime)
    Draft202012Validator(schema, format_checker=checker).validate(document)
