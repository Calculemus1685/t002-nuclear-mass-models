#!/usr/bin/env python3
"""Extract the FRDM(2012) mass table from the authors' own arXiv source package.

The table published as Table A of Moeller, Sierk, Ichikawa & Sagawa,
At. Data Nucl. Data Tables 109-110 (2016) 1, is carried inside the LaTeX file of
arXiv:1508.06294 as a tabular.  Rows are grouped into blocks headed by

    \\multicolumn{17}{l}{{\\mib Z\\/} {\\bf =   8 (O) }}

and each row is

    \\hspace*{-0.12in}  <N>  & \\hspace*{-0.12in}  <A>   then sixteen \\ha $value$ cells

in the column order given by the table head:
eps2 eps3 eps4 eps6 beta2 beta3 beta4 beta6 E_sp E_mic E_bind M_th M_exp sigma_exp
E_mic_FL M_th_FL.

Writes ``data/frdm2012_table.csv``.
"""
from __future__ import annotations

import csv
import hashlib
import re
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARBALL = ROOT / "data" / "raw" / "frdm2012_arxiv_1508.06294.tar.gz"
OUT = ROOT / "data" / "frdm2012_table.csv"

COLS = ["eps2", "eps3", "eps4", "eps6", "beta2", "beta3", "beta4", "beta6",
        "E_sp", "E_mic", "E_bind", "M_th", "M_exp", "sigma_exp",
        "E_mic_FL", "M_th_FL"]

RE_ZBLOCK = re.compile(r"\\mib\s+Z\\/\}\s*\{\\bf\s*=\s*(\d+)")
RE_INT = re.compile(r"\\hspace\*\{[^}]*\}\s*(-?\d+)\s*$")
RE_HA = re.compile(r"\\ha\s*(.*?)\$\s*$")


def read_tex() -> str:
    with tarfile.open(TARBALL) as tf:
        member = next(m for m in tf.getmembers() if m.name.endswith(".tex"))
        data = tf.extractfile(member).read()
    return data.decode("latin-1")


def parse(tex: str) -> list[dict]:
    rows: list[dict] = []
    Z = None
    pending: list[int] = []     # the N and A of the row being read
    cells: list[str] = []
    for line in tex.splitlines():
        m = RE_ZBLOCK.search(line)
        if m:
            Z = int(m.group(1))
            pending, cells = [], []
            continue
        if Z is None:
            continue
        m = RE_INT.search(line)
        if m and "\\ha" not in line:
            if len(pending) == 2:       # a new row started before the old one closed
                pending, cells = [], []
            pending.append(int(m.group(1)))
            continue
        m = RE_HA.match(line.strip())
        if m and len(pending) == 2:
            cells.append(m.group(1).strip())
            continue
        if line.strip().startswith("\\\\") and len(pending) == 2 and len(cells) == 16:
            rec = {"Z": Z, "N": pending[0], "A": pending[1]}
            for name, raw in zip(COLS, cells):
                rec[name] = float(raw) if raw not in ("", "-") else None
            rows.append(rec)
            pending, cells = [], []
    return rows


def main() -> None:
    tex = read_tex()
    rows = parse(tex)
    if not rows:
        raise SystemExit("no rows extracted - the source layout is not what was expected")
    bad = [r for r in rows if r["Z"] + r["N"] != r["A"]]
    if bad:
        raise SystemExit(f"{len(bad)} rows where Z+N != A; first: {bad[0]}")
    seen = {(r["Z"], r["N"]) for r in rows}
    if len(seen) != len(rows):
        raise SystemExit(f"{len(rows) - len(seen)} duplicated (Z,N) rows")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["Z", "N", "A"] + COLS)
        w.writeheader()
        w.writerows(rows)

    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    n_exp = sum(1 for r in rows if r["M_exp"] is not None)
    print(f"rows extracted        : {len(rows)}")
    print(f"with an M_exp value   : {n_exp}")
    print(f"Z range               : {min(r['Z'] for r in rows)}-{max(r['Z'] for r in rows)}")
    print(f"A range               : {min(r['A'] for r in rows)}-{max(r['A'] for r in rows)}")
    print(f"written               : {OUT}  sha256 {digest[:16]}...")


if __name__ == "__main__":
    main()
