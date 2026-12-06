#!/usr/bin/env python3
"""Read every model mass table into a common form.

Every reader returns a frame with columns ``Z``, ``N``, ``mass_excess`` (atomic mass
excess in MeV) and nothing else that the analysis uses.  Where a table publishes a
quantity other than the atomic mass excess, the conversion is done here and the constants
it uses are named, because those constants are themselves parameters and are counted.

Model tables are rounded at publication.  The rounding step of each table is recorded so
that the quantisation floor it imposes on an rms can be computed.
"""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DATA = ROOT / "data"


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    year: int              # year of the publication the table belongs to
    fit_vintage: str       # AME vintage the model was calibrated against, per its paper
    rounding: float        # step of the published mass-excess column, MeV
    source: str            # file the table was read from


def _hfb(path: Path, mcal_col: int) -> pd.DataFrame:
    """BRUSLIB tables: whitespace-separated, three header lines, Z and A first."""
    rows = []
    for line in path.read_text(encoding="latin-1").splitlines():
        s = line.strip()
        if not s or s.startswith("-") or s.startswith("#") or s.startswith("Z"):
            continue
        parts = s.split()
        if len(parts) <= mcal_col or not parts[0].lstrip("+-").isdigit():
            continue
        Z, A = int(parts[0]), int(parts[1])
        rows.append((Z, A - Z, float(parts[mcal_col])))
    return pd.DataFrame(rows, columns=["Z", "N", "mass_excess"])


def read_hfb14() -> pd.DataFrame:
    """HFB-14 uses a narrower layout than the later BRUSLIB tables: no spin or parity
    columns, and blank Sn/Sp/Qbet fields wherever those quantities are undefined.  The
    file is therefore read by fixed column positions, not by splitting on whitespace.
    Columns, from the header line: Z A bet2 bet4 Rch Edef+Ewig Sn Sp Qbet Mcal Err."""
    rows = []
    for line in (RAW / "hfb14.dat").read_text(encoding="latin-1").splitlines()[3:]:
        if not line.strip():
            continue
        line = line.ljust(77)
        mcal = line[59:68].strip()
        if not mcal:
            continue
        rows.append((int(line[0:4]), int(line[4:8]) - int(line[0:4]), float(mcal)))
    return pd.DataFrame(rows, columns=["Z", "N", "mass_excess"])


def read_ws4(rbf: bool = False) -> pd.DataFrame:
    """WS4 tables from the authors' site.  ``WS4.txt`` columns:
    A Z Beta2 Beta4 Beta6 Esh Edef Eexp Eth Mexp Mth.  ``WS4_RBF.txt``: A Z WS4 WS4+RBF.
    Both give atomic mass excess in MeV."""
    path = RAW / ("ws4_rbf.txt" if rbf else "ws4.txt")
    col = 3 if rbf else 10
    rows = []
    for line in path.read_text(encoding="latin-1").splitlines():
        parts = line.split()
        if len(parts) <= col or not parts[0].isdigit():
            continue
        try:
            A, Z = int(parts[0]), int(parts[1])
            me = float(parts[col])
        except ValueError:
            continue
        rows.append((Z, A - Z, me))
    return pd.DataFrame(rows, columns=["Z", "N", "mass_excess"])


def read_frdm1992() -> pd.DataFrame:
    """RIPL-3 copy of the FRDM(1992) table, Fortran format (2i4,1x,a2,1x,i1,4f10.3,4f8.3)
    giving Z, A, symbol, flag, Mexp, Err, Mth, Emic, beta2..6.  Rows with an empty Mth
    field are light nuclides the FRDM table does not cover; they are dropped."""
    rows = []
    for line in (RAW / "frdm1992_mass-frdm95.dat").read_text(encoding="latin-1").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        line = line.ljust(120)
        mth = line[33:43].strip()
        if not mth:
            continue
        Z, A = int(line[0:4]), int(line[4:8])
        rows.append((Z, A - Z, float(mth)))
    return pd.DataFrame(rows, columns=["Z", "N", "mass_excess"])


