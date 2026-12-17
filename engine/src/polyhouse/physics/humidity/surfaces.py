"""Surface water exchange. See docs/{mathematical_models,assumptions}/phase_05_humidity.md."""

import numpy as np

from polyhouse.physics.humidity.psychrometrics import Values


def water_rates(
    q: Values, qs: Values, ground: Values, transfer: Values, wet: float
) -> tuple[Values, Values]:
    """Positive evaporation and deposition kg/s. Use kg/kg and kg/s transfer. Reject bad wetness."""
    if not 0 <= wet <= 1:
        raise ValueError("invalid wet fraction")
    delta = transfer * (qs - q)
    return np.asarray(wet * ground * np.maximum(delta, 0)), np.asarray(np.maximum(-delta, 0))
