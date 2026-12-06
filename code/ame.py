#!/usr/bin/env python3
"""Read an Atomic Mass Evaluation mass table.

Each AME vintage ships its own Fortran format description in its own header, and the
format changed between vintages.  This module reads that description out of the file
being parsed and builds the column slices from it, so that no vintage is ever parsed
against another vintage's layout.

The one column that decides everything downstream is the measured/estimated flag.  The
evaluations mark a value derived from systematic trends by writing ``#`` in place of the
decimal point.  A nuclide whose mass-excess field carries ``#`` is an estimate, not a
measurement, and is excluded from every count and every residual in this task.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

# vintage -> (file name, publication year of the evaluation)
VINTAGES = {
    "AME1993": ("ame1993_mass_exp.mas93", 1993),
    "AME1995": ("ame1995_mass_exp.mas95", 1995),
    "AME2003": ("ame2003_mass.mas03", 2003),
    "AME2012": ("ame2012_mass.mas12", 2012),
    "AME2016": ("ame2016_mass16.txt", 2016),
    "AME2020": ("ame2020_mass.mas20.txt", 2020),
}

_FMT_ITEM = re.compile(r"(\d*)([aifx])(\d+)?(?:\.\d+)?", re.I)


@dataclass(frozen=True)
class Field:
    kind: str          # 'a', 'i', 'f' or 'x'
    start: int         # 0-based inclusive
    stop: int          # exclusive


def parse_fortran_format(spec: str) -> list[Field]:
    """Turn a Fortran format such as 'a1,i3,i5,1x,f11.3' into column slices."""
    fields: list[Field] = []
    pos = 0
    for token in spec.split(","):
        token = token.strip()
        m = _FMT_ITEM.fullmatch(token)
        if m is None:
            raise ValueError(f"cannot parse format item {token!r} in {spec!r}")
        repeat, kind, width = m.group(1), m.group(2).lower(), m.group(3)
        if kind == "x":
            # in 'nx' the leading number is the width, not a repeat count
            w = int(repeat) if repeat else 1
            fields.append(Field("x", pos, pos + w))
            pos += w
            continue
        n = int(repeat) if repeat else 1
        w = int(width)
        for _ in range(n):
            fields.append(Field(kind, pos, pos + w))
            pos += w
    return fields


def _read_format(lines: list[str]) -> list[Field]:
    for line in lines[:80]:
        if "format" in line and ":" in line and re.search(r"\b[aif]\d", line):
            spec = line.split(":", 1)[1].strip()
            return parse_fortran_format(spec)
    raise ValueError("no Fortran format description found in header")


def _data_start(lines: list[str]) -> int:
    """Index of the first data line: two lines past the column-title line."""
    for i, line in enumerate(lines[:80]):
        if line.lstrip("01 ").startswith("N-Z") and "MASS EXCESS" in line:
            return i + 2
    raise ValueError("no column-title line found")


def _number(text: str) -> tuple[float | None, bool]:
    """Parse one AME numeric field.

    Returns ``(value, estimated)``.  ``#`` replaces the decimal point in a value
    estimated from systematic trends; ``*`` means the quantity is not calculable.
    """
    s = text.strip()
    if not s or s == "*":
        return None, False
    estimated = "#" in s
    s = s.replace("#", ".")
    try:
        return float(s), estimated
    except ValueError:
        return None, estimated


def read_ame(vintage: str) -> pd.DataFrame:
    """Read one AME vintage into a frame with one row per nuclide.

    Columns: ``Z``, ``N``, ``A``, ``element``, ``mass_excess`` (MeV),
    ``sigma`` (MeV), ``measured`` (bool).
    """
    name, year = VINTAGES[vintage]
    text = (RAW / name).read_text(encoding="latin-1")
    lines = text.splitlines()
    fields = _read_format(lines)
    start = _data_start(lines)

    # field order in every vintage: cc, N-Z, N, Z, A, [1x], el, o, [1x], mass, unc, ...
    value_fields = [f for f in fields if f.kind != "x"]
    f_N, f_Z, f_A = value_fields[2], value_fields[3], value_fields[4]
    f_el = value_fields[5]
    f_me, f_unc = value_fields[7], value_fields[8]
    # the atomic mass is printed in micro-u, split across an integer field and a
    # fractional one; every vintage puts them at the same two positions
    f_am_int, f_am_frac = value_fields[14], value_fields[15]

    rows = []
    unclassified = 0
    for line in lines[start:]:
        if not line.strip():
            continue
        try:
            Z = int(line[f_Z.start:f_Z.stop])
            N = int(line[f_N.start:f_N.stop])
            A = int(line[f_A.start:f_A.stop])
        except ValueError:
            continue
        me, est = _number(line[f_me.start:f_me.stop])
        unc, _ = _number(line[f_unc.start:f_unc.stop])
        if me is None:
            unclassified += 1
            continue
        try:
            # the integer field carries whole atomic mass units, the fractional field
            # carries micro-u; they are not two halves of one number
            am = (float(line[f_am_int.start:f_am_int.stop])
                  + float(line[f_am_frac.start:f_am_frac.stop].replace("#", ".")) / 1e6)
        except ValueError:
            am = np.nan
        rows.append((Z, N, A, line[f_el.start:f_el.stop].strip(),
                     me / 1000.0, (unc or np.nan) / 1000.0, not est, am))

    df = pd.DataFrame(rows, columns=["Z", "N", "A", "element",
                                     "mass_excess", "sigma", "measured",
                                     "atomic_mass_u"])
    df.attrs["vintage"] = vintage
    df.attrs["year"] = year
    df.attrs["file"] = name
    df.attrs["unparsable_rows"] = unclassified
    if (df["Z"] + df["N"] != df["A"]).any():
        bad = int((df["Z"] + df["N"] != df["A"]).sum())
        raise ValueError(f"{vintage}: {bad} rows where Z+N != A - column slices are wrong")
    if df.duplicated(["Z", "N"]).any():
        dup = int(df.duplicated(["Z", "N"]).sum())
        raise ValueError(f"{vintage}: {dup} duplicated (Z,N) rows")
    return df


def load_all() -> dict[str, pd.DataFrame]:
    return {v: read_ame(v) for v in VINTAGES}


if __name__ == "__main__":
    print(f"{'vintage':>8}  {'rows':>6}  {'measured':>9}  {'estimated':>10}  "
          f"{'meas Z,N>=8':>12}  {'sigma<100keV':>13}  {'unparsable':>10}")
    for v in VINTAGES:
        d = read_ame(v)
        cut = d[(d["Z"] >= 8) & (d["N"] >= 8) & d["measured"]]
        prec = cut[cut["sigma"] < 0.100]
        print(f"{v:>8}  {len(d):>6}  {int(d['measured'].sum()):>9}  "
              f"{int((~d['measured']).sum()):>10}  {len(cut):>12}  {len(prec):>13}  "
              f"{d.attrs['unparsable_rows']:>10}")
