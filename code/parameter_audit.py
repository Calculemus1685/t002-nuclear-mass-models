#!/usr/bin/env python3
"""Count the adjustable constants each mass model carries.

Wherever a model's own distributed source or table header enumerates its constants, the
count is made mechanically from that file, so that it can be rechecked line by line.
Where the count exists only in the model's paper, it is entered here from the paper with
the sentence it came from, and the file it was read in is named.

The four columns are those fixed in METHOD.md 1.2:

  P_mass    adjusted by fitting to measured masses
  P_other   adjusted by fitting to something else (fission barriers, charge radii,
            nuclear-matter or neutron-matter properties)
  P_fixed   appears in the formula, held fixed here, but itself the result of a fit
            somewhere else
  P_struct  a structural choice carrying a number: expansion order, basis size,
            number of deformation degrees of freedom, number of hidden units

Headline P = P_mass + P_other + P_fixed.  P_struct is reported beside it and never
folded in.  The authors' own count is carried in its own field and never replaced.

Writes ``results/parameters.json``.
"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RESULTS = ROOT / "results"


# ----------------------------------------------------------- mechanical counts
def count_dz10() -> dict:
    """The ten constants of the Duflo-Zuker 10-parameter formula sit in one Fortran
    DATA statement in the source the AMDC and RIPL-3 distribute."""
    src = (RAW / "duflo-zuker96.f").read_text(encoding="latin-1")
    m = re.search(r"data b/(.*?)/", src, re.S)
    values = [float(v) for v in m.group(1).replace("&", "").replace("\n", "").split(",")
              if v.strip()]
    # the mass-excess conversion in the driver: exc = nz*7.28903 + nn*8.07138 - e
    conv = re.search(r"exc\s*=\s*nz\*([\d.]+)\s*\+\s*nn\*([\d.]+)", src)
    return {
        "values": values,
        "n_values": len(values),
        "conversion_constants": [float(conv.group(1)), float(conv.group(2))],
        "source_line": "data b/... in duflo-zuker96.f",
    }


def count_dz31() -> dict:
    """The 31-parameter Duflo-Zuker version.  The DATA statement holds 33 slots, two of
    which are exactly zero; the source says so itself."""
    with zipfile.ZipFile(RAW / "Duflo-Zuker-program.zip") as zf:
        src = zf.read("dz31.f").decode("latin-1")
    m = re.search(r"data a/(.*?)/", src, re.S)
    values = [float(v) for v in m.group(1).replace("&", "").replace("\n", "").split(",")
              if v.strip()]
    zeros = [i + 1 for i, v in enumerate(values) if v == 0.0]
    note = re.search(r"c\s*Data=(\d+)\s*RMS=\s*([\d.]+)", src)
    return {
        "n_slots": len(values),
        "zero_slots": zeros,
        "n_nonzero": len(values) - len(zeros),
        "source_comment_fit": (f"Data={note.group(1)} RMS={note.group(2)}"
                               if note else None),
        "source_line": "data a/... in dz31.f",
    }


def count_ws4() -> dict:
    """WS4 prints its own constants at the head of the table it distributes: ten in the
    macroscopic block, seven in the single-particle block (three of them integer
    switches), five in the correction block."""
    text = (RAW / "ws4.txt").read_text(encoding="latin-1")
    blocks = []
    lines = text.splitlines()
    for i, line in enumerate(lines[:30]):
        names = [n.strip() for n in line.split(",") if n.strip()]
        if len(names) < 4 or not all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", n)
                                     for n in names):
            continue
        values = lines[i + 1].split()
        if len(values) != len(names):
            continue                       # a column-title line, not a constants block
        try:
            floats = [float(v) for v in values]
        except ValueError:
            continue
        integers = [n for n, v in zip(names, floats) if v == int(v) and abs(v) < 10]
        blocks.append({"names": names, "values": floats, "n": len(names),
                       "integer_valued": integers})
    return {
        "blocks": blocks,
        "n_named_constants": sum(b["n"] for b in blocks),
        "n_integer_valued": sum(len(b["integer_valued"]) for b in blocks),
        "source_line": "header block of WS4.txt",
    }


# ------------------------------------- counts that exist only in a model's own paper
# Each entry records what the paper says, and every field is filled only from a source
# that was actually retrieved.  Where a source was not retrieved the field is None and
# the model is marked not reproducible.
PAPER_COUNTS_PATH = ROOT / "data" / "paper_parameter_counts.json"


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    payload = {
        "mechanical": {
            "DZ10": count_dz10(),
            "DZ31": count_dz31(),
            "WS4": count_ws4(),
        },
    }
    if PAPER_COUNTS_PATH.exists():
        payload["from_papers"] = json.loads(PAPER_COUNTS_PATH.read_text())
    (RESULTS / "parameters.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload["mechanical"], indent=2))


if __name__ == "__main__":
    main()
