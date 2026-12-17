"""Process-control tests use real child processes, not simulated CFD evidence."""

import sys
from pathlib import Path

import pytest
from polyhouse.solvers.adapters.process import execute
from polyhouse.solvers.base import SolverExecutionError


def test_process_captures_output(tmp_path: Path) -> None:
    log = tmp_path / "command.log"
    result = execute([sys.executable, "-c", "print('process fixture')"], tmp_path, log, 5.0)
    assert result.returncode == 0
    assert result.runtime_s >= 0
    assert log.read_text().strip() == "process fixture"


def test_failure_keeps_stderr(tmp_path: Path) -> None:
    log = tmp_path / "failed.log"
    with pytest.raises(SolverExecutionError, match="exit code 3"):
        execute([sys.executable, "-c", "import sys; sys.exit(3)"], tmp_path, log, 5.0)
    assert log.exists()


def test_timeout_keeps_partial_log(tmp_path: Path) -> None:
    log = tmp_path / "timeout.log"
    with pytest.raises(SolverExecutionError, match="timed out"):
        execute(
            [sys.executable, "-c", "import time; print('started', flush=True); time.sleep(10)"],
            tmp_path,
            log,
            0.2,
        )
    assert "started" in log.read_text()


def test_missing_executable_is_explicit(tmp_path: Path) -> None:
    with pytest.raises(SolverExecutionError, match="unavailable"):
        execute([str(tmp_path / "absent")], tmp_path, tmp_path / "absent.log", 1.0)


@pytest.mark.parametrize("timeout", [0.0, -1.0, float("nan"), float("inf")])
def test_invalid_timeout_rejected(tmp_path: Path, timeout: float) -> None:
    with pytest.raises(ValueError, match="timeout"):
        execute([sys.executable, "-c", "pass"], tmp_path, tmp_path / "invalid.log", timeout)
