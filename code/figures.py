#!/usr/bin/env python3
"""Every figure in the paper.  Run after code/analysis.py."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ame       # noqa: E402
import models    # noqa: E402
import plotting  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FIGS = RESULTS / "figures"

# the models drawn in the concrete-case figure: one per family, plus the pair that
# differ only by the learned correction
CHAIN_MODELS = ["FRDM1992", "DZ28", "FRDM2012", "HFB-24", "WS4", "WS4+RBF"]

# the two controlled pairs: same base model, with and without the learned correction
PAIRS = [("WS4", "WS4+RBF"), ("DZ28", "DZ28+RBF")]

# the 1936 formula sits sixty years before everything else and two orders of magnitude
# above it in residual; drawn on the same axes it compresses the rest into a corner.  It
# has its own figure and its own section.
EXCLUDE_FROM_TIMELINE = {"BW1936"}

# hand-placed labels: four models sit within two units of P = 30 and their labels
# collide if they are all centred under their marker
YEAR_LABEL_OFFSET = {
    "DZ28":     (-5, -1, "right"),
    "FRDM1992": (5, -6, "left"),
    "DZ10":     (5, -1, "left"),
    "HFB-14":   (-3, 6, "center"),
    "HFB-17":   (-5, -9, "right"),
    "HFB-21":   (0, 7, "center"),
    "HFB-24":   (-6, -2, "right"),
    "HFB-27*":  (-4, -10, "right"),
    "HFB-31":   (5, 4, "left"),
    "WS4":      (6, -2, "left"),
    "WS4+RBF":  (6, -2, "left"),
    "DZ28+RBF": (-6, -2, "right"),
    "FRDM2012": (4, -9, "left"),
}

LABEL_OFFSET = {
    "SEMF":     (0, -12, "center"),
    "DZ10":     (0, -12, "center"),
    "WS4":      (0, -12, "center"),
    "DZ28":     (0, -13, "center"),
    "HFB-17":   (-7, -3, "right"),
    "HFB-21":   (7, -9, "left"),
    "FRDM1992": (7, 3, "left"),
    "FRDM2012": (7, -4, "left"),
    "WS4+RBF":  (-7, -12, "right"),
    "DZ28+RBF": (9, 1, "left"),
}


def load(name: str):
    return json.loads((RESULTS / name).read_text())


# ------------------------------------------------------------------ figure 1
def fig_calcium(evals) -> None:
    """One named chain, its measurements, and every model drawn over them."""
    Z, ELEMENT = 20, "Ca"
    e20, e12 = evals["AME2020"], evals["AME2012"]
    obs = e20[(e20.Z == Z) & e20.measured & (e20.N >= 8)].sort_values("N")
    known12 = set(e12.loc[e12.measured & (e12.Z == Z), "N"])
    frontier = max(known12)

    fig, (ax0, ax1) = plt.subplots(
        2, 1, figsize=(6.6, 6.0), sharex=True,
        gridspec_kw=dict(height_ratios=[1.0, 1.15], hspace=0.08))

    ax0.errorbar(obs.N, obs.mass_excess, yerr=obs.sigma, fmt="o", ms=4.5,
                 color=plotting.INK, ecolor=plotting.INK, elinewidth=1.0,
                 capsize=2, zorder=5, label="measured (AME2020)")
    for key in CHAIN_MODELS:
        d = models.load(key)
        d = d[(d.Z == Z) & (d.N >= obs.N.min()) & (d.N <= obs.N.max())].sort_values("N")
        st = plotting.style(key)
        ax0.plot(d.N, d.mass_excess, color=st["color"], ls=st["ls"], lw=1.2,
                 alpha=0.9, zorder=3)
    ax0.set_ylabel("atomic mass excess  (MeV)")
    ax0.legend(loc="lower left")

    for key in CHAIN_MODELS:
        d = models.load(key)
        d = d[d.Z == Z].set_index("N")
        common = obs[obs.N.isin(d.index)]
        resid = d.loc[common.N, "mass_excess"].to_numpy() - common.mass_excess.to_numpy()
        st = plotting.style(key)
        ax1.plot(common.N, resid, color=st["color"], ls=st["ls"],
                 marker=st["marker"], ms=3.6, lw=1.2, label=key)
    ax1.axhline(0.0, color=plotting.INK, lw=0.8)
    ax1.set_xlabel(f"neutron number $N$   (element {ELEMENT}, $Z={Z}$)")
    ax1.set_ylabel("model $-$ measurement  (MeV)")
    ax1.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.17))
    ax1.set_xticks(range(int(obs.N.min()), int(obs.N.max()) + 1, 2))

    for ax in (ax0, ax1):
        ax.axvspan(frontier + 0.5, obs.N.max() + 0.6, color="#eda100", alpha=0.16, lw=0)
    n_new = int((obs.N > frontier).sum())
    lo, hi = ax0.get_ylim()
    ax0.annotate(f"first measured after AME2012\n({n_new} nuclides)",
                 xy=(frontier + 1.2, lo + 0.80 * (hi - lo)),
                 xytext=(frontier - 9.5, lo + 0.86 * (hi - lo)),
                 fontsize=7.5, color=plotting.INK_SOFT,
                 arrowprops=dict(arrowstyle="->", color=plotting.INK_SOFT, lw=0.7))
    ax1.set_xlim(obs.N.min() - 0.6, obs.N.max() + 0.6)

    fig.savefig(FIGS / "fig1_calcium_chain.pdf", bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ figure 2
def fig_parameters(params_by_model: dict) -> None:
    """What each model cost in adjusted numbers against what it bought, in sample and
    out of sample, on the one test set that is genuinely unseen for all of them."""
    resid = {r["model"]: r for r in load("model_residuals.json")}
    frontier = {(f["model"], f["test_set"]): f for f in load("frontier.json")}
    semf = load("semf_fits.json")

    fig, ax = plt.subplots(figsize=(6.6, 4.2))

    pts = []
    for key, P in params_by_model.items():
        if P is None or key not in resid:
            continue
        fr = frontier.get((key, "AME2012"))
        if fr is None or not fr["out_of_sample"]:
            fr = None
        pts.append((key, P, resid[key]["rms_in_sample"],
                    fr["rms"] if fr else None, fr["n_covered_by_model"] if fr else 0))

    # the five-parameter formula refitted to AME2012, on the same footing
    f2012 = next(f for f in semf["fits"] if f["vintage"] == "AME2003")
    pts.append(("SEMF", 7, f2012["rms_in_sample_2020"],
                f2012["frontier_sets"]["AME2012"]["rms"],
                f2012["frontier_sets"]["AME2012"]["n"]))

    for key, P, r_in, r_out, n_out in pts:
        st = plotting.style(key)
        ax.scatter(P, r_in, marker=st["marker"], s=44, facecolor=st["color"],
                   edgecolor=st["color"], zorder=4)
        if r_out is not None:
            ax.scatter(P, r_out, marker=st["marker"], s=44, facecolor="none",
                       edgecolor=st["color"], linewidth=1.3, zorder=4)
            ax.plot([P, P], [r_in, r_out], color=st["color"], lw=0.9, alpha=0.55,
                    zorder=2)
        dx, dy, ha = LABEL_OFFSET.get(key, (0, -11, "center"))
        ax.annotate(key, (P, r_in), textcoords="offset points", xytext=(dx, dy),
                    ha=ha, fontsize=6.8, color=plotting.INK_SOFT)

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(5, 5000)
    ax.set_xticks([5, 10, 20, 50, 100, 1000, 3000])
    ax.set_yticks([0.15, 0.2, 0.3, 0.5, 0.7, 1.0, 2.0, 3.0, 4.5])
    ax.xaxis.set_major_formatter(mpl.ticker.ScalarFormatter())
    ax.yaxis.set_major_formatter(mpl.ticker.ScalarFormatter())
    ax.xaxis.set_minor_formatter(mpl.ticker.NullFormatter())
    ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
    ax.set_xlabel("adjusted numbers $P$  (all columns, log scale)")
    ax.set_ylabel("rms residual  (MeV)")
    handles = [
        plt.Line2D([], [], marker="o", ls="none", color=plotting.INK,
                   label="on masses already measured when the model was built"),
        plt.Line2D([], [], marker="o", ls="none", mfc="none", color=plotting.INK,
                   label="on the 121 masses first measured after AME2012"),
    ]
    ax.legend(handles=handles, loc="lower left")
    fig.savefig(FIGS / "fig2_parameters_vs_rms.pdf", bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ figure 3
def fig_timeline(params_by_model: dict) -> None:
    """Ninety years in three panels: how many masses were measured, how many numbers
    the models adjusted, and how well they did on masses they had not seen."""
    vint = load("vintages.json")
    resid = {r["model"]: r for r in load("model_residuals.json")}
    frontier = {(f["model"], f["test_set"]): f for f in load("frontier.json")}
    semf = load("semf_fits.json")

    fig, axes = plt.subplots(3, 1, figsize=(6.6, 7.0), sharex=True,
                             gridspec_kw=dict(hspace=0.10))
    ax_n, ax_p, ax_r = axes

    yrs = [v["year"] for v in vint]
    ax_n.plot(yrs, [v["N1_measured_ZN8"] for v in vint], "-o",
              color=plotting.INK, label=r"measured masses, $Z,N\geq 8$")
    ax_n.plot(yrs, [v["N2_measured_ZN8_sigma_lt_100keV"] for v in vint], "--s",
              color=plotting.INK_SOFT, mfc="none",
              label=r"of those, uncertainty below 100 keV")
    ax_n.set_ylabel("measured masses $N$")
    ax_n.legend(loc="lower right")

    for key, P in params_by_model.items():
        if P is None or key not in resid or key in EXCLUDE_FROM_TIMELINE:
            continue
        st = plotting.style(key)
        ax_p.scatter(resid[key]["table_year"], P, marker=st["marker"], s=40,
                     color=st["color"], zorder=4)
        dx, dy, ha = YEAR_LABEL_OFFSET.get(key, (4, 1, "left"))
        ax_p.annotate(key, (resid[key]["table_year"], P), textcoords="offset points",
                      xytext=(dx, dy), ha=ha, fontsize=6.5, color=plotting.INK_SOFT)
    ax_p.axhline(7, color=plotting.INK_SOFT, ls=(0, (1, 1.5)), lw=1.0)
    ax_p.annotate("five-parameter formula (plus two mass-excess conversion constants)",
                  (2004.0, 7), textcoords="offset points", xytext=(0, 4),
                  fontsize=6.5, color=plotting.INK_SOFT)
    ax_p.set_yscale("log")
    ax_p.set_ylim(4, 9000)
    ax_p.set_yticks([10, 100, 1000])
    ax_p.yaxis.set_major_formatter(mpl.ticker.ScalarFormatter())
    ax_p.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
    ax_p.set_ylabel("adjusted numbers $P$")

    for key in resid:
        if key in EXCLUDE_FROM_TIMELINE:
            continue
        st = plotting.style(key)
        yr = resid[key]["table_year"]
        ax_r.scatter(yr, resid[key]["rms_in_sample"], marker=st["marker"], s=40,
                     color=st["color"], zorder=4)
        fr = frontier.get((key, "AME2012"))
        if fr and fr["out_of_sample"]:
            ax_r.scatter(yr, fr["rms"], marker=st["marker"], s=40, facecolor="none",
                         edgecolor=st["color"], linewidth=1.2, zorder=4)
            ax_r.plot([yr, yr], [resid[key]["rms_in_sample"], fr["rms"]],
                      color=st["color"], lw=0.9, alpha=0.55)
    st = plotting.style("SEMF")
    for f in semf["fits"]:
        ax_r.scatter(f["year"], f["rms_in_sample_2020"], marker="_", s=90,
                     color=st["color"], linewidth=1.6)
    ax_r.set_yscale("log")
    ax_r.set_yticks([0.15, 0.2, 0.3, 0.5, 0.7, 1.0, 2.0, 3.0])
    ax_r.yaxis.set_major_formatter(mpl.ticker.ScalarFormatter())
    ax_r.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
    ax_r.set_ylabel("rms residual  (MeV)")
    ax_r.set_xlabel("year of the model's mass table")
    handles = [
        plt.Line2D([], [], marker="o", ls="none", color=plotting.INK,
                   label="masses already measured when the model was built"),
        plt.Line2D([], [], marker="o", ls="none", mfc="none", color=plotting.INK,
                   label="masses first measured after AME2012"),
        plt.Line2D([], [], marker="_", ls="none", color=plotting.INK_SOFT,
                   label="five-parameter formula refitted to the evaluation of that year"),
    ]
    ax_r.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.22),
                ncol=1)
    fig.savefig(FIGS / "fig3_timeline.pdf", bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ figure 4
def fig_distance() -> None:
    """Where the residual actually grows: away from the most tightly bound isotope of
    each element, and away from the nuclides the model was calibrated on."""
    valley = load("valley.json")
    rows = load("distance.json")
    shown = ["FRDM1992", "DZ28", "FRDM2012", "HFB-24", "WS4", "WS4+RBF", "DZ28+RBF"]
    MIN_N = 10          # bins thinner than this are noise and are not drawn

    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(6.9, 3.6),
                                   gridspec_kw=dict(wspace=0.28))

    for key in shown:
        r = [x for x in valley if x["model"] == key]
        centres = [((x["D_lo"] if x["D_lo"] is not None else x["D_hi"] - 4)
                    + (x["D_hi"] if x["D_hi"] is not None else x["D_lo"] + 4)) / 2
                   for x in r]
        st = plotting.style(key)
        ax0.plot(centres, [x["rms"] for x in r], color=st["color"], ls=st["ls"],
                 marker=st["marker"], label=key)
    ax0.set_xlabel(r"neutron excess $D = N - N_\beta(Z)$")
    ax0.set_ylabel("rms residual  (MeV)")
    ax0.set_yscale("log")
    ax0.set_yticks([0.15, 0.2, 0.3, 0.5, 0.7, 1.0])
    ax0.yaxis.set_major_formatter(mpl.ticker.ScalarFormatter())
    ax0.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
    ax0.set_title("away from the most bound isotope", fontsize=8.5)

    for key in shown:
        r = [x for x in rows if x["model"] == key and x["n"] >= MIN_N]
        centres = [(x["distance_lo"] + (x["distance_hi"] or x["distance_lo"] + 3)) / 2
                   for x in r]
        st = plotting.style(key)
        ax1.plot(centres, [x["rms"] for x in r], color=st["color"], ls=st["ls"],
                 marker=st["marker"], label=f"{key} ({r[0]['fit_vintage']})")
        for c, x in zip(centres, r):
            ax1.annotate(str(x["n"]), (c, x["rms"]), textcoords="offset points",
                         xytext=(0, 5), ha="center", fontsize=5.6,
                         color=plotting.INK_SOFT)
    ax1.set_xlabel("neutrons from the nearest mass measured\nwhen the model was calibrated")
    ax1.set_yscale("log")
    ax1.set_yticks([0.15, 0.2, 0.3, 0.5, 0.7, 1.0])
    ax1.yaxis.set_major_formatter(mpl.ticker.ScalarFormatter())
    ax1.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
    ax1.set_title("away from the calibration set", fontsize=8.5)

    handles, labels = ax0.get_legend_handles_labels()
    fig.legend(handles, labels, ncol=6, loc="upper center",
               bbox_to_anchor=(0.5, -0.10), fontsize=7)
    fig.savefig(FIGS / "fig4_distance.pdf", bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------------ figure 5
def fig_semf_coefficients() -> None:
    """Whether the five macroscopic coefficients settle as the data grow."""
    semf = load("semf_fits.json")
    fits = semf["fits"]
    names = ["a_v", "a_s", "a_c", "a_a", "a_p"]
    pretty = {"a_v": r"$a_{\rm v}$ volume", "a_s": r"$a_{\rm s}$ surface",
              "a_c": r"$a_{\rm c}$ Coulomb", "a_a": r"$a_{\rm a}$ asymmetry",
              "a_p": r"$a_{\rm p}$ pairing"}
    yrs = [f["year"] for f in fits]

    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    hues = ["#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7", "#008300"]
    dashes = ["-", (0, (5, 2)), (0, (1, 1.5)), (0, (3, 1, 1, 1)), (0, (6, 1, 1, 1))]
    marks = ["o", "s", "^", "D", "v"]
    for name, hue, dash, mark in zip(names, hues, dashes, marks):
        v = np.array([f["coefficients_MeV"][name] for f in fits])
        ax.plot(yrs, 100 * (v / v[0] - 1.0), color=hue, ls=dash, marker=mark,
                label=pretty[name])
    ax.axhline(0.0, color=plotting.INK, lw=0.8)
    ax.set_xlabel("evaluation the five-parameter formula was refitted to")
    ax.set_ylabel("change from the 1993 fit  (per cent)")
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.18), fontsize=7.5)
    ax.set_xticks(yrs)
    ax.set_xticklabels([f["vintage"].replace("AME", "") for f in fits])
    fig.savefig(FIGS / "fig5_semf_coefficients.pdf", bbox_inches="tight")
    plt.close(fig)



# ------------------------------------------------------------------ figure 6
def fig_bethe_bacher(evals) -> None:
    """What the 1936 formula's error is made of, nuclide by nuclide."""
    import numpy as np
    import semf
    import bethe_bacher as bb

    e20 = evals["AME2020"]
    m = e20[(e20.Z >= 8) & (e20.N >= 8) & e20.measured]
    Z, N, me = m.Z.to_numpy(float), m.N.to_numpy(float), m.mass_excess.to_numpy()
    A = Z + N
    u_c2, u_p_c2 = bb.scale_constants(e20)

    def to_modern(E):
        return A * (u_p_c2 - u_c2) + E / 1000.0 * u_p_c2

    def mmu(row):
        return (float(row.atomic_mass_u.iloc[0]) * u_c2 / u_p_c2
                - float(row.A.iloc[0])) * 1000.0

    h_now = mmu(e20[(e20.Z == 1) & (e20.N == 0)])
    n_now = mmu(e20[(e20.Z == 0) & (e20.N == 1)])
    c = dict(bb.COEFFS_1936)
    shape = (c["volume"] * A + c["asymmetry"] * (N - Z) ** 2 / A
             + c["surface"] * A ** (2.0 / 3.0) + c["coulomb"] * Z ** 2 * A ** (-1.0 / 3.0))

    r_pub = to_modern(bb.mass_excess_1936_mmu(Z, N)) - me
    r_fix = to_modern(h_now * Z + n_now * N + shape) - me
    d_h, d_n = semf.mass_excess_offsets(e20)
    X = semf.design_matrix(Z, N)
    b = Z * d_h + N * d_n - me
    coef, *_ = np.linalg.lstsq(X[:, :4], b, rcond=None)
    r_refit = X[:, :4] @ coef - b

    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    series = [
        (r_fix, "#eb6834", (0, (1, 1)), "only the 1936 proton and neutron masses corrected"),
        (r_pub, "#2a78d6", "-", "equation (185) exactly as published in 1936"),
        (r_refit, "#1baf7a", (0, (5, 2)), "the same four terms refitted to AME2020"),
    ]
    for resid, hue, dash, label in series:
        order = np.argsort(A)
        ax.plot(A[order], resid[order], color=hue, ls=dash, lw=0.9, alpha=0.85,
                label=label)
    ax.axhline(0.0, color=plotting.INK, lw=0.8)
    for z, n, lab in [(8, 8, r"$^{16}$O"), (80, 120, r"$^{200}$Hg")]:
        i = np.where((Z == z) & (N == n))[0]
        if len(i):
            ax.plot(A[i], r_pub[i], "o", ms=6, mfc="none", mec=plotting.INK, mew=1.2,
                    zorder=6)
            ax.annotate(lab + "\n(fitted exactly)", (A[i][0], r_pub[i][0]),
                        textcoords="offset points", xytext=(10, 8), fontsize=7,
                        color=plotting.INK_SOFT)
    ax.set_xlabel("mass number $A$")
    ax.set_ylabel("model $-$ measurement  (MeV)")
    ax.legend(loc="lower left", fontsize=7.5)
    fig.savefig(FIGS / "fig6_bethe_bacher.pdf", bbox_inches="tight")
    plt.close(fig)



def main() -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    plotting.setup()
    params = json.loads((ROOT / "data" / "parameter_counts.json").read_text())
    by_model = {k: v["P_total"] for k, v in params["models"].items()}
    evals = {v: ame.read_ame(v) for v in ("AME2012", "AME2020")}

    fig_calcium(evals)
    fig_parameters(by_model)
    fig_timeline(by_model)
    fig_distance()
    fig_semf_coefficients()
    fig_bethe_bacher(evals)
    print("figures written to", FIGS)


if __name__ == "__main__":
    main()
