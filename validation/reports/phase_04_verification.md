# Phase 04.1 · Conduction reference

**In progress.** The analytical reference is available for future
independent numerical comparisons. V0.4 acceptance remains pending.

Run from the repository root with the project environment.

```sh
engine/.venv/bin/python -m pytest -q -c engine/pyproject.toml tests/physics_verification/test_thermal_conduction.py
```

Four tests passed, including invalid inputs. The controlled examples
use exactly representable answers and exact equality.

| Check | Expected and observed | Heat surplus |
|---|---|---:|
| Series resistances | 310 K interface, 40 W/m² through both layers | 0 W/m² |
| Uniform generation | 302 K midpoint, 8 W/m² lost at each boundary | 0 W/m² |
| Sheet absorption | 320 K interface, 20 and 40 W/m² outward | 0 W/m² |

Ruff lint, formatting and strict mypy passed on the two new Python files.

## Archived roof transfer

Validated V0.3 run 000038. For each entry of `fields/light.npz` use
`roof_flux_w_m2` as the sheet in the third test, retaining its two
manufactured resistances and 300 K end conditions. Sum (right flux −
left flux) times `area_m2`. There were 295 positive loads. The supplied
roof power, integrated field and recovered boundary loss each gave
2,540.434211318051 W. Maximum absolute face surplus was 8.53 × 10⁻¹⁴ W/m².
This checks SI mapping and conservation only. No greenhouse temperature
prediction or physical validation follows from these test materials.

Pending work includes independent discretized 1D and 3D conduction,
surface exchange, a buoyant cavity benchmark, full energy accounting and
spatial hotspot verification.
