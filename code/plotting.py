#!/usr/bin/env python3
"""Shared figure style.

Model families rather than individual models carry the colour, because thirteen
distinguishable hues do not exist; family is also the grouping the comparison is about.
Every family additionally carries its own line style and marker, so the figures survive
being printed in grey and being read by someone who does not see colour differences.

The six hues are the categorical slots of the project's validated palette; the adjacent
pairs clear the colour-vision-deficiency separation floor, and every series is
additionally labelled, so identity is never carried by colour alone.
"""
from __future__ import annotations

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SOFT = "#52514e"

FAMILY = {
    "five-parameter formula": dict(color="#52514e", ls=(0, (1, 1.5)), marker="."),
    "Duflo-Zuker":            dict(color="#4a3aa7", ls=(0, (5, 2)),   marker="s"),
    "FRDM":                   dict(color="#2a78d6", ls="-",           marker="o"),
    "Skyrme-HFB":             dict(color="#1baf7a", ls=(0, (3, 1, 1, 1)), marker="^"),
    "Weizsaecker-Skyrme":     dict(color="#eb6834", ls=(0, (6, 1, 1, 1)), marker="D"),
    "learned correction":     dict(color="#008300", ls=(0, (1, 1)),   marker="v"),
}

# Within a family the hue is shared, so each member is separated by its own dash
# pattern and marker.  Two models of the same family drawn with the same line are
# indistinguishable, which is a defect, not a shorthand.
VARIANT = {
    "FRDM1992": dict(ls=(0, (5, 1.6)), marker="o"),
    "FRDM2012": dict(ls="-", marker="P"),
    "DZ10":     dict(ls=(0, (1, 1.4)), marker="*"),
    "DZ28":     dict(ls=(0, (5, 2)), marker="s"),
    "HFB-14":   dict(ls=(0, (1, 1.4)), marker="<"),
    "HFB-17":   dict(ls=(0, (4, 1.4)), marker=">"),
    "HFB-21":   dict(ls=(0, (6, 1.4, 1, 1.4)), marker="X"),
    "HFB-24":   dict(ls=(0, (3, 1, 1, 1)), marker="^"),
    "HFB-27*":  dict(ls=(0, (2, 1)), marker="p"),
    "HFB-31":   dict(ls=(0, (7, 1.5)), marker="h"),
    "BSkG3":    dict(ls="-", marker="8"),
    "WS4":      dict(ls=(0, (6, 1, 1, 1)), marker="D"),
    "WS4+RBF":  dict(ls=(0, (1, 1)), marker="v"),
    "DZ28+RBF": dict(ls=(0, (3, 1, 1, 1, 1, 1)), marker="d"),
    "SEMF":     dict(ls=(0, (1, 1.5)), marker="."),
    "BW1936":   dict(ls=(0, (2, 2)), marker="P"),
}

OF_MODEL = {
    "SEMF": "five-parameter formula",
    "BW1936": "five-parameter formula",
    "DZ10": "Duflo-Zuker", "DZ28": "Duflo-Zuker",
    "FRDM1992": "FRDM", "FRDM2012": "FRDM",
    "HFB-14": "Skyrme-HFB", "HFB-17": "Skyrme-HFB", "HFB-21": "Skyrme-HFB",
    "HFB-24": "Skyrme-HFB", "HFB-27*": "Skyrme-HFB", "HFB-31": "Skyrme-HFB",
    "BSkG3": "Skyrme-HFB",
    "WS4": "Weizsaecker-Skyrme",
    "WS4+RBF": "learned correction",
    "DZ28+RBF": "learned correction",
}


def style(model: str) -> dict:
    st = dict(FAMILY[OF_MODEL[model]])
    st.update(VARIANT.get(model, {}))
    return st


def setup() -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.size": 9,
        "font.family": "serif",
        "axes.labelcolor": INK,
        "axes.edgecolor": INK_SOFT,
        "axes.linewidth": 0.6,
        "axes.grid": True,
        "grid.color": "#d8d7d2",
        "grid.linewidth": 0.5,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.frameon": False,
        "legend.fontsize": 7.5,
        "lines.linewidth": 1.4,
        "lines.markersize": 4.0,
    })
