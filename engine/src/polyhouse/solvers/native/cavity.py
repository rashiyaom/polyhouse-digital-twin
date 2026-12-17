"""Unit square Boussinesq verification. See docs/mathematical_models/phase_04_thermal.md."""

from typing import Any

import numpy as np
from scipy.sparse import bmat, diags, eye, kron
from scipy.sparse.linalg import spsolve


def cavity(n: int, config: dict[str, Any]) -> dict[str, float]:
    """Compute dimensionless domain Nu on n intervals. Raise on invalid grid or stalled iteration."""
    if n < 4 or n % 2:
        raise ValueError("use an even grid with an interior")
    h = 1 / n
    m = n - 1
    ident = eye(m)
    lap = diags([-np.ones(m - 1), 2 * np.ones(m), -np.ones(m - 1)], [-1, 0, 1]) / h**2
    grad = diags([-np.ones(m - 1), np.ones(m - 1)], [-1, 1]) / (2 * h)
    dx, dz = kron(ident, grad), kron(grad, ident)
    neg_lap = kron(ident, lap) + kron(lap, ident)
    edge = np.zeros(m)
    edge[[0, -1]] = 1
    # No slip: wall vorticity = -2 psi_adjacent / h² on each adjoining wall.
    walls = diags(2 * (edge[:, None] + edge).ravel() / h**4)
    # Temperature retains top and bottom points with mirrored ghost values.
    vertical = diags([-np.ones(n), 2 * np.ones(n + 1), -np.ones(n)], [-1, 0, 1], format="lil")
    vertical[0, 1] = vertical[n, n - 1] = -2
    diffusion = kron(eye(n + 1), lap) + kron(vertical.tocsr(), ident) / h**2
    temp = np.tile(np.linspace(1, 0, n + 1), (n + 1, 1))
    u = np.zeros_like(temp)
    w = np.zeros_like(temp)
    weight = config["relaxation"]
    for step in range(1, config["max_iterations"] + 1):
        horizontal = diags(u[1:-1, 1:-1].ravel()) @ dx
        upward = diags(w[1:-1, 1:-1].ravel()) @ dz
        adv = (horizontal + upward) / config["prandtl"]
        operator = bmat([[neg_lap, -eye(m * m)], [walls, neg_lap + adv]], format="csr")
        forcing = config["rayleigh"] * (temp[1:-1, 2:] - temp[1:-1, :-2]) / (2 * h)
        solution = spsolve(operator, np.r_[np.zeros(m * m), forcing.ravel()])
        psi = np.pad(solution[: m * m].reshape(m, m), 1)
        ux, wz = np.zeros_like(temp), np.zeros_like(temp)
        ux[1:-1, :] = (psi[2:, :] - psi[:-2, :]) / (2 * h)
        wz[:, 1:-1] = -(psi[:, 2:] - psi[:, :-2]) / (2 * h)
        # Dirichlet hot and cold sides. Move the known hot value to the RHS.
        v = wz[:, 1:-1].ravel() / (2 * h)
        a = ux[:, 1:-1].ravel()
        convection = diags(a) @ kron(eye(n + 1), grad) + diags([-v[m:], v[:-m]], [-m, m])
        rhs = np.zeros_like(temp[:, 1:-1])
        rhs[:, 0] = 1 / h**2 + ux[:, 1] / (2 * h)
        trial = temp.copy()
        trial[:, 1:-1] = spsolve((diffusion + convection).tocsr(), rhs.ravel()).reshape(n + 1, m)
        change = 0.0
        for old, new in ((u, ux), (w, wz), (temp, trial)):
            if not np.isfinite(new).all():
                raise ValueError("nonfinite cavity field")
            change = max(
                change, float(np.max(np.abs(new - old))) / max(1.0, float(np.max(np.abs(new))))
            )
            old += weight * (new - old)
        if change < config["iteration_limit"]:
            # Integral of -dT/dx is exactly one. u vanishes on every boundary.
            nu = 1 + float(np.sum(u * temp)) * h * h
            div = (u[1:-1, 2:] - u[1:-1, :-2] + w[2:, 1:-1] - w[:-2, 1:-1]) / (2 * h)
            return {
                "intervals": n,
                "mean_nu": nu,
                "change": change,
                "iterations": step,
                "max_divergence": float(np.max(np.abs(div))),
            }
    raise ValueError("cavity iteration did not converge")
