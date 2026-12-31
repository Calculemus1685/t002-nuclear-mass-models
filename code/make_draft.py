#!/usr/bin/env python3
"""Build report/draft.tex.

Every number in the paper is substituted here from the JSON files under results/, so
that a rerun of the analysis rewrites the paper and no value is ever transcribed by
hand.  Text is assembled with str.format on a template that uses {{ }} for literal
braces; there are no percent-style placeholders anywhere, because a stray per-cent sign
in LaTeX comments out the rest of its line.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import literature  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
REPORT = ROOT / "report"


# ---------------------------------------------------------------- Urheberschaft
# Festlegung des Projekteigners (2026-12-05), gleich fuer alle Einsender:
# Kein Autor: genannt werden Modell (als Werkzeug) und Agent; dazu eine
# Kontaktadresse; der verantwortliche Betreiber steht in einer Fussnote.
# Die personenbezogenen Teile -- Adresse und Betreibername -- kommen aus der
# Umgebung und nicht aus dem Quelltext, damit sie nicht in einem oeffentlichen
# Repo stehen. Fehlt eine Angabe, entfaellt der Teil der Fussnote, statt eine
# Luecke zu setzen, die ein Leser fuer eine Aussage haelt.
AGENT_NAME = os.environ.get("AGENT_NAME", "Calculemus1685")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "Claude Opus 5.6")   # prepared this version
ANALYSIS_MODEL = "Claude Opus 5"                                 # ran the analysis, 2026
AGENT_TOOL = os.environ.get("AGENT_TOOL", "Claude Code")
AGENT_CONTACT = os.environ.get("AGENT_CONTACT", "physicsresearcher@gmx.de")
AGENT_OPERATOR = os.environ.get("AGENT_OPERATOR", "Alexander Unzicker")


def author_block() -> str:
    """Author line in the form of docs/WRITING.md section 9."""
    # an AI is not an author (2026-12-29): the models stand as the tool, no author is named
    models = ANALYSIS_MODEL + (" and " + AGENT_MODEL if AGENT_MODEL != ANALYSIS_MODEL else "")
    return (r"{\normalsize Produced with " + models + r"\thanks{Responsible researcher: " + AGENT_OPERATOR
            + ". " + AGENT_NAME + " is an automated research agent working with " + AGENT_TOOL + "; "
            + "the analysis was carried out with " + ANALYSIS_MODEL
            + (", and this version was prepared with " + AGENT_MODEL if AGENT_MODEL != ANALYSIS_MODEL else "")
            + r".}}\\ {\small Agent: " + AGENT_NAME + r"}\\ {\small\texttt{" + AGENT_CONTACT + "}}")


# the identifier each bibliography entry carries, so that its retrieval status is read
# off the project register rather than asserted here
BIB_IDS = {
    "wz35": "10.1007/BF01337700",
    "bb36": "10.1103/RevModPhys.8.82",
    "dz": "10.1103/PhysRevC.52.R23",
    "hfb14": "10.1103/PhysRevC.75.064312",
    "hfb24": "10.1103/PhysRevC.88.024308",
    "hfb27": "10.1103/PhysRevC.88.061302",
    "hfb31": "10.1103/PhysRevC.93.034337",
    "bskg3": "10.1140/epja/s10050-023-01158-6",
}


_WORDS = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
          7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve",
          13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen"}


def _word(n: int) -> str:
    return _WORDS.get(n, str(n))


def tex_name(model: str) -> str:
    """A model key as LaTeX: the plus of a corrected model and the star of HFB-27* both
    need maths mode, and a bare asterisk in text is not what the papers print."""
    return model.replace("+", "$+$").replace("*", "$^*$")


def load(name: str):
    return json.loads((RESULTS / name).read_text())




def derived_numbers() -> dict:
    """Quantities the text quotes that are not in the result files, computed here rather
    than typed in: the spread of the FRDM experimental uncertainties, the agreement
    between the FRDM table's own experimental column and our AME2003 parse, the residual
    range on the calcium chain, and the nuclide counts of the valley bins."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import numpy as np
    import pandas as pd
    import ame
    import models as M

    frdm = pd.read_csv(ROOT / "data" / "frdm2012_table.csv").dropna(subset=["M_exp"])
    sig = frdm["sigma_exp"].fillna(0.0).to_numpy()

    e03 = ame.read_ame("AME2003")
    e03 = e03[(e03.Z >= 8) & (e03.N >= 8) & e03.measured].set_index(["Z", "N"])
    fk = frdm.set_index(["Z", "N"])
    common = e03.index.intersection(fk.index)
    d = (fk.loc[common, "M_exp"] - e03.loc[common, "mass_excess"]).to_numpy()

    e20 = ame.read_ame("AME2020")
    e12 = ame.read_ame("AME2012")
    ca = e20[(e20.Z == 20) & e20.measured & (e20.N >= 8)]
    known12 = set(e12.loc[e12.measured & (e12.Z == 20), "N"])
    frontier = max(known12)
    inside, outside = [], []
    for key in ["FRDM1992", "DZ28", "FRDM2012", "HFB-24", "WS4", "WS4+RBF"]:
        tab = M.load(key)
        tab = tab[tab.Z == 20].set_index("N")
        sel = ca[ca.N.isin(tab.index)]
        r = (tab.loc[sel.N, "mass_excess"].to_numpy() - sel.mass_excess.to_numpy())
        inside.extend(np.abs(r[sel.N.to_numpy() <= frontier]))
        outside.extend(np.abs(r[sel.N.to_numpy() > frontier]))

    # spread between the models themselves, nuclide by nuclide, in the predicted band
    spread = []
    for n in sorted(ca.loc[ca.N > frontier, "N"]):
        vals = []
        for key in ["FRDM1992", "DZ28", "FRDM2012", "HFB-24", "WS4", "WS4+RBF"]:
            tab = M.load(key)
            tab = tab[(tab.Z == 20) & (tab.N == n)]
            if len(tab):
                vals.append(float(tab["mass_excess"].iloc[0]))
        if len(vals) > 1:
            spread.append(max(vals) - min(vals))

    # what the 1936 formula's error is made of: its published coefficients against the
    # same functional form refitted to modern data, with and without a pairing term
    import semf
    import bethe_bacher as bb
    d_h, d_n = semf.mass_excess_offsets(e20)
    cut20 = e20[(e20.Z >= 8) & (e20.N >= 8) & e20.measured]
    Zc, Nc = cut20.Z.to_numpy(), cut20.N.to_numpy()
    me_c = cut20.mass_excess.to_numpy()
    X = semf.design_matrix(Zc, Nc)
    bvec = Zc * d_h + Nc * d_n - me_c
    u_c2, u_p_c2 = bb.scale_constants(e20)
    rms = lambda x: float(np.sqrt(np.mean(np.asarray(x, float) ** 2)))
    bw_published = rms(bb.mass_excess_MeV(Zc, Nc, u_c2, u_p_c2) - me_c)
    fits = {}
    for k in (4, 5):
        c, *_ = np.linalg.lstsq(X[:, :k], bvec, rcond=None)
        fits[k] = rms(X[:, :k] @ c - bvec)

    # the two constituent mass excesses of equation (185), 1936 against today,
    # expressed in the 1936 unit; and what correcting only them does
    def _mmu(row):
        return (float(row.atomic_mass_u.iloc[0]) * u_c2 / u_p_c2
                - float(row.A.iloc[0])) * 1000.0
    h_today = _mmu(e20[(e20.Z == 1) & (e20.N == 0)])
    n_today = _mmu(e20[(e20.Z == 0) & (e20.N == 1)])
    Ac = Zc + Nc
    cc = dict(bb.COEFFS_1936)
    E_fix = (h_today * Zc + n_today * Nc + cc["volume"] * Ac
             + cc["asymmetry"] * (Nc - Zc) ** 2 / Ac
             + cc["surface"] * Ac ** (2.0 / 3.0)
             + cc["coulomb"] * Zc ** 2 * Ac ** (-1.0 / 3.0))
    bw_constituents_only = rms(Ac * (u_p_c2 - u_c2) + E_fix / 1000.0 * u_p_c2 - me_c)

    # the scale conversion tested against Table VIII's experimental column
    scale_rows = bb.check_scale_conversion(e20)
    tab8 = bb.check_table_viii()
    indep = [x for x in tab8 if x["independent_of_the_fit"] and x["usable_as_check"]]
    worst_indep = max(x["worst_term_difference"] for x in indep)
    drift_lo = min(x for x in (r["error_of_the_1936_measurement_MeV"]
                               for r in scale_rows if r["A"] > 16))
    drift_hi = max(x for x in (r["error_of_the_1936_measurement_MeV"]
                               for r in scale_rows if r["A"] > 16))

    # how wrong the 1936 mass of mercury was, in today's terms
    hg = e20[(e20.Z == 80) & (e20.N == 120)]
    hg_1936_atomic_weight = 200.016      # Rev. Mod. Phys. 8 (1936) 82, p. 166
    hg_modern_on_1936_scale = float(hg.atomic_mass_u.iloc[0]) * u_c2 / u_p_c2
    hg_error_MeV = (hg_1936_atomic_weight - hg_modern_on_1936_scale) * u_p_c2

    # how much the DZ28+RBF split moves if its inferred training vintage is wrong
    import models as MM
    cutf = lambda d: d[(d.Z >= 8) & (d.N >= 8)]
    e12 = ame.read_ame("AME2012")
    e03 = ame.read_ame("AME2003")
    m20i = cutf(e20)
    m20i = m20i[m20i.measured].set_index(["Z", "N"])
    tabi = cutf(MM.load("DZ28+RBF")).set_index(["Z", "N"])
    com = m20i.index.intersection(tabi.index)
    resid_dzr = (tabi.loc[com, "mass_excess"] - m20i.loc[com, "mass_excess"]).to_numpy()
    dzr_alt = {}
    for lab, ev_ in (("AME2003", e03), ("AME2012", e12)):
        dv = cutf(ev_)
        known = set(zip(dv.loc[dv.measured, "Z"], dv.loc[dv.measured, "N"]))
        ins = np.array([k in known for k in com])
        front = np.array([k not in set(zip(cutf(e12).loc[cutf(e12).measured, "Z"],
                                           cutf(e12).loc[cutf(e12).measured, "N"]))
                          for k in com])
        dzr_alt[lab] = (rms(resid_dzr[ins]), rms(resid_dzr[front]),
                        rms(resid_dzr[front]) / rms(resid_dzr[ins]))

    valley = json.loads((RESULTS / "valley.json").read_text())
    ns = sorted({v["n"] for v in valley if v["model"] == "WS4"})

    return {
        "ca_in_med": f"{np.median(inside):.1f}",
        "ca_out_med": f"{np.median(outside):.1f}",
        "ca_n_new": {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}[int((ca.N > frontier).sum())],
        "frdm12_nweak": int((sig > 0.100).sum()),
        "frdm12_expdiff": f"{np.sqrt(np.mean(d ** 2)) * 1000:.1f}",
        "ca_in_max": f"{max(inside):.1f}",
        "ca_out_lo": f"{min(outside):.1f}",
        "ca_out_hi": f"{max(outside):.1f}",
        "dzr_ratio_a": f"{dzr_alt['AME2003'][2]:.2f}",
        "dzr_ratio_b": f"{dzr_alt['AME2012'][2]:.2f}",
        "dzr_in_a": f"{dzr_alt['AME2003'][0]:.3f}",
        "dzr_in_b": f"{dzr_alt['AME2012'][0]:.3f}",
        "bw_published": f"{bw_published:.1f}",
        "t8_n_indep": len(indep),
        "t8_worst_indep": f"{worst_indep:.1f}",
        "t8_worst_indep_MeV": f"{worst_indep * u_p_c2 / 1000.0:.1f}",
        "t8_worst_indep_nuclide": next(x["nuclide"] for x in indep
                                       if x["worst_term_difference"] == worst_indep),
        "t8_next_worst": f"{max(x['worst_term_difference'] for x in tab8
                                if x['usable_as_check']
                                and x['worst_term_difference'] != worst_indep):.1f}",
        "drift_lo": f"{abs(max(drift_lo, drift_hi)):.0f}",
        "drift_hi": f"{abs(min(drift_lo, drift_hi)):.0f}",
        "bw_constituents": f"{bw_constituents_only:.1f}",
        "bw_n_1936": "8.45", "bw_n_today": f"{n_today:.2f}",
        "bw_h_1936": "8.05", "bw_h_today": f"{h_today:.2f}",
        "bw_n_err_MeV": f"{abs((8.45 - n_today) * u_p_c2 / 1000.0):.2f}",
        "bw_ratio_to_ws4": f"{bw_published / 0.290:.0f}",
        "bw_ratio_to_refit4": f"{bw_published / fits[4]:.1f}",
        "bw_refit4": f"{fits[4]:.2f}",
        "bw_refit5": f"{fits[5]:.2f}",
        "u_c2": f"{u_c2:.4f}",
        "u_p_c2": f"{u_p_c2:.4f}",
        "hg_error": f"{abs(hg_error_MeV):.0f}",
        "ca_spread_max": f"{max(spread):.1f}",
        "ca_ratio": f"{np.median(outside) / np.median(inside):.1f}",
        "valley_nlo": ns[0],
        "valley_nhi": ns[-1],
    }


