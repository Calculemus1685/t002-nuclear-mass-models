#!/usr/bin/env python3
"""The semi-empirical mass formula, and refits of it to each evaluation vintage.

The functional form is the one Weizsaecker and Bethe wrote down: a volume term, a
surface term, a Coulomb term, an asymmetry term and a pairing term.

    B(Z, N) = a_v A - a_s A^(2/3) - a_c Z(Z-1) A^(-1/3) - a_a (N - Z)^2 / A + delta
    delta   = + a_p A^(-1/2)   even-even
              0                odd A
              - a_p A^(-1/2)   odd-odd

The atomic mass excess follows from the binding energy through

    ME(Z, N) = Z * D_H + N * D_n - B(Z, N)

with D_H and D_n the mass excesses of the hydrogen atom and of the free neutron.  Those
two numbers are read from AME2020 rather than typed in, and they are counted as fixed
parameters of the model in the parameter audit.

Because B is linear in the five coefficients and the mass excess differs from -B only by
a term independent of them, the least-squares fit is an exact linear solve: there is no
optimiser, no starting guess and no convergence question.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

COEFFS = ["a_v", "a_s", "a_c", "a_a", "a_p"]


def mass_excess_offsets(ame2020: pd.DataFrame) -> tuple[float, float]:
    """(D_H, D_n) in MeV, read from the AME2020 table."""
    d_h = float(ame2020[(ame2020.Z == 1) & (ame2020.N == 0)]["mass_excess"].iloc[0])
    d_n = float(ame2020[(ame2020.Z == 0) & (ame2020.N == 1)]["mass_excess"].iloc[0])
    return d_h, d_n


def design_matrix(Z: np.ndarray, N: np.ndarray) -> np.ndarray:
    """Columns multiplying (a_v, a_s, a_c, a_a, a_p) in B(Z, N)."""
    Z = np.asarray(Z, dtype=float)
    N = np.asarray(N, dtype=float)
    A = Z + N
    pairing = np.where((Z % 2 == 0) & (N % 2 == 0), 1.0,
                       np.where((Z % 2 == 1) & (N % 2 == 1), -1.0, 0.0))
    return np.column_stack([
        A,
        -A ** (2.0 / 3.0),
        -Z * (Z - 1.0) * A ** (-1.0 / 3.0),
        -(N - Z) ** 2 / A,
        pairing * A ** (-0.5),
    ])


def binding_energy(Z, N, coeffs: dict[str, float]) -> np.ndarray:
    c = np.array([coeffs[k] for k in COEFFS], dtype=float)
    return design_matrix(Z, N) @ c


def mass_excess(Z, N, coeffs: dict[str, float], d_h: float, d_n: float) -> np.ndarray:
    Z = np.asarray(Z, dtype=float)
    N = np.asarray(N, dtype=float)
    return Z * d_h + N * d_n - binding_energy(Z, N, coeffs)


def fit(Z, N, me_exp, d_h: float, d_n: float) -> dict[str, float]:
    """Least-squares fit of the five coefficients to measured mass excesses."""
    Z = np.asarray(Z, dtype=float)
    N = np.asarray(N, dtype=float)
    b_exp = Z * d_h + N * d_n - np.asarray(me_exp, dtype=float)
    X = design_matrix(Z, N)
    c, *_ = np.linalg.lstsq(X, b_exp, rcond=None)
    return dict(zip(COEFFS, (float(v) for v in c)))