def read_frdm2012() -> pd.DataFrame:
    df = pd.read_csv(DATA / "frdm2012_table.csv")
    return df[["Z", "N", "M_th"]].rename(columns={"M_th": "mass_excess"})


def _duflo_zuker(member: str) -> pd.DataFrame:
    """The Duflo-Zuker tables distributed by the AMDC.  Both give the atomic mass excess
    in MeV directly, in the format 'i5, i5, f10.x' with columns Z, A, mass excess."""
    with zipfile.ZipFile(RAW / "Duflo-Zuker-program.zip") as zf:
        text = zf.read(member).decode("latin-1")
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        try:
            Z, A, me = int(parts[0]), int(parts[1]), float(parts[2])
        except ValueError:
            continue
        rows.append((Z, A - Z, me))
    return pd.DataFrame(rows, columns=["Z", "N", "mass_excess"])


def dz_conversion_constants() -> tuple[float, float]:
    """The hydrogen and neutron mass excesses hard-coded in the Duflo-Zuker driver,
    read from the Fortran source rather than typed in here.  They differ from the AME2020
    values in the fifth decimal, which matters: converting the Duflo-Zuker binding-energy
    table with AME2020's constants leaves a residual offset growing with A, up to about
    11 keV, and using the model's own constants removes it."""
    src = (RAW / "duflo-zuker96.f").read_text(encoding="latin-1")
    m = re.search(r"exc\s*=\s*nz\*([\d.]+)\s*\+\s*nn\*([\d.]+)", src)
    return float(m.group(1)), float(m.group(2))


def read_dz28_rbf() -> pd.DataFrame:
    """DZ28 with the radial-basis-function correction and the Garvey-Kelson relations.

    Unlike the WS4 tables, this file publishes binding energies, so it is converted with
    the Duflo-Zuker driver's own conversion constants.  Reconstructing the plain DZ28
    column this way reproduces the separately published DZ28 mass-excess table to
    0.29 keV rms, which is what validates the conversion.
    """
    d_h, d_n = dz_conversion_constants()
    rows = []
    for line in (RAW / "dz28_rbf.txt").read_text(encoding="latin-1").splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) != 4:
            continue
        try:
            A, Z, _b_dz, b_rbf = (int(parts[0]), int(parts[1]),
                                  float(parts[2]), float(parts[3]))
        except ValueError:
            continue
        N = A - Z
        rows.append((Z, N, Z * d_h + N * d_n - b_rbf))
    return pd.DataFrame(rows, columns=["Z", "N", "mass_excess"])


def read_dz10() -> pd.DataFrame:
    return _duflo_zuker("du_zu_10.feb96")


def read_dz28() -> pd.DataFrame:
    return _duflo_zuker("du_zu_28.feb95")


def read_bw1936() -> pd.DataFrame:
    """The 1936 semi-empirical formula evaluated with its originally published
    coefficients, over the same (Z, N) grid the other model tables cover."""
    import ame
    import bethe_bacher as bb

    e20 = ame.read_ame("AME2020")
    u_c2, u_p_c2 = bb.scale_constants(e20)
    grid = read_frdm2012()[["Z", "N"]].copy()
    grid["mass_excess"] = bb.mass_excess_MeV(grid["Z"], grid["N"], u_c2, u_p_c2)
    return grid


