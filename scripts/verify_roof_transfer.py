"""Recheck archived V0.3 roof loads against the Phase 04.1 analytical slab."""

import json
import math
from hashlib import sha256
from pathlib import Path

import numpy as np
from polyhouse.core.models.light import Light
from polyhouse.physics.thermal.heat_transfer.conduction import Layer, slab
from polyhouse.simulation.runner.light import validate_light


def verify(audit: Path) -> None:
    """Validate all audited runs and compare integrated roof watts. Raise on mismatch."""
    records = json.loads(audit.read_bytes())
    runs = sorted(Path(entry["run"]) for entry in records.values())
    if not runs or len(set(runs)) != len(runs):
        raise ValueError("empty or duplicated run inventory")
    print("audit", sha256(audit.read_bytes()).hexdigest())
    manifests = sha256()
    # Manufactured resistances of 1 and 0.5 m² K/W from test_interface_heat_generation.
    layers = [Layer(1, 1), Layer(1, 2)]
    conductance = sum(layer.conductivity_w_m_k / layer.thickness_m for layer in layers)
    print("run positive_faces roof_W recovered_W max_abs_face_residual_W_m2")
    for name, entry in records.items():
        run = Path(entry["run"])
        report = validate_light(run)
        manifest = json.loads((run / "manifest.json").read_bytes())
        if manifest["runtime_s"] != entry["runtime_s"] or any(
            report[key] != entry[key] for key in ("power_w", "crop", "sampling")
        ):
            raise ValueError(f"{name} differs from archived results")
        cfg = Light.model_validate_json((run / "inputs/solver_config.json").read_bytes())
        with np.load(run / "fields/light.npz", allow_pickle=False) as fields:
            loads, area = fields["roof_flux_w_m2"], fields["area_m2"]
        losses = []
        peak = 0.0
        for load, size in zip(loads, area, strict=True):
            result = slab(layers, 300, 300, interface_w_m2=(float(load),))
            # Recover both exterior losses from the interface temperature alone.
            losses.append(float(size) * conductance * (result.temperature_k[1] - 300))
            peak = max(peak, abs(result.residual_w_m2))
        expected = report["power_w"]["roof"]
        recovered = math.fsum(losses)
        if not math.isclose(
            recovered,
            expected,
            rel_tol=cfg.sampling.balance_relative,
            abs_tol=cfg.sampling.balance_absolute_w,
        ):
            raise ValueError(f"{name} roof transfer mismatch")
        print(run.name, np.count_nonzero(loads), expected, recovered, peak)
    for run in runs:
        manifests.update((run / "manifest.json").read_bytes())
    print("manifests", manifests.hexdigest())


if __name__ == "__main__":
    verify(Path("validation/reports/phase_03_audit.json"))
