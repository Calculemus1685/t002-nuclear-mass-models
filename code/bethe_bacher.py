#!/usr/bin/env python3
"""The 1936 semi-empirical mass formula with its originally published coefficients.

Bethe and Bacher, Rev. Mod. Phys. 8 (1936) 82, section 30, equation (185), give the mass
excess of the atom (A, Z) *in thousandths of a mass unit* as

    E = 8.05 Z + 8.45 N - 14.9 A + 21 (N - Z)^2 / A + 14.2 A^(2/3)
        + 0.625 Z^2 A^(-1/3)

with the constants fixed by four conditions they state: the nuclear radius constant from
the radii of radioactive nuclei, the asymmetry coefficient from the requirement that the
most stable nucleus at A = 200 have Z = 80, and the remaining two from the masses of
O-16 and Hg-200.  No number of fitted nuclei and no rms is given in that paper.

THE UNIT IS THE DIFFICULTY.  Their "mass unit" is the physical scale on which O-16 is
exactly 16, not the modern scale on which C-12 is exactly 12.  A mass excess computed on
the O-16 scale therefore cannot be compared with a modern one without converting, and the
conversion is not a small correction: it carries a term proportional to A that reaches
about 30 MeV at A = 100.  Writing u_p for the 1936 unit and u for the modern one,

    ME_modern = A (u_p - u) c^2 + (E / 1000) u_p c^2 ,

and both u_p c^2 and u c^2 are derived here from the AME2020 file rather than typed in:
u c^2 from the file's own two columns, mass excess and atomic mass, which satisfy
ME = (M - A) u c^2 for every nuclide; and u_p c^2 from the modern mass of O-16, since the
1936 scale is defined by setting that mass to exactly 16.

The implementation is checked against the authors' own Table VIII, which prints the
five terms of equation (185) separately for six nuclei.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Rev. Mod. Phys. 8 (1936) 82, equation (185), p. 166.  Thousandths of a mass unit.
COEFFS_1936 = {
    "hydrogen": 8.05,      # coefficient of Z
    "neutron": 8.45,       # coefficient of N
    "volume": -14.9,       # coefficient of A
    "asymmetry": 21.0,     # coefficient of (N - Z)^2 / A
    "surface": 14.2,       # coefficient of A^(2/3)
    "coulomb": 0.625,      # coefficient of Z^2 A^(-1/3)
}

# The same paper's equation (184) and (182a,b), p. 165-166, in their own units:
# alpha = 13.86 MV, beta = 19.5 MV, gamma = 13.2 MV, r_0 = 1.48e-13 cm.
COEFFS_1936_MV = {"alpha_volume_MV": 13.86, "beta_asymmetry_MV": 19.5,
                  "gamma_surface_MV": 13.2, "r0_cm": 1.48e-13}


def mass_excess_1936_mmu(Z, N) -> np.ndarray:
    """Equation (185), in thousandths of a mass unit on the 1936 physical scale."""
    Z = np.asarray(Z, dtype=float)
    N = np.asarray(N, dtype=float)
    A = Z + N
    c = COEFFS_1936
    return (c["hydrogen"] * Z + c["neutron"] * N + c["volume"] * A
            + c["asymmetry"] * (N - Z) ** 2 / A
            + c["surface"] * A ** (2.0 / 3.0)
            + c["coulomb"] * Z ** 2 * A ** (-1.0 / 3.0))


def scale_constants(ame2020: pd.DataFrame) -> tuple[float, float]:
    """(u c^2, u_p c^2) in MeV, both derived from the AME2020 table.

    The evaluation publishes, for every nuclide, a mass excess in keV and an atomic mass
    in micro-u.  Those two columns are related by ME = (M - A) u c^2, which fixes u c^2
    without any constant being typed in here.  The 1936 unit then follows from the modern
    mass of O-16, which the 1936 scale sets to exactly 16.
    """
    d = ame2020[ame2020["measured"] & (ame2020["A"] >= 40)].copy()
    # use the well-measured mid-mass nuclides, where (M - A) is far from zero
    ratio = d["mass_excess"] / (d["atomic_mass_u"] - d["A"])
    u_c2 = float(np.median(ratio))
    o16 = ame2020[(ame2020.Z == 8) & (ame2020.N == 8)]
    m_o16_u = float(o16["atomic_mass_u"].iloc[0])
    u_p_c2 = u_c2 * m_o16_u / 16.0
    return u_c2, u_p_c2


def mass_excess_MeV(Z, N, u_c2: float, u_p_c2: float) -> np.ndarray:
    """Equation (185) converted onto the modern (carbon-12) mass-excess scale."""
    Z = np.asarray(Z, dtype=float)
    N = np.asarray(N, dtype=float)
    A = Z + N
    return A * (u_p_c2 - u_c2) + mass_excess_1936_mmu(Z, N) / 1000.0 * u_p_c2


# Rev. Mod. Phys. 8 (1936) 82, Table VIII, p. 167: the five terms of equation (185)
# printed separately for six nuclei, with the theoretical and the 1936 experimental total.
# Columns: constituent-mass excess, main energy, term in (N-Z)^2, surface, Coulomb,
# total theoretical, total experimental -- all in thousandths of a mass unit.
#
# Two rows do not close arithmetically in the original.  Kr-82's constituent-mass column
# is printed as 329, byte for byte the value printed one row above for Ar-40, and the row
# misses its own total by 336; the correct value for Z=36, N=46 is 678.5.  U-238 differs
# in two columns and its experimental total is not a measurement at all but is, by the
# table's own footnote, "computed from the energies of the alpha-particles emitted in the
# uranium series, and an assumed mass of Pb-206 of 206.020".  Both are reported as printed
# and neither is used as a check.
TABLE_VIII = [
    # label, Z, N, [five terms], total theoretical, total experimental, usable as a check
    ("O-16",   8,   8, [132.0, -238.4, 0.0, 90.1, 15.8],   -0.5,   0.0, True),
    ("Ar-40",  18, 22, [329.0, -596.0, 8.0, 166.0, 59.0],  -33.0, -29.0, True),
    ("Kr-82",  36, 46, [329.0, -1222.0, 25.0, 268.0, 186.0], -78.0, -73.0, False),
    ("Xe-134", 54, 80, [1101.0, -1997.0, 106.0, 372.0, 354.0], -62.0, -71.0, True),
    ("Hg-200", 80, 120, [1658.0, -2980.0, 168.0, 486.0, 680.0], 16.0, 16.0, True),
    ("U-238",  92, 146, [1953.0, -3547.0, 257.0, 545.0, 838.0], 52.0, 99.0, False),
]

# The constants were fixed by four conditions, two of which were the masses of O-16 and
# Hg-200.  Those two rows are therefore near zero by construction and test nothing about
# the model; Ar-40 and Xe-134 are the rows that check it independently.
ANCHORED = {"O-16", "Hg-200"}


def check_table_viii() -> list[dict]:
    """Reproduce each printed term of Table VIII from equation (185), in 1936 units."""
    c = COEFFS_1936
    out = []
    for label, Z, N, terms, total_th, total_exp, usable in TABLE_VIII:
        A = Z + N
        mine = [c["hydrogen"] * Z + c["neutron"] * N,
                c["volume"] * A,
                c["asymmetry"] * (N - Z) ** 2 / A,
                c["surface"] * A ** (2.0 / 3.0),
                c["coulomb"] * Z ** 2 * A ** (-1.0 / 3.0)]
        worst = max(abs(m - p) for m, p in zip(mine, terms))
        out.append({"nuclide": label, "printed_terms": terms,
                    "my_terms": [round(x, 1) for x in mine],
                    "printed_total": total_th, "my_total": round(float(sum(mine)), 1),
                    "worst_term_difference": round(worst, 1),
                    "usable_as_check": usable,
                    "independent_of_the_fit": label not in ANCHORED})
    return out


def check_scale_conversion(ame2020) -> list[dict]:
    """Test the mass-scale conversion against Table VIII's experimental column.

    That column is the mass excess as measured in 1936, in thousandths of a mass unit on
    the scale where O-16 is exactly 16.  Putting today's measured masses on the same scale
    and differencing therefore tests the conversion on real data across the whole mass
    range, which Table VIII's calculated columns cannot do because they are internal to
    the 1936 units.  O-16 must come out at exactly zero, since that is what defines the
    scale; the remaining differences are the error of the 1930s mass measurements.
    """
    u_c2, u_p_c2 = scale_constants(ame2020)
    out = []
    for label, Z, N, _terms, _tth, total_exp, _usable in TABLE_VIII:
        row = ame2020[(ame2020.Z == Z) & (ame2020.N == N)]
        if not len(row):
            continue
        A = Z + N
        today = (float(row["atomic_mass_u"].iloc[0]) * u_c2 / u_p_c2 - A) * 1000.0
        out.append({"nuclide": label, "A": A,
                    "measured_1936_mmu": total_exp,
                    "measured_today_on_1936_scale_mmu": round(today, 1),
                    "error_of_the_1936_measurement_MeV":
                        round((total_exp - today) * u_p_c2 / 1000.0, 1)})
    return out
