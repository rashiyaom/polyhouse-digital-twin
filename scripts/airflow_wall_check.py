"""Record OpenFOAM wall y+ diagnostics from completed turbulent runs without rerunning CFD."""

import os
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from polyhouse.core.models.airflow import AirflowSettings
from polyhouse.simulation.runner.airflow import validate_airflow
from polyhouse.solvers.adapters.openfoam import OpenFOAMAdapter


def wall_check(run: Path) -> None:
    """Postprocess archived wall distances in viscous units. Raise on missing evidence."""
    validate_airflow(run)
    cfg = AirflowSettings.model_validate_json((run / "inputs/solver_config.json").read_bytes())
    if cfg.model != "kEpsilon":
        raise ValueError("y+ study requires a turbulent run")
    launcher = os.environ.get("POLYHOUSE_OPENFOAM")
    adapter = OpenFOAMAdapter(Path(launcher) if launcher else None, cfg.timeout_s)
    log = run / "logs/yPlus.log"
    # v2606 on macOS can reject its own minimum subnormal totalPressure
    # boundary values during readback. Preserve all native solver outputs.
    source = run / "solver_workspace"
    latest = str(cfg.max_iterations)
    with TemporaryDirectory(dir=run) as directory:
        work = Path(directory)
        for name in ("system", "constant", latest):
            shutil.copytree(source / name, work / name)
        pressure = work / latest / "p"
        internal, marker, patches = pressure.read_text().partition("boundaryField")
        patches, count = re.subn(r"(?<!\S)[+-]?4\.940656458412465e-324(?=[;\s])", "0", patches)
        if count:
            pressure.write_text(internal + marker + patches)
        adapter.command(
            "simpleFoam",
            ["-postProcess", "-func", "yPlus", "-latestTime"],
            work,
            log,
        )
        with log.open("a") as output:
            print(
                f"Temporary copy only: {count} minimum subnormal p boundary tokens set to zero",
                file=output,
            )
    result = log.read_text()
    if "FOAM FATAL" in result or " y+ : min =" not in result:
        raise ValueError(f"OpenFOAM did not produce wall diagnostics, see {log}")
    print(run)
    for line in result.splitlines():
        if "y+" in line or "min =" in line:
            print(line)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        wall_check(Path(arg))
