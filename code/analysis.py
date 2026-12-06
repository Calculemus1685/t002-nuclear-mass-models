#!/usr/bin/env python3
"""The analysis: what each mass model cost in adjusted numbers and what it bought.

Produces, under the conventions fixed in METHOD.md:

  results/vintages.json       N per evaluation vintage, under two conventions
  results/semf_fits.json      five-parameter refits, one per vintage, and their residuals
  results/model_residuals.json  per model: in-sample and out-of-sample rms, counts
  results/distance.json       residuals binned by distance from the measured frontier
  results/drift.json          how much the evaluated masses themselves moved

Every number in the draft comes from one of these files.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

import ame
import models
import semf

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

ZN_CUT = 8          # METHOD 3.2: Z >= 8 and N >= 8 throughout
SIGMA_PRECISE = 0.100   # MeV, the alternative N convention of METHOD 2.3
FRONTIERS = ["AME1993", "AME2003", "AME2012", "AME2016"]


# --------------------------------------------------------------------------- helpers
def cut(df: pd.DataFrame) -> pd.DataFrame:
    return df[(df["Z"] >= ZN_CUT) & (df["N"] >= ZN_CUT)]


def rms(x) -> float:
    x = np.asarray(x, dtype=float)
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else float("nan")


def key(df: pd.DataFrame) -> pd.Index:
    return pd.MultiIndex.from_arrays([df["Z"], df["N"]])


# ------------------------------------------------------------------- N per vintage
def vintage_table(evals: dict[str, pd.DataFrame]) -> list[dict]:
    out = []
    for name, df in evals.items():
        meas = cut(df[df["measured"]])
        prec = meas[meas["sigma"] < SIGMA_PRECISE]
        w = 1.0 / np.clip(meas["sigma"].to_numpy(), 1e-6, None) ** 2
        out.append({
            "vintage": name,
            "year": df.attrs["year"],
            "file": df.attrs["file"],
            "rows_total": int(len(df)),
            "measured_all": int(df["measured"].sum()),
            "estimated_all": int((~df["measured"]).sum()),
            "N1_measured_ZN8": int(len(meas)),
            "N2_measured_ZN8_sigma_lt_100keV": int(len(prec)),
            "effective_sample_size": float(w.sum() / w.max()),
            "unparsable_rows": int(df.attrs["unparsable_rows"]),
        })
    return out


# --------------------------------------------------------- five-parameter refits
def semf_series(evals: dict[str, pd.DataFrame]) -> dict:
    d_h, d_n = semf.mass_excess_offsets(evals["AME2020"])
    latest = cut(evals["AME2020"])
    latest = latest[latest["measured"]].set_index(key(latest[latest["measured"]]))

    out = {"D_H_MeV": d_h, "D_n_MeV": d_n, "fits": []}
    for name, df in evals.items():
        train = cut(df[df["measured"]])
        coeffs = semf.fit(train["Z"], train["N"], train["mass_excess"], d_h, d_n)

        # in-sample residual, against this vintage's own values
        pred = semf.mass_excess(train["Z"], train["N"], coeffs, d_h, d_n)
        r_own = pred - train["mass_excess"].to_numpy()

        # the prediction test of METHOD 4, both sets scored against AME2020
        trained = set(zip(train["Z"], train["N"]))
        idx2020 = latest.index
        is_in = np.array([(z, n) in trained for z, n in idx2020])
        pred20 = semf.mass_excess(latest["Z"], latest["N"], coeffs, d_h, d_n)
        r20 = pred20 - latest["mass_excess"].to_numpy()

        # the same fixed test sets the model tables are scored on
        frontier = {}
        for v in FRONTIERS:
            dv = cut(evals[v])
            known_v = set(zip(dv.loc[dv["measured"], "Z"], dv.loc[dv["measured"], "N"]))
            sel = np.array([(z, n) not in known_v for z, n in idx2020])
            frontier[v] = {
                "n": int(sel.sum()),
                "rms": rms(r20[sel]),
                "out_of_sample": bool(evals[v].attrs["year"] >= df.attrs["year"]),
            }

        out["fits"].append({
            "frontier_sets": frontier,
            "vintage": name,
            "year": df.attrs["year"],
            "n_train": int(len(train)),
            "coefficients_MeV": coeffs,
            "rms_in_own_vintage": rms(r_own),
            "n_in_sample_2020": int(is_in.sum()),
            "rms_in_sample_2020": rms(r20[is_in]),
            "n_out_of_sample_2020": int((~is_in).sum()),
            "rms_out_of_sample_2020": rms(r20[~is_in]),
        })
    return out


# ------------------------------------------------------------- per-model residuals
def model_table(evals: dict[str, pd.DataFrame]) -> list[dict]:
    ame2020 = cut(evals["AME2020"])
    ame2020 = ame2020[ame2020["measured"]].copy()
    ame2020["k"] = list(zip(ame2020["Z"], ame2020["N"]))
    m2020 = ame2020.set_index("k")

    out = []
    for spec in models.SPECS:
        table = cut(models.load(spec.key)).copy()
        table["k"] = list(zip(table["Z"], table["N"]))
        table = table.set_index("k")

        common = m2020.index.intersection(table.index)
        exp = m2020.loc[common]
        th = table.loc[common, "mass_excess"]
        resid = (th - exp["mass_excess"]).to_numpy()

        v = spec.fit_vintage
        vint = cut(evals[v])
        measured_then = set(zip(vint.loc[vint["measured"], "Z"],
                                vint.loc[vint["measured"], "N"]))
        is_in = np.array([k in measured_then for k in common])

        sig = exp["sigma"].to_numpy()
        w = 1.0 / np.clip(sig, 1e-6, None) ** 2
        big = sig > 1.0

        rec = {
            "model": spec.key,
            "label": spec.label,
            "table_year": spec.year,
            "fit_vintage": v,
            "fit_vintage_year": evals[v].attrs["year"],
            "rounding_MeV": spec.rounding,
            "source": spec.source,
            "n_table_rows": int(len(models.load(spec.key))),
            "n_table_rows_ZN8": int(len(table)),
            "n_compared": int(len(common)),
            "rms_all_2020": rms(resid),
            "rms_weighted_all_2020": float(np.sqrt(np.sum(w * resid ** 2) / np.sum(w))),
            "n_sigma_gt_1MeV": int(big.sum()),
            "rms_excluding_sigma_gt_1MeV": rms(resid[~big]),
            "n_in_sample": int(is_in.sum()),
            "rms_in_sample": rms(resid[is_in]),
            "n_out_of_sample": int((~is_in).sum()),
            "rms_out_of_sample": rms(resid[~is_in]),
            "mean_resid_in_sample": float(np.mean(resid[is_in])) if is_in.any() else None,
            "mean_resid_out_of_sample": (float(np.mean(resid[~is_in]))
                                         if (~is_in).any() else None),
            "quantisation_floor_MeV": spec.rounding / np.sqrt(12.0),
        }
        rec["ratio_out_over_in"] = (rec["rms_out_of_sample"] / rec["rms_in_sample"]
                                    if rec["n_in_sample"] and rec["n_out_of_sample"]
                                    else None)
        out.append(rec)
    return out


# ------------------------------------------------- residuals vs distance from data
def distance_bins(evals: dict[str, pd.DataFrame]) -> list[dict]:
    """Residual rms as a function of how far a nuclide sits, along its isotopic chain,
    from the nearest nuclide that was already measured when the model was calibrated."""
    ame2020 = cut(evals["AME2020"])
    ame2020 = ame2020[ame2020["measured"]].copy()
    ame2020["k"] = list(zip(ame2020["Z"], ame2020["N"]))
    m2020 = ame2020.set_index("k")

    edges = [0, 1, 2, 3, 5, 8, 100]
    out = []
    for spec in models.SPECS:
        table = cut(models.load(spec.key)).copy()
        table["k"] = list(zip(table["Z"], table["N"]))
        table = table.set_index("k")
        common = m2020.index.intersection(table.index)
        exp = m2020.loc[common]
        resid = (table.loc[common, "mass_excess"] - exp["mass_excess"]).to_numpy()

        vint = cut(evals[spec.fit_vintage])
        known = vint[vint["measured"]]
        by_Z: dict[int, np.ndarray] = {
            int(z): np.sort(g["N"].to_numpy()) for z, g in known.groupby("Z")
        }

        dist = np.empty(len(common), dtype=float)
        for i, (z, n) in enumerate(common):
            ns = by_Z.get(int(z))
            dist[i] = np.min(np.abs(ns - n)) if ns is not None and len(ns) else np.inf

        for lo, hi in zip(edges[:-1], edges[1:]):
            sel = (dist >= lo) & (dist < hi)
            if not sel.any():
                continue
            out.append({
                "model": spec.key,
                "fit_vintage": spec.fit_vintage,
                "distance_lo": lo,
                "distance_hi": hi if hi < 100 else None,
                "n": int(sel.sum()),
                "rms": rms(resid[sel]),
            })
    return out


# ---------------------------------------------- how much the evaluations themselves moved
def evaluation_drift(evals: dict[str, pd.DataFrame]) -> list[dict]:
    ame2020 = cut(evals["AME2020"])
    ame2020 = ame2020[ame2020["measured"]].copy()
    ame2020["k"] = list(zip(ame2020["Z"], ame2020["N"]))
    m2020 = ame2020.set_index("k")

    out = []
    for name, df in evals.items():
        if name == "AME2020":
            continue
        d = cut(df[df["measured"]]).copy()
        d["k"] = list(zip(d["Z"], d["N"]))
        d = d.set_index("k")
        common = m2020.index.intersection(d.index)
        delta = (m2020.loc[common, "mass_excess"] - d.loc[common, "mass_excess"]).to_numpy()
        sig_then = d.loc[common, "sigma"].to_numpy()
        weak = sig_then > 0.100          # poorly measured at the earlier vintage
        out.append({
            "vintage": name,
            "year": df.attrs["year"],
            "n_common_with_2020": int(len(common)),
            "rms_shift_MeV": rms(delta),
            "median_abs_shift_MeV": float(np.median(np.abs(delta))),
            "max_abs_shift_MeV": float(np.max(np.abs(delta))),
            "n_shift_gt_100keV": int((np.abs(delta) > 0.100).sum()),
            "n_sigma_then_gt_100keV": int(weak.sum()),
            "rms_shift_excluding_weak_MeV": rms(delta[~weak]),
        })
    return out



# ------------------------------------------------ the same test set for every model


def frontier_table(evals: dict[str, pd.DataFrame]) -> list[dict]:
    """The out-of-sample comparison of METHOD 4, but with the test set held fixed.

    A model's own out-of-sample set depends on when the model was built, so the ratios in
    ``model_residuals.json`` are not directly comparable between models: an early model is
    tested on six hundred nuclides and a late one on seventy, and those are different
    nuclides.  Here every model is scored on the same four sets

        T(V) = measured in AME2020, not measured in V

    and each row records whether that set was inside the model's own fit set, so a reader
    can see which comparisons are predictions and which are not.
    """
    ame2020 = cut(evals["AME2020"])
    ame2020 = ame2020[ame2020["measured"]].copy()
    ame2020["k"] = list(zip(ame2020["Z"], ame2020["N"]))
    m2020 = ame2020.set_index("k")

    sets = {}
    for v in FRONTIERS:
        d = cut(evals[v])
        known = set(zip(d.loc[d["measured"], "Z"], d.loc[d["measured"], "N"]))
        sets[v] = {k for k in m2020.index if k not in known}

    out = []
    for spec in models.SPECS:
        table = cut(models.load(spec.key)).copy()
        table["k"] = list(zip(table["Z"], table["N"]))
        table = table.set_index("k")
        fit_year = evals[spec.fit_vintage].attrs["year"]
        for v in FRONTIERS:
            common = table.index.intersection(pd.Index(sorted(sets[v])))
            if len(common) == 0:
                continue
            resid = (table.loc[common, "mass_excess"]
                     - m2020.loc[common, "mass_excess"]).to_numpy()
            out.append({
                "model": spec.key,
                "test_set": v,
                "test_set_size": len(sets[v]),
                "n_covered_by_model": int(len(common)),
                "rms": rms(resid),
                "mean": float(np.mean(resid)),
                "out_of_sample": bool(evals[v].attrs["year"] >= fit_year),
                "fit_vintage": spec.fit_vintage,
            })
    return out


def valley_bins(evals: dict[str, pd.DataFrame]) -> list[dict]:
    """Residuals binned by neutron excess relative to the most bound isotope of the
    element, D = N - N_beta(Z).

    N_beta(Z) is taken from AME2020 as the neutron number that maximises the binding
    energy per nucleon among the measured isotopes of that element,

        B(Z, N) = Z * D_H + N * D_n - ME(Z, N),

    with D_H and D_n the hydrogen and neutron mass excesses.  Minimising the mass excess
    per nucleon instead would not do: for lead it selects A = 198 and for uranium
    A = 218, both far on the proton-rich side of stability, because the mass excess falls
    with decreasing A quite apart from how tightly the nucleus is bound."""
    ame2020 = cut(evals["AME2020"])
    ame2020 = ame2020[ame2020["measured"]].copy()
    ame2020["k"] = list(zip(ame2020["Z"], ame2020["N"]))
    m2020 = ame2020.set_index("k")

    d_h, d_n = semf.mass_excess_offsets(evals["AME2020"])
    nbeta = {}
    for z, g in ame2020.groupby("Z"):
        b_per_a = ((g["Z"] * d_h + g["N"] * d_n - g["mass_excess"])
                   / (g["Z"] + g["N"]))
        nbeta[int(z)] = int(g.loc[b_per_a.idxmax(), "N"])

    edges = [-100, -6, -3, 0, 3, 6, 10, 100]
    out = []
    for spec in models.SPECS:
        table = cut(models.load(spec.key)).copy()
        table["k"] = list(zip(table["Z"], table["N"]))
        table = table.set_index("k")
        common = m2020.index.intersection(table.index)
        resid = (table.loc[common, "mass_excess"]
                 - m2020.loc[common, "mass_excess"]).to_numpy()
        D = np.array([n - nbeta[int(z)] for z, n in common], dtype=float)
        for lo, hi in zip(edges[:-1], edges[1:]):
            sel = (D >= lo) & (D < hi)
            if sel.sum() < 5:
                continue
            out.append({
                "model": spec.key,
                "D_lo": lo if lo > -100 else None,
                "D_hi": hi if hi < 100 else None,
                "n": int(sel.sum()),
                "rms": rms(resid[sel]),
            })
    return out


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    evals = ame.load_all()

    payloads = {
        "vintages.json": vintage_table(evals),
        "semf_fits.json": semf_series(evals),
        "model_residuals.json": model_table(evals),
        "distance.json": distance_bins(evals),
        "drift.json": evaluation_drift(evals),
        "frontier.json": frontier_table(evals),
        "valley.json": valley_bins(evals),
    }
    for name, payload in payloads.items():
        (RESULTS / name).write_text(json.dumps(payload, indent=2) + "\n")
        print(f"wrote results/{name}")


if __name__ == "__main__":
    main()
