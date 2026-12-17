"""Strict readers for actual ASCII OpenFOAM field values and solver residuals."""

import re
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


def read_internal(
    path: Path, count: int, components: int, dimensions: list[int]
) -> NDArray[np.float64]:
    """Read a scalar/vector internal field with checked dimensions; reject corrupt/nonfinite data."""
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(), flags=re.DOTALL)
    if not re.search(r"\bformat\s+ascii\s*;", text):
        raise ValueError("only ASCII solver fields are supported")
    units = re.search(r"\bdimensions\s*\[([^]]+)\]", text)
    if not units or [int(v) for v in units[1].split()] != dimensions:
        raise ValueError(f"unexpected field dimensions: {path}")
    value = re.search(r"\binternalField\s+uniform\s+([^;]+);", text)
    if value:
        row = [float(v) for v in value[1].strip(" ()\n").split()]
        if len(row) != components:
            raise ValueError("wrong uniform field component count")
        array = np.tile(row, (count, 1))
    else:
        value = re.search(
            r"\binternalField\s+nonuniform\s+List<(scalar|vector)>\s+(\d+)\s*\((.*?)\)\s*;",
            text,
            re.DOTALL,
        )
        if not value or int(value[2]) != count:
            raise ValueError("field cell count mismatch or truncated field")
        if value[1] != ("vector" if components == 3 else "scalar"):
            raise ValueError("unexpected field component type")
        values = [float(v) for v in value[3].replace("(", " ").replace(")", " ").split()]
        if len(values) != count * components:
            raise ValueError("field component count mismatch")
        array = np.asarray(values, dtype=float).reshape(count, components)
    if not np.isfinite(array).all():
        raise ValueError("non-finite solver field")
    return np.asarray(array[:, 0] if components == 1 else array, dtype=np.float64)


def read_residuals(path: Path) -> list[dict[str, float]]:
    """Parse actual SIMPLE initial residuals and continuity errors per iteration."""
    rows: list[dict[str, float]] = []
    log = path.read_text()
    if not re.search(r"^End\s*$", log, re.MULTILINE):
        raise ValueError("solver log lacks completion marker")
    for line in log.splitlines():
        if match := re.fullmatch(r"Time = (\d+)", line):
            if int(match[1]) != len(rows) + 1:
                raise ValueError("missing or repeated SIMPLE iteration")
            rows.append({"iteration": float(match[1])})
        elif rows and (
            match := re.search(
                r"Solving for (\w+), Initial residual = ([^,]+), Final residual = ([^,]+)", line
            )
        ):
            if not all(np.isfinite(float(match[i])) and float(match[i]) >= 0 for i in (2, 3)):
                raise ValueError("invalid linear solver residual")
            key = match[1]
            # Preserve the first pressure solve in a nonorthogonal correction loop.
            rows[-1].setdefault(key, float(match[2]))
        elif rows and (
            match := re.search(r"continuity errors : sum local = ([^,]+), global = ([^,]+)", line)
        ):
            rows[-1].update(continuity_local=float(match[1]), continuity_global=float(match[2]))
    required = {"p", "Ux", "Uy", "Uz", "continuity_local", "continuity_global"}
    if not rows or any(
        not required.issubset(row) or not all(np.isfinite(list(row.values()))) for row in rows
    ):
        raise ValueError("missing, incomplete or non-finite solver residual history")
    return rows


def read_patch_fluxes(path: Path, counts: dict[str, int]) -> dict[str, list[float]]:
    """Read outward phi in m³/s per boundary face. Reject missing or malformed patches."""
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(), flags=re.DOTALL)
    if not re.search(r"dimensions\s*\[\s*0\s+3\s+-1\s+0\s+0\s+0\s+0\s*\]", text):
        raise ValueError("unexpected flux dimensions")
    patches = text.partition("boundaryField")[2]
    result = {}
    for name, count in counts.items():
        block = re.search(rf"\b{re.escape(name)}\s*\{{([^{{}}]*)\}}", patches)
        if not block:
            raise ValueError(f"missing flux for {name}")
        if match := re.search(r"\bvalue\s+uniform\s+([^;]+);", block[1]):
            values = [float(match[1])] * count
        elif match := re.search(
            r"\bvalue\s+nonuniform\s+List<scalar>\s+(\d+)\s*\((.*?)\)\s*;", block[1], re.DOTALL
        ):
            values = [float(v) for v in match[2].split()]
            if int(match[1]) != count:
                raise ValueError(f"flux count mismatch for {name}")
        else:
            raise ValueError(f"unsupported patch flux {name}")
        if len(values) != count or not np.isfinite(values).all():
            raise ValueError(f"invalid flux for {name}")
        result[name] = values
    return result