SPECS = [
    ModelSpec("BW1936", "Bethe-Bacher (1936), original coefficients", 1936, "AME1993",
              0.001, "equation (185) of Rev. Mod. Phys. 8 (1936) 82"),
    ModelSpec("DZ10", "Duflo-Zuker (10 parameters, 1996)", 1996, "AME1995", 0.001,
              "du_zu_10.feb96 in Duflo-Zuker-program.zip (AMDC)"),
    ModelSpec("DZ28", "Duflo-Zuker (28 parameters, 1995)", 1995, "AME1993", 0.01,
              "du_zu_28.feb95 in Duflo-Zuker-program.zip (AMDC)"),
    ModelSpec("FRDM1992", "FRDM (1992)", 1995, "AME1993", 0.001,
              "mass-frdm95.dat (RIPL-3)"),
    ModelSpec("HFB-14", "HFB-14", 2007, "AME2003", 0.01, "hfb14-plain (BRUSLIB)"),
    ModelSpec("HFB-17", "HFB-17", 2009, "AME2003", 0.01, "hfb17-dat (BRUSLIB)"),
    ModelSpec("HFB-21", "HFB-21", 2010, "AME2003", 0.01, "hfb21-dat (BRUSLIB)"),
    ModelSpec("HFB-24", "HFB-24", 2013, "AME2012", 0.01, "hfb24-dat (BRUSLIB)"),
    ModelSpec("HFB-27*", "HFB-27*", 2013, "AME2012", 0.01, "hfb27-dat (BRUSLIB)"),
    ModelSpec("HFB-31", "HFB-31", 2016, "AME2012", 0.01, "hfb31-dat (BRUSLIB)"),
    ModelSpec("WS4", "WS4", 2014, "AME2012", 0.0001, "WS4.txt (imqmd.com)"),
    ModelSpec("WS4+RBF", "WS4 with radial-basis-function correction", 2014, "AME2012",
              0.0001, "WS4_RBF.txt (imqmd.com)"),
    ModelSpec("DZ28+RBF", "DZ28 with radial-basis-function and Garvey-Kelson corrections",
              2011, "AME2003", 0.001, "DZ28_RBF.txt (imqmd.com)"),
    ModelSpec("FRDM2012", "FRDM (2012)", 2016, "AME2003", 0.01,
              "Table A of arXiv:1508.06294"),
    ModelSpec("BSkG3", "BSkG3", 2023, "AME2020", 0.01, "bskg03-dat (BRUSLIB)"),
]

READERS = {
    "BW1936": read_bw1936,
    "DZ10": read_dz10,
    "DZ28": read_dz28,
    "FRDM1992": read_frdm1992,
    "FRDM2012": read_frdm2012,
    "HFB-14": read_hfb14,
    "HFB-17": lambda: _hfb(RAW / "hfb17.dat", 9),
    "HFB-21": lambda: _hfb(RAW / "hfb21.dat", 9),
    "HFB-24": lambda: _hfb(RAW / "hfb24.dat", 9),
    "HFB-27*": lambda: _hfb(RAW / "hfb27.dat", 9),
    "HFB-31": lambda: _hfb(RAW / "hfb31.dat", 9),
    "WS4": lambda: read_ws4(False),
    "WS4+RBF": lambda: read_ws4(True),
    "DZ28+RBF": read_dz28_rbf,
    "BSkG3": lambda: _hfb(RAW / "bskg3.dat", 9),
}


def load(key: str) -> pd.DataFrame:
    df = READERS[key]().dropna(subset=["mass_excess"])
    if df.duplicated(["Z", "N"]).any():
        raise ValueError(f"{key}: duplicated (Z,N) rows")
    return df.reset_index(drop=True)


if __name__ == "__main__":
    print(f"{'model':>10}  {'rows':>6}  {'Zmin':>4} {'Zmax':>4}  {'Amin':>4} {'Amax':>4}  "
          f"{'ME(O-16)':>9}")
    for spec in SPECS:
        d = load(spec.key)
        o16 = d[(d.Z == 8) & (d.N == 8)]["mass_excess"]
        A = d.Z + d.N
        print(f"{spec.key:>10}  {len(d):>6}  {d.Z.min():>4} {d.Z.max():>4}  "
              f"{A.min():>4} {A.max():>4}  "
              f"{o16.iloc[0] if len(o16) else float('nan'):>9.3f}")
