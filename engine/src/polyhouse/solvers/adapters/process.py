"""Bounded external command execution with persistent combined output logs."""

import math
import os
import signal
import subprocess
import time
from pathlib import Path

from polyhouse.solvers.base import CommandResult, SolverExecutionError


def execute(argv: list[str], cwd: Path, log: Path, timeout_s: float) -> CommandResult:
    """Run argv without a shell; raise SolverExecutionError on failure/timeout (s).

    Capture stdout/stderr directly to disk. On timeout or user interruption kill
    the child process group, reap it, and preserve the partial log. KeyboardInterrupt
    propagates so orchestration can record cancellation instead of failure.
    """
    if not argv or not math.isfinite(timeout_s) or timeout_s <= 0:
        raise ValueError("command and a finite positive timeout_s are required")
    started = time.monotonic()
    with log.open("w") as output:
        try:
            process = subprocess.Popen(
                argv, cwd=cwd, stdout=output, stderr=subprocess.STDOUT, start_new_session=True
            )
        except OSError as exc:
            output.write(str(exc) + "\n")
            raise SolverExecutionError(f"executable unavailable: {argv[0]}; log: {log}") from exc
        try:
            code = process.wait(timeout=timeout_s)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            if isinstance(exc, KeyboardInterrupt):
                raise
            raise SolverExecutionError(
                f"command timed out after {timeout_s} s; log: {log}"
            ) from exc
    if code != 0:
        raise SolverExecutionError(f"command returned exit code {code}; log: {log}")
    return CommandResult(code, time.monotonic() - started)
