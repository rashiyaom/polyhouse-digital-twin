"""Solver-independent execution states and errors; no solver implementation imports."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from polyhouse.core.models.airflow import AirflowSettings


class SimulationState(StrEnum):
    """Lifecycle states; convergence requires physical and numerical diagnostics."""

    PENDING = "pending"
    RUNNING = "running"
    CONVERGED = "converged"
    NOT_CONVERGED = "not_converged"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SolverExecutionError(RuntimeError):
    """A required solver command is missing, fails, or exceeds its timeout in s."""


@dataclass(frozen=True)
class CommandResult:
    """Actual subprocess exit code and elapsed wall-clock runtime in seconds."""

    returncode: int
    runtime_s: float


class MeshAdapter(Protocol):
    """Public solver-neutral interface for importing and checking an SI mesh."""

    def import_mesh(self, source: Path, workspace: Path, logs: Path) -> dict[str, Any]:
        """Import source mesh in m and return measured checks; raise on failure."""
        ...


class AirflowAdapter(Protocol):
    """Run steady airflow on a verified, isolated SI mesh."""

    @property
    def name(self) -> str:
        """Identify the solver adapter."""
        ...

    def solve(self, run: Path, settings: AirflowSettings) -> dict[str, Any]:
        """Write SI fields and measured diagnostics or raise SolverExecutionError."""
        ...