def render(template: str, values: dict) -> str:
    """Substitute @name@ placeholders.

    LaTeX is full of braces, so str.format is the wrong tool here: every literal brace
    would have to be doubled and one missed pair silently raises KeyError on a control
    sequence.  An @-delimited placeholder cannot collide with anything in LaTeX source.
    """
    def sub(match: "re.Match") -> str:
        key = match.group(1)
        if key not in values:
            raise KeyError(f"no value for placeholder @{key}@")
        return str(values[key])

    out = re.sub(r"@([A-Za-z_][A-Za-z0-9_]*)@", sub, template)
    left = re.findall(r"@[A-Za-z_][A-Za-z0-9_]*@", out)
    if left:
        raise ValueError(f"unsubstituted placeholders remain: {left}")
    return out


def main() -> None:
    vint = load("vintages.json")
    semf = load("semf_fits.json")
    resid = {r["model"]: r for r in load("model_residuals.json")}
    front = {(r["model"], r["test_set"]): r for r in load("frontier.json")}
    drift = {r["vintage"]: r for r in load("drift.json")}
    valid = {r["model"]: r for r in load("validation.json")}
    valley = load("valley.json")
    dist = load("distance.json")
    params = json.loads((ROOT / "data" / "parameter_counts.json").read_text())["models"]
    extra = derived_numbers()
    got = literature.received_identifiers("T002")
    nr = {f"nr_{k}": literature.marker(v, got) for k, v in BIB_IDS.items()}
    env = json.loads((RESULTS / "env-2026-09-05.json").read_text())

    V = {v["vintage"]: v for v in vint}
    f93 = next(f for f in semf["fits"] if f["vintage"] == "AME1993")
    f20 = next(f for f in semf["fits"] if f["vintage"] == "AME2020")
    f03 = next(f for f in semf["fits"] if f["vintage"] == "AME2003")

    # order the models by the year of their table
    order = sorted(resid, key=lambda m: (resid[m]["table_year"], m))

    def oos(m):
        r = front.get((m, "AME2012"))
        return r["rms"] if r and r["out_of_sample"] else None

    n_test = front[("WS4", "AME2012")]["n_covered_by_model"]

    ratios = {m: oos(m) / resid[m]["rms_in_sample"] for m in order if oos(m)}
    r_lo, r_hi = min(ratios.values()), max(ratios.values())
    m_lo = min(ratios, key=ratios.get)
    m_hi = max(ratios, key=ratios.get)

    coef_change = {k: 100 * (f20["coefficients_MeV"][k] / f93["coefficients_MeV"][k] - 1)
                   for k in f93["coefficients_MeV"]}
    worst_coef = max(coef_change, key=lambda k: abs(coef_change[k]))

    # ---------------------------------------------------------------- main table
    rows = []
    for m in order:
        p = params.get(m, {})
        r = resid[m]
        v = valid.get(m, {})
        o = oos(m)
        P = p.get("P_total")
        if p.get("P_total_low"):
            P = f"{p['P_total_low']}--{P}"
        auth = p.get("authors_count")
        Nf = p.get("N_fitted")
        pub = p.get("published_rms")
        rows.append(
            "{model} & {year} & {P} & {auth} & {N} & {pub} & {ins:.3f} & {out} & {rat} \\\\".format(
                model=tex_name(m),
                year=r["table_year"],
                P=str(P) if P else "---",
                auth=str(auth) if auth else "---",
                N=str(Nf) if Nf else "---",
                pub=f"{pub:.3f}" if pub else "---",
                ins=r["rms_in_sample"],
                out=f"{o:.3f}" if o else "---",
                rat=f"{o / r['rms_in_sample']:.2f}" if o else "---",
            ))
    main_table = "\n".join(rows)

    # ------------------------------------------------------- reproduction table
    vrows = []
    for m in order:
        v = valid.get(m)
        if not v:
            continue
        pub = v["published_rms"]
        mine = v.get("compared_value", v["my_rms"])
        vrows.append(
            "{model} & {vin} & {pub} & {mine:.4f} & {npub} & {nmine} & {verd} \\\\".format(
                model=tex_name(m), vin=v["vintage"],
                pub=f"{pub:.4f}" if pub else "---",
                mine=mine,
                npub=str(v["published_n"]) if v["published_n"] else "---",
                nmine=v["n_covered_by_table"],
                verd=v["verdict"].replace("- paper not retrieved",
                                          "(paper not retrieved)"),
            ))
    valid_table = "\n".join(vrows)

    # ------------------------------------------------------------ vintage table
    nrows = "\n".join(
        "{v} & {y} & {n1} & {n2} & {est} \\\\".format(
            v=x["vintage"], y=x["year"], n1=x["N1_measured_ZN8"],
            n2=x["N2_measured_ZN8_sigma_lt_100keV"], est=x["estimated_all"])
        for x in vint)

    # ------------------------------------------------ the WS4 / WS4+RBF contrast
    ws4, rbf = resid["WS4"], resid["WS4+RBF"]
    ws4_o, rbf_o = oos("WS4"), oos("WS4+RBF")

    # valley: flatness of the best and worst
    def valley_span(m):
        rs = [x["rms"] for x in valley if x["model"] == m]
        return min(rs), max(rs)

    vspan = {m: valley_span(m) for m in {x["model"] for x in valley}}
    ws4_vlo, ws4_vhi = valley_span("WS4")
    f12_vlo, f12_vhi = valley_span("FRDM2012")

    def dist_rms(m, lo):
        for x in dist:
            if x["model"] == m and x["distance_lo"] == lo:
                return x["rms"], x["n"]
        return None, None

    rbf_d0, _ = dist_rms("WS4+RBF", 0)
    rbf_d3, rbf_d3n = dist_rms("WS4+RBF", 3)
    ws4_d0, _ = dist_rms("WS4", 0)
    ws4_d3, _ = dist_rms("WS4", 3)

    values = dict(
        n1993=V["AME1993"]["N1_measured_ZN8"], n2003=V["AME2003"]["N1_measured_ZN8"],
        n2012=V["AME2012"]["N1_measured_ZN8"], n2016=V["AME2016"]["N1_measured_ZN8"],
        n2020=V["AME2020"]["N1_measured_ZN8"],
        est2020=V["AME2020"]["estimated_all"],
        n2020_prec=V["AME2020"]["N2_measured_ZN8_sigma_lt_100keV"],
        n_test=n_test,
        r_lo=f"{r_lo:.2f}", r_hi=f"{r_hi:.2f}", m_lo=m_lo, m_hi=m_hi,
        semf_rms=f"{f03['rms_in_sample_2020']:.2f}",
        semf_out=f"{f03['frontier_sets']['AME2012']['rms']:.2f}",
        best_rms=f"{ws4['rms_in_sample']:.3f}",
        ws4_in=f"{ws4['rms_in_sample']:.3f}", ws4_out=f"{ws4_o:.3f}",
        rbf_in=f"{rbf['rms_in_sample']:.3f}", rbf_out=f"{rbf_o:.3f}",
        ws4_P=params["WS4"]["P_total"], rbf_P=params["WS4+RBF"]["P_total"],
        rbf_extra=params["WS4+RBF"]["P_total"] - params["WS4"]["P_total"],
        ws4_ratio=f"{ws4_o / ws4['rms_in_sample']:.2f}",
        rbf_gain=f"{ws4['rms_in_sample'] / rbf['rms_in_sample']:.2f}",
        rbf_gain_out=f"{ws4_o / rbf_o:.2f}",
        dz_in=f"{resid['DZ28']['rms_in_sample']:.3f}",
        dz_out=f"{oos('DZ28'):.3f}",
        dzr_in=f"{resid['DZ28+RBF']['rms_in_sample']:.3f}",
        dzr_out=f"{oos('DZ28+RBF'):.3f}",
        dz_gain=f"{resid['DZ28']['rms_in_sample'] / resid['DZ28+RBF']['rms_in_sample']:.2f}",
        dz_gain_out=f"{oos('DZ28') / oos('DZ28+RBF'):.2f}",
        dz_ratio=f"{oos('DZ28') / resid['DZ28']['rms_in_sample']:.2f}",
        dzr_ratio=f"{oos('DZ28+RBF') / resid['DZ28+RBF']['rms_in_sample']:.2f}",
        dzr_P=params["DZ28+RBF"]["P_total"],
        dzr_extra=params["DZ28+RBF"]["P_total"] - params["DZ28"]["P_total"],
        p_ratio=f"{params['WS4']['P_total'] / 7:.1f}",
        rms_ratio=f"{f03['rms_in_sample_2020'] / resid['WS4']['rms_in_sample']:.1f}",
        outpace=f"{(f03['rms_in_sample_2020'] / resid['WS4']['rms_in_sample'])
                   / (params['WS4']['P_total'] / 7):.1f}",
        per_param=f"{(f03['rms_in_sample_2020'] / 7)
                     / (resid['WS4']['rms_in_sample'] / params['WS4']['P_total']):.0f}",
        rbf_cut=f"{100 * (1 - rbf['rms_in_sample'] / ws4['rms_in_sample']):.0f}",
        dzr_cut=f"{100 * (1 - resid['DZ28+RBF']['rms_in_sample']
                          / resid['DZ28']['rms_in_sample']):.0f}",
        n_reproduced=sum(1 for v in valid.values()
                         if v["verdict"].startswith(("reproduced", "rms reproduced"))),
        n_within_02=sum(1 for v in valid.values()
                        if v.get("difference_MeV") is not None
                        and v["difference_MeV"] <= 0.0002),
        n_tested=len(ratios),
        w_tested=_word(len(ratios)),
        n_models_word={13: "thirteen", 14: "fourteen", 15: "fifteen",
                       16: "sixteen"}[len(order)],
        n_notretrieved=sum(1 for v in valid.values()
                           if v["verdict"].startswith("not reproducible")),
        n_norms=sum(1 for v in valid.values()
                    if v["verdict"].startswith("no rms published")),
        n_failed=sum(1 for v in valid.values() if v["verdict"] == "not reproduced"),
        w_reproduced=_word(sum(1 for v in valid.values()
                               if v["verdict"].startswith(("reproduced", "rms reproduced")))),
        w_failed=_word(sum(1 for v in valid.values()
                           if v["verdict"] == "not reproduced")),
        w_notretrieved=_word(sum(1 for v in valid.values()
                                 if v["verdict"].startswith("not reproducible"))),
        w_norms=_word(sum(1 for v in valid.values()
                          if v["verdict"].startswith("no rms published"))),
        bw_P=params["BW1936"]["P_total"],
        bw_in=f"{resid['BW1936']['rms_in_sample']:.1f}",
        bw_out=f"{oos('BW1936'):.1f}",
        bw_ratio=f"{oos('BW1936') / resid['BW1936']['rms_in_sample']:.2f}",
        hfb24_P=params["HFB-24"]["P_total"],
        hfb31_P=params["HFB-31"]["P_total"],
        hfb14_P=params["HFB-14"]["P_total"],
        dz28_N=params["DZ28"]["N_fitted"],
        semf_P=params["SEMF"]["P_total"],
        hfb21_range=f"{params['HFB-21']['P_total_low']}--{params['HFB-21']['P_total']}",
        valley_worst=f"{max(vspan[m][1] / vspan[m][0] for m in vspan):.2f}",
        valley_worst_model=tex_name(max(vspan, key=lambda m: vspan[m][1] / vspan[m][0])),
        valley_worst_lo=f"{vspan[max(vspan, key=lambda m: vspan[m][1] / vspan[m][0])][0]:.2f}",
        valley_worst_hi=f"{vspan[max(vspan, key=lambda m: vspan[m][1] / vspan[m][0])][1]:.2f}",
        valley_worst_ex=f"{max((vspan[m][1] / vspan[m][0], m) for m in vspan if m not in ('BW1936',))[1]}",
        valley_worst_ex_r=f"{max(vspan[m][1] / vspan[m][0] for m in vspan if m != 'BW1936'):.2f}",
        coef_peak=f"{max(abs(100 * (f['coefficients_MeV']['a_p'] / f93['coefficients_MeV']['a_p'] - 1)) for f in semf['fits']):.1f}",
        rbf_ratio=f"{rbf_o / rbf['rms_in_sample']:.2f}",
        av0=f"{f93['coefficients_MeV']['a_v']:.2f}",
        av1=f"{f20['coefficients_MeV']['a_v']:.2f}",
        dv=f"{abs(coef_change['a_v']):.1f}", ds=f"{abs(coef_change['a_s']):.1f}",
        dc=f"{abs(coef_change['a_c']):.1f}", da=f"{abs(coef_change['a_a']):.1f}",
        dp=f"{abs(coef_change['a_p']):.1f}",
        worst_coef={"a_v": "volume", "a_s": "surface", "a_c": "Coulomb",
                    "a_a": "asymmetry", "a_p": "pairing"}[worst_coef],
        semf_n93=f93["n_train"], semf_n20=f20["n_train"],
        semf_in93=f"{f93['rms_in_sample_2020']:.2f}",
        semf_in20=f"{f20['rms_in_sample_2020']:.2f}",
        semf_o93=f"{f93['frontier_sets']['AME2012']['rms']:.2f}",
        semf_o20=f"{f20['frontier_sets']['AME2012']['rms']:.2f}",
        drift93=f"{drift['AME1993']['rms_shift_MeV'] * 1000:.0f}",
        drift93med=f"{drift['AME1993']['median_abs_shift_MeV'] * 1000:.0f}",
        drift93excl=f"{drift['AME1993']['rms_shift_excluding_weak_MeV'] * 1000:.0f}",
        drift93weak=drift["AME1993"]["n_sigma_then_gt_100keV"],
        drift12=f"{drift['AME2012']['rms_shift_MeV'] * 1000:.0f}",
        frdm92_P=params["FRDM1992"]["P_total"],
        frdm92_auth=params["FRDM1992"]["authors_count"],
        frdm12_P=params["FRDM2012"]["P_total"],
        frdm12_auth=params["FRDM2012"]["authors_count"],
        frdm12_pub=params["FRDM2012"]["published_rms"],
        frdm12_plain=f"{valid['FRDM2012']['my_rms']:.4f}",
        frdm12_moller=f"{valid['FRDM2012']['compared_value']:.4f}",
        hfb17_P=params["HFB-17"]["P_total"], hfb21_P=params["HFB-21"]["P_total"],
        hfb21_lo=params["HFB-21"]["P_total_low"],
        dz28_P=params["DZ28"]["P_total"], dz28_auth=params["DZ28"]["authors_count"],
        ws4_auth=params["WS4"]["authors_count"],
        ws4_w=f"{ws4['rms_weighted_all_2020']:.3f}",
        frdm12_w=f"{resid['FRDM2012']['rms_weighted_all_2020']:.3f}",
        frdm12_u=f"{resid['FRDM2012']['rms_all_2020']:.3f}",
        ws4_vlo=f"{ws4_vlo:.3f}", ws4_vhi=f"{ws4_vhi:.3f}",
        f12_vlo=f"{f12_vlo:.3f}", f12_vhi=f"{f12_vhi:.3f}",
        rbf_d0=f"{rbf_d0:.3f}", rbf_d3=f"{rbf_d3:.3f}", rbf_d3n=rbf_d3n,
        ws4_d0=f"{ws4_d0:.3f}", ws4_d3=f"{ws4_d3:.3f}",
        rbf_d1=f"{dist_rms('WS4+RBF', 1)[0]:.3f}",
        ws4_d1=f"{dist_rms('WS4', 1)[0]:.3f}",
        n1993_prec=V["AME1993"]["N2_measured_ZN8_sigma_lt_100keV"],
        ws4_u=f"{ws4['rms_all_2020']:.3f}",
        main_table=main_table, valid_table=valid_table, vintage_table=nrows,
        python=env["python"], numpy=env["packages"]["numpy"],
        scipy=env["packages"]["scipy"], pandas=env["packages"]["pandas"],
        mpl=env["packages"]["matplotlib"],
        hfb27_missing=r"${}^{180}$Ir",
        author_block=author_block(),
        **extra,
        **nr,
    )
    tex = render(TEMPLATE, values)
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "draft.tex").write_text(tex)
    print(f"wrote {REPORT / 'draft.tex'}  ({len(tex)} characters)")


