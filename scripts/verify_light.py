"""Reproduce V0.3 one-factor studies from a baseline, or summarize completed runs offline."""

import json
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from polyhouse.simulation.runner.light import simulate, validate_light
from polyhouse.solvers.native.shortwave import solve
from polyhouse.storage.runs import load_case


def study(base: Path, coarse: Path, medium: Path, fine: Path) -> dict[str, Path]:
    """Reuse verified meshes. Verify the control before varying one factor. Raise on failed run."""
    validate_light(base)
    raw = json.loads((base / "inputs/solver_config.json").read_bytes())
    if raw != json.loads(Path("configs/radiation/baseline.json").read_bytes()):
        raise ValueError("use the controlled V0.3 baseline settings")
    cases = {"baseline": base}
    with TemporaryDirectory() as folder:
        config = Path(folder) / "light.json"

        def execute(label: str, **changes: Any) -> None:
            profile = label if label in ("coarse", "fine") else "medium"
            path = {"coarse": coarse, "medium": medium, "fine": fine}[profile]
            config.write_text(json.dumps({**raw, **changes}, indent=2))
            cases[label] = simulate(
                base / "inputs/case.json", profile, config, base.parent, solve, mesh_run=path
            )

        for percent in (0, 50, 75, 100):
            execute(f"shade_{percent}", shade_percent=percent)
        for label in ("coarse", "fine"):
            execute(label)
        for label, changes in [
            ("planes_low", {"across": 24}),
            ("planes_high", {"across": 96}),
            ("faces_low", {"face_order": 1}),
            ("faces_high", {"face_order": 4}),
            ("sky_low", {"sky_rings": 2, "sky_sectors": 8}),
            ("sky_high", {"sky_rings": 8, "sky_sectors": 24}),
        ]:
            execute(label, sampling={**raw["sampling"], **changes})
    return cases


def reference(run: Path) -> float:
    """Independent plane transposition for incident envelope watts under isotropic sky."""
    s = load_case(run / "inputs/case.json").structure
    sun = json.loads((run / "inputs/solar.json").read_text())
    x, y, z = map(abs, sun["local_vector"])
    half = s.width_m / 2
    rise = s.ridge_height_m - s.eave_height_m
    side = s.length_m * s.eave_height_m
    end = half * (s.ridge_height_m + s.eave_height_m)
    projected = (
        side * x + end * y + s.length_m * (half * z + rise * x + max(0.0, half * z - rise * x))
    )
    sky_area = side + end + s.length_m * (math.hypot(half, rise) + half)
    return float(projected * sun["dni_w_m2"] + sky_area * sun["dhi_w_m2"])


def plot(cases: dict[str, Path], data: dict[str, Any]) -> None:
    """Plot SI sensitivity results and absolute discrepancy from independent incident watts."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    fig = Figure(figsize=(11, 6), layout="constrained")
    FigureCanvasAgg(fig)
    fig.suptitle("Resolution checks   /   controlled clear sky", weight="bold", fontsize=15)
    for ax, keys, labels, title, unit, key, field in [
        (
            fig.add_subplot(221),
            ["coarse", "baseline", "fine"],
            ["4,502", "10,388", "31,363"],
            "Canopy absorption by cell count",
            "W",
            "power_w",
            "canopy",
        ),
        (
            fig.add_subplot(222),
            ["planes_low", "baseline", "planes_high"],
            ["24", "48", "96"],
            "Crop mean by samples across width",
            "W/m²",
            "crop",
            "mean_w_m2",
        ),
        (
            fig.add_subplot(223),
            ["faces_low", "baseline", "faces_high"],
            ["1", "4", "16"],
            "Strip absorption by rays per triangle per direction",
            "W",
            "power_w",
            "structure",
        ),
        (
            fig.add_subplot(224),
            ["sky_low", "baseline", "sky_high"],
            ["16", "48", "192"],
            "Incident error by sky direction count",
            "Absolute error (W)",
            "power_w",
            "incident",
        ),
    ]:
        values = [data[k][key][field] for k in keys]
        if field == "incident":
            values = [abs(v - reference(cases[k])) for v, k in zip(values, keys, strict=True)]
        bars = ax.bar(labels, values, color=["#7893a3", "#146A90", "#7893a3"], width=0.6)
        ax.bar_label(bars, fmt="%.2f", padding=2)
        ax.set(ylabel=unit, title=title)
        ax.margins(y=0.18)
    fig.savefig(cases["baseline"] / "visualizations/sensitivity.png", dpi=160)


def summarize(cases: dict[str, Path]) -> dict[str, Any]:
    """Read validated studies. Report SI shortwave and elapsed solver/export time in s."""
    output = {}
    for label, path in cases.items():
        info = validate_light(path)
        manifest = json.loads((path / "manifest.json").read_text())
        output[label] = {
            "run": str(path),
            "runtime_s": manifest["runtime_s"],
            "crop": info["crop"],
            "power_w": info["power_w"],
            "sampling": info["sampling"],
        }
    return output


if __name__ == "__main__":
    if len(sys.argv) == 2:
        archive = json.loads(Path(sys.argv[1]).read_text())
        runs = {name: Path(row["run"]) for name, row in archive.items()}
    elif len(sys.argv) == 5:
        runs = study(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        raise SystemExit(
            "verify_light.py BASELINE_RUN COARSE_MESH MEDIUM_MESH FINE_MESH | AUDIT.json"
        )
    summary = summarize(runs)
    plot(runs, summary)
    print(json.dumps(summary, indent=2, allow_nan=False))