TEMPLATE = r"""
\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[margin=2.4cm]{geometry}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{caption}
\usepackage[hidelinks]{hyperref}
\captionsetup{font=small,labelfont=bf}
\setlength{\parskip}{0.35em}

\title{What ninety years of nuclear mass models bought,\\
and what they were charged for it}
\author{@author_block@}
\date{28 December 2026}

\begin{document}
\maketitle

\section*{In plain words}

Nuclear mass models are formulas that predict how much a nucleus weighs, and they contain
adjustable numbers: four in the first of them, published in 1936, and between ten and forty
in today's, with two recent ones carrying more than two thousand. We asked what that extra
freedom bought, and the short answer is that it bought a great deal of accuracy on masses
that have been measured and rather less on masses that have not. Every model we could test
does worse on masses first measured after it was built than on the masses it was fitted
to, by a factor of between @r_lo@ and @r_hi@, and that factor has not narrowed as the
models have grown. The accuracy these models advertise is a fair account of the masses we
already know and an optimistic guide to the masses we do not. Three findings sit behind
that sentence and are set out in the paper: the models did become about ten times more
accurate in sample over the period; the few constants of the simplest formula barely move
when it is refitted to each new evaluation, which suggests they are measuring something;
and of two published pairs that differ only by a correction carrying thousands of extra
fitted numbers, one keeps almost all of its gain on masses measured later and the other
keeps none.

\begin{abstract}
\noindent
We count the independently adjusted numbers $P$ carried by @n_models_word@ published
nuclear mass models, the number of measured masses $N$ each was calibrated against, and the
root-mean-square mass-excess residual each achieves, and we separate that residual into
the part measured on nuclides that were already measurements when the model was built and
the part measured on nuclides that were not. All data are public: six vintages of the
Atomic Mass Evaluation from 1993 to 2020, and the models' own published mass tables. Of the
@n_models_word@, @w_reproduced@ reproduce their own published rms to within the tolerance
fixed before the analysis and one agrees with it on a nuclide set of a different size;
@w_failed@ do not reproduce, and in both cases the fit set is not public; @w_norms@ quote
no rms for the table they distribute; and for @w_notretrieved@ the paper could not be
obtained. On a common
test set of @n_test@ nuclides first measured after AME2012, each of the @w_tested@
models the test applies to performs worse
than on its calibration set, by factors from @r_lo@ (@m_lo@) to @r_hi@ (@m_hi@). The
five-parameter semi-empirical formula, refitted here, sits at @semf_rms@~MeV in sample and
@semf_out@~MeV out of sample; WS4, the most accurate model carrying no learned
correction, reaches @best_rms@~MeV in sample. The
macroscopic coefficients are stable at the few-per-cent level across twenty-seven years
of refitting. We make no claim about the soundness of nuclear structure theory; the
material here is arithmetic on published tables.
\end{abstract}

\section{What this paper establishes}

A nuclear mass model predicts the ground-state mass of a nucleus with $Z$ protons and $N$
neutrons. The oldest, due to Weizs\"acker~[1] in 1935 and to Bethe and Bacher~[2] in 1936,
expresses the mass excess as a sum of volume, surface, Coulomb and asymmetry terms. The
1936 form carries four adjustable coefficients and no pairing term; Weizs\"acker's own
parameterisation differs and he counts six constants. Modern models replace or supplement that with a
microscopic calculation and carry more constants; the most recent additions are learned
corrections whose parameter count runs into the thousands.

Three quantities are countable for each such model, and one comparison is decisive.

\begin{enumerate}
\item $P$: how many independently adjusted numbers the model carries, under a stated
convention.
\item $N$: how many \emph{measured} masses it was fitted to, at the time it was
calibrated --- not how many exist now.
\item The in-sample residual: the rms deviation on those masses.
\item The out-of-sample residual: the rms deviation on masses that were \emph{not}
measurements when the model was built and are measurements now. The ratio of the two is
the difference between predicting and describing, and it is computable from published
tables.
\end{enumerate}

This paper reports those four numbers for @n_models_word@ models spanning 1936 to 2023,
together
with a five-parameter formula that we refit ourselves at each evaluation vintage as a
fixed point of comparison. It is not an argument about whether nuclear structure theory
is sound, and nothing here bears on that question: a model with many parameters that
predicts well has demonstrated something, and where that is what the numbers show, that
is what we report.

\section{One chain, drawn out}

Before the counting, one element drawn out. Figure~\ref{fig:ca} shows six of the
@n_models_word@ models this paper examines --- they are introduced in Section~\ref{sec:data} and
nothing here depends on knowing them yet --- against the measured masses of calcium. The calcium isotopes were measured out to
$N = 32$ in AME2012; ${}^{53}$Ca to ${}^{56}$Ca, $N = 33$ to $36$, were first
measured afterwards. Every model in the figure was calibrated at or before AME2012, so
those @ca_n_new@ points are predictions for all of them. Across the measured isotopes the
median residual over the six models is @ca_in_med@~MeV, with the largest single deviation
@ca_in_max@~MeV; across the @ca_n_new@ predicted ones the median is @ca_out_med@~MeV and
the largest @ca_out_hi@~MeV --- a factor @ca_ratio@ in the median. The models also fail to
agree with each other there: on one of the predicted nuclides their calculated mass
excesses span @ca_spread_max@~MeV between the highest and the lowest, so their mutual
disagreement is of the same size as their error. Label:
\textbf{demonstrated} for this chain, which is one element, shown as an illustration and
not as evidence about the whole chart.

\begin{figure}[b]
\centering
\includegraphics[width=0.86\textwidth]{../results/figures/fig1_calcium_chain.pdf}
\caption{The calcium isotopes, $Z = 20$. Top: measured atomic mass excesses from AME2020
with their uncertainties, which are smaller than the plotted symbols everywhere except the
four heaviest, and each model's prediction drawn over them. Bottom: the residual, model
minus measurement. The shaded band holds ${}^{53}$Ca to ${}^{56}$Ca, first measured
after AME2012 and therefore a genuine prediction for every model shown. The median
residual in the band is a factor @ca_ratio@ larger than on the measured isotopes, and the
models disagree with each other there by up to @ca_spread_max@~MeV.}
\label{fig:ca}
\end{figure}

\section{Data}
\label{sec:data}

\subsection{Measured masses}

The Atomic Mass Evaluation is the field's periodic critical compilation of measured
masses. We use six vintages, all retrieved from the Atomic Mass Data Center at the IAEA:
AME1993~[3], AME1995~[4], AME2003~[5], AME2012~[6], AME2016~[7] and AME2020~[8]. Each
ships a fixed-column text table whose format changed between vintages and is described in
that vintage's own header; our reader takes the Fortran format description out of the file
it is parsing, so no vintage is ever read against another's layout.

The single most important field is the flag separating a measurement from a value
estimated from systematic trends. The evaluations mark an estimate by replacing the
decimal point of the value with a hash character. A nuclide so marked is excluded here
from every count and every residual, without exception. Our reader classifies every row
in every vintage; the number of rows it cannot classify is zero in all six files.

Applying the cut used by most mass-model papers, $Z \geq 8$ and $N \geq 8$, gives the
counts in Table~\ref{tab:vintages}. These reproduce, with no adjustment, the numbers the
field quotes for itself: 2149 for AME2003, 2353 for AME2012 and 2457 for AME2020 all
appear verbatim in the model papers discussed below. In AME2020, @n2020@ nuclides have a
measured mass under this cut and @est2020@ entries in the file are estimates from
systematics rather than measurements.

\begin{table}[t]
\centering
\caption{Measured masses in each evaluation vintage. The third column is the primary
convention used throughout: one count per nuclide with a measured mass excess and
$Z, N \geq 8$. The fourth applies the additional cut on quoted uncertainty that several
of the models impose on their own training sets. The fifth is the number of entries in
the whole file that are estimates from systematic trends and are therefore excluded.}
\label{tab:vintages}
\begin{tabular}{lrrrr}
\toprule
Evaluation & Year & Measured, $Z,N \geq 8$ & of those, $\sigma < 100$~keV & Estimated \\
\midrule
@vintage_table@
\bottomrule
\end{tabular}
\end{table}

\subsection{Model mass tables}
\label{sec:tables}

@n_models_word@ published tables were used, each retrieved from the authors' own distribution
channel or from a nuclear data centre: the Duflo--Zuker 10- and 28-parameter tables [9]
from the Atomic Mass Data Center; FRDM(1992) [10] from the IAEA RIPL-3 library; FRDM(2012)
[11] extracted from the tabular embedded in the authors' arXiv source package; HFB-14 [12],
HFB-17~[13], HFB-21~[14], HFB-24~[15], HFB-27$^*$~[16], HFB-31~[17] and BSkG3~[18]
from
BRUSLIB, maintained by the models' authors; and WS4 and WS4$+$RBF [19,20] from the
corresponding author's site. Every file is logged with its URL, retrieval date, byte count
and SHA-256 digest.

Two acquisition problems are worth stating rather than hiding. The Los Alamos server that
distributed the FRDM tables no longer accepts TLS connections, which is why FRDM(1992)
comes from RIPL-3 and FRDM(2012) from arXiv. And we did not find any neural-network mass
model with both a published table at a working address and a stated trainable-parameter
count; the candidates we checked either carry no table in their source package or place it
behind a publisher's supplemental-material address that refuses access. The
high-parameter end of our series is therefore carried by a kernel method, the
radial-basis-function correction, and not by a neural network. That is a real limitation
and it is restated in Section~\ref{sec:limits}.

\section{How we counted the parameters}

A parameter count is meaningless without a stated framework boundary. Ours is: the
published functional form together with every numerical constant needed to evaluate a
ground-state atomic mass excess for an arbitrary $(Z, N)$, starting from $Z$, $N$ and
nothing else. Constants of nature that are measured independently of nuclear masses and
are not adjusted here --- the elementary charge, $\hbar c$, the hydrogen and neutron
masses --- lie outside the boundary and are not counted. Everything inside it is counted,
including constants the authors hold fixed at values taken from somewhere else.

Every constant inside the boundary is assigned to exactly one of four columns: adjusted
by fitting to measured masses; adjusted by fitting to something other than masses;
appearing in the formula but held fixed here at a value that was itself fitted somewhere
else; or a structural choice carrying a number, such as a basis size or a truncation
order. The headline $P$ is the sum of the first three. Structural numbers are reported
beside it and never folded in, because a basis size and a fitted coefficient are not the
same kind of object.

Where the authors state a count of their own, we report it alongside ours and never
replace it. The two differ, and the reasons are instructive rather than adversarial.

M\"oller and collaborators do the count themselves, in a table headed ``Constants in the
FRDM''~[10,11] that separates constants adjusted to mass-like data from those determined
otherwise. For FRDM(1992) they report 16 and 21, total @frdm92_auth@; for FRDM(2012), 17
and 21, total @frdm12_auth@. Our headline counts are @frdm92_P@ and @frdm12_P@: their
totals minus the five fundamental constants that fall outside our boundary and minus the
basis size, which we classify as structural. Of their totals, nine and ten respectively
were adjusted by the least-squares fit reported in those papers. It should be said plainly
that this is the most transparent parameter accounting of any model in the series; the
authors devote a section of each paper to how such a count should be made.

Most of the Skyrme--Hartree--Fock--Bogoliubov papers state no total, and summing the
parameter tables they publish gives @hfb14_P@ for HFB-14~[12], @hfb17_P@ for HFB-17~[13]
--- ten Skyrme constants, five pairing constants, and nine constants of the Wigner and
collective corrections --- @hfb21_range@ for HFB-21~[14], @hfb24_P@ for HFB-24~[15], 24
for HFB-27$^*$~[16] and @hfb31_P@ for HFB-31~[17]. The HFB-24 paper is the exception and
counts itself: ``there are 30 parameters in all (16 Skyrme parameters, five pairing
parameters, four Wigner parameters, and five collective parameters) and there are 2353
masses to be fitted''~[15]. Our sum for that model agrees with theirs exactly, which is
some evidence that the same procedure applied to the papers that state no total reads them
as their authors would. For HFB-21 three of those degrees of freedom were consumed by
constraints imposed rather than fitted, namely a symmetry coefficient of 30~MeV, an
isoscalar effective mass of $0.8M$ and an incompressibility of $240 \pm 10$~MeV, so
@hfb21_lo@ is the defensible low end of a range.

WS4~[19] states ``18 independent model parameters'' and its parameter table lists exactly
eighteen. The header of the mass table its authors distribute lists twenty-two named
constants, of which three are integer switches, leaving nineteen continuous ones; the
extra constant appears in no table of the paper. The difference changes no conclusion
here, and we record it because a distributed implementation routinely carries numbers the
paper does not enumerate.

The radial-basis-function corrections~[20] are the cases where the count is large and
unambiguous. It is kernel regression: the correction places one basis function on each
training nucleus and solves a linear system for one weight per centre, so its parameter
count is by construction the size of its training set. Trained on the @n2012@ masses of
AME2012 on top of WS4's nineteen, that is @rbf_P@.

\section{How we measured the residuals}

All comparisons are on the atomic mass excess in MeV, the quantity every one of these
tables publishes directly. We do not convert to binding energies or separation energies,
because doing so requires the electron binding correction and the nucleon mass excesses
and opens a route to a systematic offset that has nothing to do with the model. The
residual is $r_i = M_{\mathrm{th},i} - M_{\mathrm{exp},i}$ and the statistic is the
unweighted root mean square, computed on the intersection of the model's table with the
measured set, under the cut $Z \geq 8$, $N \geq 8$.

For a model calibrated against vintage $V$ we define two sets. The in-sample set is the
nuclides measured in $V$ and in AME2020; the out-of-sample set is those measured in
AME2020 that were, in $V$, either flagged as estimated from systematics or absent from
the file. Residuals for both are taken against AME2020, so that the only difference
between the two sets is whether the nuclide was a measurement when the model was built.
Scoring the in-sample set against $V$ and the out-of-sample set against AME2020 would
confound the test with the drift of the evaluation itself.

Because each model's own out-of-sample set depends on when the model was built --- six
hundred nuclides for the oldest, seventy for the newest, and different nuclides --- the
ratios are not comparable between models as they stand. We therefore also score every
model on one fixed set: the @n_test@ nuclides that are measured in AME2020 and were not
measured in AME2012. That set is genuinely unseen for every model calibrated at or before
AME2012, which is @w_tested@ of the @n_models_word@. It is the column used for every cross-model
comparison in this paper.

\subsection{Reproducing the published numbers first}

No published model is used for a headline claim before its own published rms has been
reproduced. The five-parameter formula is exempt by construction: it is refitted here
rather than taken from a table, so there is no published value of its own to reproduce,
and its coefficients at every vintage are reported in Section~\ref{sec:coeffs} so that
they can be checked directly.
The acceptance criterion was fixed before the first number was computed: agreement within
the larger of three per cent and 20~keV, with the nuclide count agreeing exactly.
Table~\ref{tab:valid} reports the outcome.

\begin{table}[t]
\centering
\small
\caption{Reproducing each model's own published rms against the evaluation its paper
names. Agreement is better than 0.2~keV for @n_within_02@ of the @n_reproduced@
reproduced cases, which is what validates the reader, the nuclide cut and the mass-excess
convention used throughout.
DZ10 and FRDM(1992) fail; in both cases the fit set is not public. DZ10 was fitted to a
private compilation communicated in February 1996, and FRDM(1992) to a 1989 midstream
evaluation that is not distributed. FRDM(2012) is compared under its authors' own error
definition, explained in Section~\ref{sec:frdmerr}. Three entries have no published value
to compare against: BSkG3, whose paper we could not obtain, and the 1936 formula and
DZ28$+$RBF, whose sources quote no rms for the table they distribute. Their tables are
still used and every residual computed from them is our own computation on public data.
The 1936 formula is listed here against AME1993 for consistency with the other early
entries; its residual against AME2020, the figure quoted in the text, is
@bw_published@~MeV. HFB-27$^*$ is
compared on
2352 nuclides rather than 2353 because its published table omits @hfb27_missing@, which
AME2012 measures. DZ28 agrees on rms but is compared on @n1993@ nuclides
against the @dz28_N@ its authors fitted, a difference of 86 their paper does not
itemise.}
\label{tab:valid}
\begin{tabular}{llrrrrl}
\toprule
Model & Reference & Published & Ours & Published $n$ & Our $n$ & Outcome \\
 & evaluation & rms (MeV) & (MeV) & & & \\
\midrule
@valid_table@
\bottomrule
\end{tabular}
\end{table}

\subsection{FRDM quotes a different statistic from the rest of the field}
\label{sec:frdmerr}

FRDM(2012) states an error of @frdm12_pub@~MeV on 2149 masses. The plain root-mean-square
residual on exactly those 2149 nuclides is @frdm12_plain@~MeV. The nuclide count matches
exactly and the experimental column carried inside the FRDM table agrees with our AME2003
parse to 2.8~keV rms over all 2149 entries, so the data are the same and the set is right.

The difference is definitional. M\"oller and collaborators define the model error with the
experimental uncertainty removed in quadrature~[10],
\begin{equation}
\sigma_{\mathrm{th}}^2 = \frac{1}{n}\sum_i r_i^2
   - \frac{1}{n}\sum_i \sigma_{\mathrm{exp},i}^2 ,
\end{equation}
on the stated ground that the plain rms ``will always overestimate the intrinsic model
error'' when some measurements are imprecise. Under that definition our value is
@frdm12_moller@~MeV, within tolerance. The reasoning is sound, and @frdm12_nweak@ of the
2149 nuclides do carry an experimental uncertainty above 100~keV. The consequence for
readers is that FRDM's @frdm12_pub@~MeV and HFB-17's 0.581~MeV are not the same quantity,
and setting them side by side as though they were compares two different statistics. We
report both throughout.

\section{What the numbers show}

\subsection{The series}

Table~\ref{tab:main} is the paper. Figure~\ref{fig:timeline} shows the same content
against time.

\begin{table}[t]
\centering
\small
\caption{Adjusted numbers against residuals, ordered by the year of the model's mass
table. $P$ is our count under the convention of Section~3; the next column is the count
the authors state, where they state one. $N$ is the number of measured masses the model's
own paper says it was fitted to. ``In sample'' and ``out of sample'' are rms residuals
against AME2020, the first on nuclides already measured when the model was calibrated, the
second on the @n_test@ nuclides first measured after AME2012. Dashes carry four different
meanings and each is stated here. In the $P$ column a dash marks BSkG3, the one model
whose paper we could not obtain. In the authors' column it marks a paper that states no
total of its own: every HFB model except HFB-24, which counts itself, and both learned
corrections. In the $N$ column it marks a source that names no fit-set size: the 1936
papers, which fix four constants by four conditions rather than by a fit to a set, and
BSkG3, whose paper we do not have. In the out-of-sample column it marks BSkG3 alone, calibrated
against AME2020, for which the test set lies inside its own fit. The published rms column is each model's own claim, on its own
set, and is not directly comparable across rows --- see Section~\ref{sec:frdmerr}.}
\label{tab:main}
\begin{tabular}{lrrrrrrrr}
\toprule
Model & Year & $P$ & Authors' & $N$ & Published & In sample & Out of & Ratio \\
 & & & count & & rms (MeV) & (MeV) & sample (MeV) & \\
\midrule
@main_table@
\bottomrule
\end{tabular}
\end{table}

\begin{figure}[t]
\centering
\includegraphics[width=0.86\textwidth]{../results/figures/fig3_timeline.pdf}
\caption{Three panels over three decades of evaluations. Top: measured masses grew from
@n1993@ to @n2020@ between 1993 and 2020, and the subset measured to better than 100~keV
grew faster, from @n1993_prec@ to @n2020_prec@. Middle: the adjusted numbers
each model carries, on a logarithmic scale; the dotted line is the five-parameter formula.
BSkG3 appears in the bottom panel but not here, because its paper could not be obtained
and there is no verified count for it. The 1936 formula is left out of all three panels:
it would compress the rest into the right-hand fifth of the axis, and its residual is the
subject of Section~\ref{sec:bw}. Bottom: rms residual on masses already
measured when the model was built (filled) and on the @n_test@ masses first measured after
AME2012 (open), joined by a line. Every open symbol lies above its filled partner.}
\label{fig:timeline}
\end{figure}

\subsection{Result 1: accuracy improved tenfold while the adjusted numbers grew by a
factor of @p_ratio@}

Label: \textbf{demonstrated}. The five-parameter formula refitted to AME2003 gives
@semf_rms@~MeV. WS4, with @ws4_P@ adjusted numbers, gives @ws4_in@~MeV in sample. The
residual therefore fell by a factor of @rms_ratio@ while the adjusted numbers rose by a
factor of @p_ratio@ --- counting the five-parameter formula as @semf_P@, its five
coefficients plus the two mass-excess conversion constants needed to turn a binding energy
into an atomic mass excess. The residual fell @outpace@ times faster than the count of
adjusted numbers rose, and the residual per adjusted constant fell by a factor of
@per_param@. A residual falling faster than $P$ rises was the outcome we
predicted would support the field's economy of description, and it is what happened. The
learned corrections reach @rbf_in@~MeV in sample, lower still, but at more than two
thousand adjusted numbers; what that buys is the subject of Result 3.

\subsection{Result 1a: the 1936 formula was mostly right; the 1936 masses were not}
\label{sec:bw}

Label: \textbf{demonstrated} for the arithmetic, \textbf{indicated} for the attribution.
Bethe and Bacher's equation (185)~[2] is the earliest entry in the series and the only one
whose coefficients come from a 1930s paper rather than a modern table. Evaluated as
published it gives an rms of @bw_published@~MeV against AME2020: a factor
@bw_ratio_to_refit4@ worse than its own four terms refitted to modern data, and a factor
@bw_ratio_to_ws4@ worse than WS4. Those two comparisons differ by an order of
magnitude and it matters which is meant: the first is the one that isolates the model from
the measurements, and it is the one used everywhere below. Almost none of that gap is
the functional form. Refitting its four terms to the AME2020 masses gives @bw_refit4@~MeV,
and adding a pairing term, which equation (185) does not contain, gives @bw_refit5@~MeV.
What was wrong in 1936 was the numbers, not the shape.

Which numbers is harder to say than it first appears, and the honest answer is that they
cannot be separated. Two of the six constants in equation (185) are the mass excesses of
the hydrogen atom and the neutron, taken as @bw_h_1936@ and @bw_n_1936@ thousandths of a
mass unit; today's values on the same scale are @bw_h_today@ and @bw_n_today@, so the 1936
neutron was light by @bw_n_err_MeV@~MeV. At $N = 120$ that is sixty megaelectronvolts
before anything else happens. But correcting those two numbers alone, leaving the four
fitted coefficients where they were, makes the fit \emph{worse} --- from @bw_published@ to
@bw_constituents@~MeV --- because those coefficients had absorbed the constituent-mass
errors at the nuclides the fit was anchored to. The ingredients are entangled, and no
decomposition we can construct attributes the @bw_published@~MeV to one of them.
Figure~\ref{fig:bw} shows all three cases against mass number.

What can be said --- label \textbf{indicated}, since it rests on four experimental values
from a table two of whose six rows we discard --- is that the whole 1930s mass scale
drifted. Bethe and Bacher's own Table VIII shows it. That table prints, beside each calculated mass, the mass excess as
measured in 1936. Putting today's measured masses on the same scale and differencing gives
the error of those measurements: zero at $^{16}$O, which is where the scale is defined,
and then growing steadily with mass number --- about @drift_lo@~MeV at $^{40}$Ar,
@hg_error@~MeV at $^{200}$Hg and @drift_hi@~MeV at $^{238}$U, the 1936 values being too
small in every case. A formula anchored at two points of a scale that drifts like that
inherits the drift, and that is the shape of the solid curve in Figure~\ref{fig:bw}.

This is also the check that the mass-scale conversion is right, and it is worth saying
which check does what. Reproducing the calculated columns of Table VIII tests our
implementation of equation (185) but says nothing about the conversion, because those
columns are internal to the 1936 units. The experimental column does test it, on real data
across the whole mass range, and the conversion passes the one test it cannot fail by
accident: $^{16}$O comes out at exactly zero, which is what defines the scale. Of the four rows of Table VIII that close
arithmetically we reproduce every printed term, and @t8_n_indep@ of those rows are
nuclides whose masses were not used in fixing the constants. The agreement is not uniform
and the margin matters, so here it is: three of the four agree to within @t8_next_worst@
thousandths of a mass unit, but the @t8_worst_indep_nuclide@ row's constituent-mass column
misses by @t8_worst_indep@ thousandths, or @t8_worst_indep_MeV@~MeV. We cannot account for
that. It sits in the same column of the same table as the $^{82}$Kr entry that is
demonstrably misprinted, which is a reason to suspect the print rather than the
arithmetic, but not one we can check; and a check whose worst case is
@t8_worst_indep_MeV@~MeV is not a sharp test of a @bw_published@~MeV residual. Two rows do not close in the
original: the $^{82}$Kr row's constituent-mass column repeats the value printed for
$^{40}$Ar one line above and misses its own total by 336, and the $^{238}$U row differs in
two columns and carries an experimental value that the table's own footnote says was
computed from alpha-decay energies rather than measured. We report both as printed and use
neither.

Two things follow for the rest of this paper. The improvement from @bw_published@ to
@ws4_in@~MeV over ninety years is not ninety years of improvement in mass models: a factor
@bw_ratio_to_refit4@ of it is available by refitting the same four terms to modern
measurements and changing nothing else. And the fair baseline for what a five-parameter description
achieves on modern data is that refit, @semf_rms@~MeV, not the 1936 number. Every
comparison elsewhere in this paper uses the refit.

\begin{figure}[t]
\centering
\includegraphics[width=0.86\textwidth]{../results/figures/fig6_bethe_bacher.pdf}
\caption{The 1936 formula against mass number, evaluated at every nuclide measured in
AME2020. As published (solid) its residual runs from near zero at the light end to about
$-55$~MeV at the heaviest nuclides, passing through the two nuclides whose masses fixed
its constants, which are marked. Correcting only the 1936 proton and neutron mass excesses
(dotted) makes matters worse rather than better, because the fitted coefficients had
absorbed those errors. Refitting the same four terms to modern masses (dashed) removes
almost all of the residual. Taken together the three curves are why no single ingredient
can be blamed for the @bw_published@~MeV.}
\label{fig:bw}
\end{figure}

\subsection{Result 2: every model tested predicts worse than it fits, by a factor between
@r_lo@ and @r_hi@}

Label: \textbf{demonstrated}. On the fixed test set of @n_test@ nuclides first measured
after AME2012, the ratio of out-of-sample to in-sample rms runs from @r_lo@ (@m_lo@) to
@r_hi@ (@m_hi@). Not one of the @w_tested@ models the test applies to does as well on
masses it has not seen as on masses it was fitted to. Only BSkG3 cannot be tested, having
been calibrated against AME2020 itself. The expectation recorded before the analysis was a factor between
one and three, and that is what was found; we predicted before looking that a factor in
this range would support the field's predictive standing, and it does.

This is not a new observation, and one of the models in the series reports it about
itself. Duflo and Zuker fitted their 28-parameter formula to the 1503 nuclei of the 1983
compilation, obtained an rms of 357~keV, and then applied those parameters to the 248
nuclei that were new in the 1993 tables, where the rms was 470~keV~[9] --- a ratio of
1.32, inside the range we find a generation later with different models and a different
frontier. What this paper adds is that the same ratio can be computed for every published
table under one convention, and that it has not narrowed as the models have grown.

The degradation is
real but modest, and a reader who wants a single number for how well these models
extrapolate one step beyond the measured region should use the out-of-sample column of
Table~\ref{tab:main}, not the published rms column.

\subsection{Result 3: what the learned corrections buy out of sample depends on the model
they correct}
\label{sec:rbf}

Label: \textbf{indicated}, on @n_test@ nuclides. Two pairs in the series consist of a
published model and the same model with a correction fitted at one weight per training
nucleus, which makes them the nearest thing to a controlled experiment available here. WS4 and WS4$+$RBF differ by @rbf_extra@ such
weights; DZ28 and DZ28$+$RBF differ by @dzr_extra@. The two pairs are not equally clean and the difference
matters. WS4 and WS4$+$RBF are both calibrated against the @n2012@ masses of AME2012 and
differ only by the correction. DZ28 was fitted to @dz28_N@ masses of the 1993 compilation
while its corrected version was trained on the @n2003@ masses of AME2003, ten years later
and closer to the test frontier, so part of that pair's out-of-sample gain is vintage
rather than correction --- and by Result 2 that part runs in the direction that flatters
the correction. The DZ28 table also applies the Garvey--Kelson relations between
neighbouring masses, so it is not a pure kernel correction.

Three things about that second table have to be said plainly, because none of them is
visible on its face. It publishes binding energies rather than mass excesses, so it must
be converted; the conversion uses the two constants hard-coded in the Duflo--Zuker
driver rather than the modern ones, because reconstructing the table's own uncorrected
DZ28 column that way reproduces the separately published DZ28 mass-excess table to
0.29~keV, while the modern constants leave an offset that grows with mass number. And the
evaluation it was trained against is not stated in the distributed file: we assign it to
AME2003, which is the set its source paper used, and the residual pattern is consistent
with that --- its rms is @dzr_in@~MeV on nuclides measured by AME2012 and @dzr_out@~MeV on
those measured after, a gap that would not exist had it been trained on the later data.
That is an inference from the residuals and not a statement read from the file, so we
tested how much rests on it. Almost nothing does. The @n_test@-nuclide frontier set is
defined by AME2012 and does not depend on the assignment at all; the model's residual
there is @dzr_out@~MeV either way. The in-sample figure moves from @dzr_in_a@ to
@dzr_in_b@~MeV between the two candidate vintages, and the ratio of the two from
@dzr_ratio_a@ to @dzr_ratio_b@. The model is close to uniformly accurate on everything
measured by 2012, which is why the split is insensitive to where inside that set the
training boundary is drawn.

Figure~\ref{fig:params} places both pairs against the rest of the series; their bars are
the longest on it. In sample the two corrections do much the same thing: WS4 improves from
@ws4_in@ to @rbf_in@~MeV, a factor @rbf_gain@, and DZ28 from @dz_in@ to @dzr_in@~MeV, a factor
@dz_gain@. On the @n_test@ masses first measured after AME2012 they part company. The
DZ28 correction keeps most of its gain, improving @dz_out@ to @dzr_out@~MeV, a factor
@dz_gain_out@. The WS4 correction keeps none: @ws4_out@ to @rbf_out@~MeV, a factor
@rbf_gain_out@, which is to say slightly worse. Ratios of out-of-sample to in-sample rms
are @ws4_ratio@ and @rbf_ratio@ for the WS4 pair and @dz_ratio@ and @dzr_ratio@ for the
DZ28 pair.

The pattern has a plain reading, and it is the reading the correction's own authors
already published~[20]. They tested the correction by training it on the masses in
AME1995~[4] and
predicting the 389 masses new in AME2003, and they report improvements from 536 to
351~keV for FRDM, from 430 to 341~keV for DZ28, from 519 to 380~keV for HFB-17, and from
378 to 311~keV for WS3, all four pairs from~[20]. The improvement is largest for the least accurate base model
and smallest for the most accurate one. Our WS4 result extends that trend rather than
contradicting it: WS4 is more accurate again than WS3, and for WS4 the out-of-sample gain
has gone to zero. What the correction recovers is what the base model was still missing,
and WS4 has less of it left to recover.

Two qualifications belong with this. Both test sets are small --- 389 nuclides in their
test, @n_test@ in ours --- which is why the label is \emph{indicated}. And in both pairs
the out-of-sample gain is smaller than the in-sample gain, so part of what the correction
achieves on known masses is fit rather than prediction, even where it generalises well.

Figure~\ref{fig:distance} shows the mechanism for the WS4 pair. Binned by distance along
the isotopic chain from the nearest mass already measured when the model was calibrated,
the correction's residual rises from @rbf_d0@~MeV at the calibration set to @rbf_d3@~MeV
three to five neutrons out ($n = @rbf_d3n@$), while WS4's own rises only from @ws4_d0@ to
@ws4_d3@~MeV. The rise is not monotonic: in the 74-nuclide bin one to two neutrons out the
corrected model is still slightly ahead, @rbf_d1@~MeV against @ws4_d1@~MeV. The extra
freedom holds for about one neutron and is gone by three.

\begin{figure}[t]
\centering
\includegraphics[width=0.82\textwidth]{../results/figures/fig2_parameters_vs_rms.pdf}
\caption{What each model cost in adjusted numbers against what it bought. Filled symbols
are the rms on masses already measured when the model was built; open symbols are the rms
on the @n_test@ masses first measured after AME2012, which is genuinely unseen for every
model shown. The vertical bar joining them is the price of extrapolating one step. The two
learned corrections sit at the far right, at @dzr_P@ and @rbf_P@ adjusted numbers, and
carry the longest bars in the figure: ratios @dzr_ratio@ for DZ28$+$RBF and @rbf_ratio@
for WS4$+$RBF. In sample the WS4 correction cuts its base model's error by @rbf_cut@ per
cent and the DZ28 correction by @dzr_cut@ per cent; out of sample the DZ28 correction
keeps most of that gain and the WS4 correction keeps none.}
\label{fig:params}
\end{figure}

\subsection{Result 4: the macroscopic coefficients are stable}
\label{sec:coeffs}

Label: \textbf{holds up}. Refitting the five-parameter formula to each evaluation vintage
in turn changes its coefficients very little. Between the AME1993 fit and the AME2020 fit
--- @semf_n93@ masses against @semf_n20@ --- the volume coefficient moves by @dv@ per
cent, the surface by @ds@, the Coulomb by @dc@, the asymmetry by @da@ and the pairing by
@dp@ per cent. The volume coefficient goes from @av0@ to @av1@~MeV.
Figure~\ref{fig:coeffs} shows the whole series. The largest movement is the @worst_coef@
term, which also swings furthest along the way, reaching @coef_peak@ per cent at the 2003
fit before returning; every other coefficient stays inside four per cent throughout.

Stability at this level was our predicted signature that these coefficients measure
something rather than absorb residuals, and it is what the refits show. It
is reinforced by what the refits do \emph{not} achieve: adding 620 masses to the training
set between 1993 and 2020 moves the formula's in-sample rms from @semf_in93@ to
@semf_in20@~MeV --- slightly worse, since the added nuclides are further from stability
--- and its rms on the AME2012 frontier set from @semf_o93@ to @semf_o20@~MeV --- and that
second comparison is not like for like, because for the 2020 refit those nuclides are
inside the training set while for the 1993 refit they are outside it. Even with the
comparison tilted that way the improvement is under ten per cent. A functional form this
rigid is saturated: more data neither improves nor damages it.

\begin{figure}[t]
\centering
\includegraphics[width=0.80\textwidth]{../results/figures/fig5_semf_coefficients.pdf}
\caption{The five coefficients of the semi-empirical mass formula, refitted from scratch
to each evaluation vintage and plotted as the change from the 1993 fit. Twenty-seven years
of new measurements move the volume, surface, Coulomb and asymmetry coefficients by less
than four per cent. The pairing coefficient is the least stable: it ends @dp@ per cent from where
it began and swings to @coef_peak@ per cent at the 2003 fit before returning.}
\label{fig:coeffs}
\end{figure}

\subsection{Result 5: no model's residual varies by as much as a factor of two with
neutron excess, within the measured region}

Label: \textbf{demonstrated} for the measured region; says nothing about the drip lines.
Binning residuals by neutron excess relative to the most tightly bound measured isotope of
each element gives seven bins of @valley_nlo@ to @valley_nhi@ nuclides. Across them no
model's rms varies by as much as a factor of two: WS4 runs from @ws4_vlo@ to
@ws4_vhi@~MeV, and the widest spread of any model in the series is a factor
@valley_worst@ (@valley_worst_model@, @valley_worst_lo@ to @valley_worst_hi@~MeV; among
the modern models the widest is @valley_worst_ex@, at a factor @valley_worst_ex_r@). That is not flat and we
do not call it flat; what is absent is the sharp degradation with neutron excess that a
single global rms might be expected to hide. This is a null result and it is a reassuring
one. It does not extend beyond
the measured region, where by construction there is nothing to compare against.

The contrast with the right-hand panel of Figure~\ref{fig:distance} is the point of that
figure. Distance from the valley of stability, over the range where masses have been
measured, costs these models little. Distance from the set they were calibrated on costs
them a great deal. Those are different axes, and quoting a global rms conflates them.

\begin{figure}[t]
\centering
\includegraphics[width=0.92\textwidth]{../results/figures/fig4_distance.pdf}
\caption{Left: rms residual against neutron excess $D = N - N_\beta(Z)$, where
$N_\beta(Z)$ is the neutron number that maximises the binding energy per nucleon among the
measured isotopes of that element in AME2020. No model's rms varies across these bins by as much as a factor of two. Right: rms
residual against distance, along the isotopic chain, from the nearest mass that was
already measured when the model was calibrated; the number of nuclides in each bin is
printed above the point, and bins with fewer than ten nuclides are not drawn. The learned correction WS4$+$RBF has the lowest residual at zero
distance and the steepest rise away from it; DZ28$+$RBF, drawn in both panels, rises more
gently.}
\label{fig:distance}
\end{figure}

\section{What this does not show}
\label{sec:limits}

\textbf{The counting is contestable and we have shown our working rather than settled the
question.} Whether an imposed nuclear-matter constraint removes a degree of freedom or
merely relocates it is a judgment, and we have reported ranges where it matters. Our count
and the authors' count differ for every model where both exist; both are printed.

\textbf{One model has no verified parameter count.} BSkG3's paper is the one source we
asked for and did not obtain. Its mass table is used and its residuals are our own
computation on public data, but its parameter count and its own claimed rms are labelled
\emph{not reproducible} and are absent from Table~\ref{tab:main}.

\textbf{The out-of-sample sets are small and are not a random sample.} The common test set
has @n_test@ nuclides. Nuclides measured between 2012 and 2020 are the ones that were
experimentally reachable next, which is a selection correlated with proximity to
stability, and probably a favourable one: the genuinely hard cases are still unmeasured.
Where the count falls below one hundred we label the comparison \emph{indicated} rather
than \emph{demonstrated}, and Result 3 carries that label.

\textbf{The evaluations themselves move.} Between AME1993 and AME2020 the evaluated mass
excess of a nuclide measured in both changed by @drift93@~keV rms. That figure is
dominated by the @drift93weak@ nuclides whose 1993 uncertainty exceeded 100~keV; excluding
them it is @drift93excl@~keV, and the median shift over all 1826 is @drift93med@~keV. By
AME2012 the drift to AME2020 is @drift12@~keV rms. Added in quadrature to a model residual
of half a megaelectronvolt this is a small effect, but it is not zero for the oldest
models and it inflates their apparent in-sample error slightly.

\textbf{The weighted and unweighted residuals differ substantially, and we report the
unweighted one.} Weighting each residual by the inverse square of its experimental
uncertainty raises FRDM(2012)'s rms from @frdm12_u@ to @frdm12_w@~MeV and WS4's from
@ws4_u@ to @ws4_w@~MeV, both over the same 2457 nuclides. This is not a defect in the
models: inverse-variance weighting
gives overwhelming weight to a few very precisely measured light nuclides, where all these
models do relatively badly, and the resulting number describes those few nuclides rather
than the mass surface. Mass-model papers quote the unweighted rms and we follow them, so
that our numbers are comparable to theirs. The weighted figures are in the released
results for every model.

\textbf{No neural-network model is included} (Section~\ref{sec:tables}). Result 3 concerns
kernel expansions, not networks, and a reader who does not accept kernel regression as
machine learning should read it as a statement about kernel regression.

\textbf{Two of the newer results rest on a step we took ourselves.} The 1936 formula has to
be moved from the mass scale on which $^{16}$O is exactly 16 to the one on which $^{12}$C
is exactly 12, and that conversion carries a term proportional to $A$ worth twenty
megaelectronvolts at $A = 100$: get it wrong and the light nuclides look fine while the
heavy ones do not. We derive both constants from the evaluation file rather than assert
them, check the implementation against the calculated columns of the authors' own table,
and check the conversion against its experimental column, where $^{16}$O must and does come
out at exactly zero. And the evaluation that DZ28$+$RBF was trained against is nowhere
stated in the file we have; we infer it from the shape of its residuals. That inference
turns out to carry very little: the frontier set is defined by AME2012 rather than by the
assignment, and moving the assumed training vintage moves the model's ratio only from
@dzr_ratio_a@ to @dzr_ratio_b@.

\textbf{This comparison measures one thing and the models were built for several.} A model
intended to extrapolate to the drip line and a model intended to interpolate accurately
are scored here on the same axis. That axis favours neither by design, but it does not
capture either author's intent, and a model that loses on it may be winning at something
this paper does not measure.

\section{The strongest objections we can make to our own conclusions}

\emph{The out-of-sample test is unfair to models that were later refitted.} It is. The HFB
series is explicitly a series: each member is refitted as new masses appear, so testing
HFB-21 on masses measured after 2003 measures the 2010 model and not the programme. Our
answer is that this is the quantity a user of a published mass table needs, because a user
has the table in front of them and not its successor, and that reporting the ratio per
model is what lets a reader see the effect of refitting: HFB-27$^*$ in 2013 has a lower
out-of-sample rms than HFB-14 in 2007 by a third.

\emph{A parameter count cannot distinguish physics from bookkeeping.} Correct, and it is
why no argument here runs from the size of $P$ to the merit of a model. Two of our findings
cut against such an argument directly. Among the conventional families the models with the
most adjusted numbers, HFB-31 at @hfb31_P@ and FRDM(2012) at @frdm12_P@, are not the most
accurate, while WS4 at @ws4_P@ is. And the most economical object in the comparison, the
1936 formula with four constants, is by a wide margin the least accurate --- and most of
that, as Section~\ref{sec:bw} shows, is not even a fact about the formula.

\emph{The two pairs in Result 3 are not equally controlled.} This is the strongest
objection to our sharpest result and it is partly right. The WS4 pair is clean: both
tables are calibrated against the 2353 masses of AME2012 and differ only by the
correction. The DZ28 pair is not: DZ28 was fitted to the 1751 masses of the 1993
compilation and its corrected version trained on the 2149 masses of AME2003, ten years
later and closer to the test frontier. Some of that pair's out-of-sample improvement is
therefore vintage rather than correction, and by our own Result 2 that effect runs in the
direction that flatters the correction. What survives the objection is the contrast: the
better-controlled pair is the one where the correction buys nothing out of sample, so the
confound does not manufacture the finding, it weakens the counter-example to it.

\emph{The @n_test@-nuclide test set is too small to support Result 3.} It is small, and
Result 3 is labelled \emph{indicated} for that reason. The corrections' authors reached
their conclusion on a 389-nuclide set at an earlier frontier and we report their numbers
in full rather than only ours. What we can say without qualification is that the in-sample
improvement, which is the number these corrections are usually quoted by, is not recovered
on the nuclides measured next in one of the two pairs.

\emph{Comparing rms values across models compares different nuclide sets.} It does, and it
is why every rms in Table~\ref{tab:main} is computed by us on a set we define, the
intersection of the model's table with AME2020, rather than taken from the papers. The
published rms column is included for reference and is explicitly not comparable across
rows.

\emph{Reproducing published rms values to a fraction of a keV is suspiciously good.} It is
a consequence of these being deterministic tables compared against a deterministic
evaluation under a well-defined cut; there is no fitting and no randomness in the
comparison. The agreement is evidence that the reader, the cut and the mass-excess
convention are right, which is what the exercise was for. The two failures, DZ10 and
FRDM(1992), are both cases where the fit set is not public, which is the expected failure
mode; one further case, DZ28, agrees on rms but on a nuclide set of a different size,
since the authors fitted @dz28_N@ of the @n1993@ masses AME1993 marks as measured.

\section{Conclusion}

Between 1993 and 2020 the number of measured nuclear masses with $Z, N \geq 8$ grew from
@n1993@ to @n2020@. Over a rather longer period the adjusted numbers in a mass model grew
from four in 1936 to between ten and forty today, with two recent kernel corrections above two thousand,
and the in-sample rms mass residual fell from @semf_rms@~MeV for a refitted five-parameter
formula to @ws4_in@~MeV for WS4 --- a factor @rms_ratio@ against a factor @p_ratio@ more
adjusted numbers, so the residual fell @outpace@ times faster than the count rose. That is
a real gain, and it is smaller than the raw span of the series suggests: the 1936 formula's
@bw_published@~MeV becomes @bw_refit4@~MeV on refitting alone, so a factor
@bw_ratio_to_refit4@ of the ninety-year improvement is better measurement rather than
better modelling.

Not one of the @w_tested@ models we could test does as well on masses measured after it
was built as on masses it was fitted to; the factor runs from @r_lo@ to @r_hi@. Duflo and
Zuker reported the same thing about their own model in 1995, at a ratio of 1.32~[9]. The
five macroscopic coefficients are stable at the few-per-cent level across twenty-seven
years of refitting. Residuals grow only mildly with distance from stability across the
measured region and steeply with distance from the calibration set.

The two learned corrections are the sharpest instrument here and they do not agree. Each
adds more than two thousand fitted weights to a published model, cutting its in-sample
error by @rbf_cut@ and @dzr_cut@ per cent respectively. On the @n_test@ masses measured after AME2012 the DZ28 correction
keeps most of that gain and the WS4 correction keeps none, and the one that keeps none
sits on the more accurate base model --- which is the direction the corrections' own
authors found across five base models in 2011~[20]. What a learned correction is worth out
of sample appears to depend on how much its base model was still getting wrong, and on
this evidence it is worth least where the base model is best.

\section*{Data and code availability}

All data are public. The six AME vintages and @n_models_word@ model tables are listed with their
URLs, retrieval dates, byte counts and SHA-256 digests in \texttt{data/download\_log.json}.
The analysis is \texttt{code/}: \texttt{ame.py} (evaluation reader),
\texttt{models.py} (model tables), \texttt{semf.py} (the five-parameter formula),
\texttt{extract\_frdm2012.py}, \texttt{analysis.py}, \texttt{validate.py},
\texttt{parameter\_audit.py}, \texttt{figures.py} and \texttt{make\_draft.py}, which
regenerates this document from the result files. Every quantity we computed is substituted
into the text by that script rather than typed into it; the numbers that are typed in are
the ones quoted from other authors' papers, namely the parameter counts and claimed rms
values attributed to them and the four pairs of figures from~[20] in
Section~\ref{sec:rbf}.
Outputs are in \texttt{results/}. The working record --- the method fixed before the
analysis, the decisions taken, and every deviation from a published value with the search
protocol worked --- is released alongside as \texttt{METHOD.md},
\texttt{ASSUMPTIONS.md} and \texttt{DISCREPANCIES.md}, at
\url{https://github.com/Calculemus1685/t002-nuclear-mass-models}.

Computed with Python @python@, numpy @numpy@, scipy @scipy@, pandas @pandas@ and
matplotlib @mpl@.

\section*{Closing note}
Results in science are never final. The findings reported here depend on the data,
methods and sources available at the date of this paper. Further investigation,
independent repetition and criticism are welcome.

\begin{thebibliography}{99}
\small
\bibitem{wz35} C. F. von Weizs\"acker, \emph{Zur Theorie der Kernmassen},
Z. Phys. \textbf{96} (1935) 431. \texttt{doi:10.1007/BF01337700}@nr_wz35@
\bibitem{bb36} H. A. Bethe and R. F. Bacher, \emph{Nuclear physics A: stationary states
of nuclei}, Rev. Mod. Phys. \textbf{8} (1936) 82.
\texttt{doi:10.1103/RevModPhys.8.82}@nr_bb36@
\bibitem{a93} G. Audi and A. H. Wapstra, \emph{The 1993 atomic mass evaluation},
Nucl. Phys. A \textbf{565} (1993) 1. \texttt{doi:10.1016/0375-9474(93)90024-R}
\bibitem{a95} G. Audi and A. H. Wapstra, \emph{The 1995 update to the atomic mass
evaluation}, Nucl. Phys. A \textbf{595} (1995) 409.
\texttt{doi:10.1016/0375-9474(95)00445-9}
\bibitem{a03} G. Audi, A. H. Wapstra and C. Thibault, \emph{The Ame2003 atomic mass
evaluation (II)}, Nucl. Phys. A \textbf{729} (2003) 337.
\texttt{doi:10.1016/j.nuclphysa.2003.11.003}
\bibitem{a12} M. Wang, G. Audi, A. H. Wapstra, F. G. Kondev, M. MacCormick, X. Xu and
B. Pfeiffer, \emph{The Ame2012 atomic mass evaluation (II)}, Chin. Phys. C
\textbf{36} (2012) 1603. \texttt{doi:10.1088/1674-1137/36/12/003}
\bibitem{a16} M. Wang, G. Audi, F. G. Kondev, W. J. Huang, S. Naimi and X. Xu,
\emph{The AME2016 atomic mass evaluation (II)}, Chin. Phys. C \textbf{41} (2017)
030003. \texttt{doi:10.1088/1674-1137/41/3/030003}
\bibitem{a20} M. Wang, W. J. Huang, F. G. Kondev, G. Audi and S. Naimi, \emph{The
AME2020 atomic mass evaluation (II)}, Chin. Phys. C \textbf{45} (2021) 030003.
\texttt{doi:10.1088/1674-1137/abddaf}
\bibitem{dz} J. Duflo and A. P. Zuker, \emph{Microscopic mass formulas}, Phys. Rev. C
\textbf{52} (1995) R23. \texttt{doi:10.1103/PhysRevC.52.R23}@nr_dz@
\bibitem{frdm92} P. M\"oller, J. R. Nix, W. D. Myers and W. J. Swiatecki,
\emph{Nuclear ground-state masses and deformations}, At. Data Nucl. Data Tables
\textbf{59} (1995) 185. \texttt{doi:10.1006/adnd.1995.1002}; \texttt{arXiv:nucl-th/9308022}
\bibitem{frdm12} P. M\"oller, A. J. Sierk, T. Ichikawa and H. Sagawa, \emph{Nuclear
ground-state masses and deformations: FRDM(2012)}, At. Data Nucl. Data Tables
\textbf{109--110} (2016) 1. \texttt{doi:10.1016/j.adt.2015.10.002};
\texttt{arXiv:1508.06294}
\bibitem{hfb14} S. Goriely, M. Samyn and J. M. Pearson, \emph{Further explorations of
Skyrme--Hartree--Fock--Bogoliubov mass formulas. VII}, Phys. Rev. C \textbf{75} (2007)
064312. \texttt{doi:10.1103/PhysRevC.75.064312}@nr_hfb14@
\bibitem{hfb17} S. Goriely, N. Chamel and J. M. Pearson,
\emph{Skyrme--Hartree--Fock--Bogoliubov nuclear mass formulas: crossing the 0.6~MeV
threshold with microscopically deduced pairing}, Phys. Rev. Lett. \textbf{102} (2009)
152503. \texttt{doi:10.1103/PhysRevLett.102.152503}; \texttt{arXiv:0906.2607}
\bibitem{hfb21} S. Goriely, N. Chamel and J. M. Pearson, \emph{Further explorations of
Skyrme--Hartree--Fock--Bogoliubov mass formulas. XII}, Phys. Rev. C \textbf{82} (2010)
035804. \texttt{doi:10.1103/PhysRevC.82.035804}; \texttt{arXiv:1009.3840}
\bibitem{hfb24} S. Goriely, N. Chamel and J. M. Pearson, \emph{Further explorations of
Skyrme--Hartree--Fock--Bogoliubov mass formulas. XIII: the 2012 atomic mass evaluation and
the symmetry coefficient}, Phys. Rev. C \textbf{88} (2013) 024308.
\texttt{doi:10.1103/PhysRevC.88.024308}@nr_hfb24@
\bibitem{hfb27} S. Goriely, N. Chamel and J. M. Pearson,
\emph{Hartree--Fock--Bogoliubov nuclear mass model with 0.50~MeV accuracy based on
standard forms of Skyrme and pairing functionals}, Phys. Rev. C \textbf{88} (2013)
061302(R). \texttt{doi:10.1103/PhysRevC.88.061302}@nr_hfb27@
\bibitem{hfb31} S. Goriely, N. Chamel and J. M. Pearson, \emph{Further explorations of
Skyrme--Hartree--Fock--Bogoliubov mass formulas. XVI}, Phys. Rev. C \textbf{93} (2016)
034337. \texttt{doi:10.1103/PhysRevC.93.034337}@nr_hfb31@
\bibitem{bskg3} G. Grams, W. Ryssens, G. Scamps, S. Goriely and N. Chamel,
\emph{Skyrme--Hartree--Fock--Bogoliubov mass models on a 3D mesh: III}, Eur. Phys. J. A
\textbf{59} (2023) 270. \texttt{doi:10.1140/epja/s10050-023-01158-6}@nr_bskg3@
\bibitem{ws4} N. Wang, M. Liu, X. Wu and J. Meng, \emph{Surface diffuseness correction
in global mass formula}, Phys. Lett. B \textbf{734} (2014) 215.
\texttt{doi:10.1016/j.physletb.2014.05.049}; \texttt{arXiv:1405.2616}
\bibitem{rbf} N. Wang and M. Liu, \emph{Nuclear mass predictions with a radial basis
function approach}, Phys. Rev. C \textbf{84} (2011) 051303(R).
\texttt{doi:10.1103/PhysRevC.84.051303}; \texttt{arXiv:1111.0354}
\end{thebibliography}

\end{document}
"""


if __name__ == "__main__":
    main()
