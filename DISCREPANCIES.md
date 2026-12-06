# DISCREPANCIES — T002

Every deviation between a number I computed or counted and a number a source states.
Each entry: what disagrees, by how much, the search protocol worked (`METHOD.md` §6),
and the status.

Status values: `resolved — my error` / `resolved — source error` /
`resolved — different definition` / `unresolved — not reproducible`.

---

## D1 — FRDM(1992) table row count

**Disagreement.** The RIPL-3 readme for `mass-frdm95.dat` states the table contains
8979 nuclei. The file has 9073 data rows, 94 more.

**Protocol.** Counted rows carrying a value in the calculated-mass field `Mth`: exactly
8979. The extra 94 rows are light nuclides from A = 1 to A = 25, listed with an
experimental mass excess and an empty `Mth`, i.e. nuclides for which the FRDM table
gives no prediction. The FRDM(1992) table begins at ¹⁶O.

**Status.** `resolved — my error`. I counted lines rather than table entries. The reader
is 8979 rows; those are what the analysis uses.

---

## D2 — Two different fit statistics quoted for the Duflo–Zuker 10-parameter formula

**Disagreement.** The RIPL-3 readme states the 10-parameter formula "reproduces the 1950
experimental masses above He4 with an rms error of 574 keV". The header of the Fortran
source in the same directory, and the header of the mass table the AMDC distributes,
both state "Fit to the 1810 measured masses from Helium-4 and up with a
root-mean-square deviation (rms) of 506 keV".

**Protocol.** Both files were retrieved from the sources named in `download_log.json` and
both statements are literal quotations. The RIPL readme is signed "provided by S.
Goriely, 5 October 2000"; the source header is the authors' own and is dated February
1996. They describe different fit sets (1950 against 1810 masses), so they are not two
statements of the same number.

**Status.** `resolved — source error` in the sense that the two distributed descriptions
of the same formula disagree and neither is annotated. The authors' own file header is
used, and both numbers are reported wherever the DZ10 fit is discussed.

---

## D3 — The Duflo–Zuker 10-parameter rms cannot be reproduced

**Disagreement.** The authors state 506 keV on 1810 measured masses from ⁴He up. My best
match is 613 keV on 1956 masses (AME1995, no Z,N cut).

**Protocol.** Worked `METHOD.md` §6 in full. Mass excess against binding energy: the
distributed table gives mass excess directly and its ¹⁶O entry agrees with the
value the driver program prints. Units: MeV throughout, confirmed on ¹⁶O. The `#` flag:
excluded at every vintage. The Z,N cut: recomputed for no cut, A ≥ 4, Z,N ≥ 2 and
Z,N ≥ 8. The reference evaluation: recomputed against AME1993, AME1995 and AME2003.
The full grid of twelve combinations is in `results/`; the closest is AME1993 with
Z,N ≥ 8, giving 539 keV on 1837 masses. No combination reproduces 1810 masses, and none
reproduces 506 keV.

**Status.** `unresolved — not reproducible`. The formula was fitted to a private
compilation communicated to the AMDC in February 1996, which is not public. Every
statement about the DZ10 published rms is labelled `not reproducible`. The
28-parameter version reproduces to 1.2 keV (below) and carries the Duflo–Zuker family
in the comparison instead.

---

## D4 — FRDM quotes a different error statistic from the rest of the field

**Disagreement.** FRDM(2012) states an error of 0.5595 MeV on 2149 masses. Computing the
plain root-mean-square residual on exactly those 2149 nuclides gives 0.5811 MeV, 22 keV
higher and just outside the tolerance fixed in advance.

**Protocol.** The nuclide count matches exactly, so the set is right. The experimental
column carried inside the FRDM(2012) table itself was compared with my AME2003 parse:
they agree to 2.8 keV rms over all 2149 nuclides, maximum difference 5 keV, so the data
are the same. Reading the FRDM(1992) paper's definition section settles it: Möller et al.
define the model error with the experimental uncertainty removed in quadrature,
σ_th² = ⟨r²⟩ − ⟨σ_exp²⟩, on the stated ground that the plain rms "will always
overestimate the intrinsic model error" when some measurements are imprecise. Under that
definition my value is 0.5683 MeV, within the tolerance.

**Status.** `resolved — different definition`. FRDM(2012) counts as reproduced. Both
statistics are reported for the FRDM tables, because the difference is not negligible:
204 of the 2149 nuclides carry an experimental uncertainty above 100 keV, and quoting
FRDM's 0.5595 beside HFB-17's 0.581 as though they were the same quantity compares two
different numbers.

---

## D5 — FRDM(1992)'s published rms rests on a fit set that is not public

**Disagreement.** The paper states 0.669 MeV on 1654 masses from the 1989 midstream
evaluation of Audi, with four hand-made revisions to the sodium masses. My value on the
2149-nuclide set carried in the model's own distributed file is 0.6442 MeV under Möller's
definition and 0.6555 MeV as a plain rms.

**Protocol.** The 1989 midstream evaluation is not available from the AMDC or the IAEA
in machine-readable form; the earliest vintage I hold is AME1993. The set therefore
cannot be reconstructed, and no combination of cuts on a later vintage produces 1654
nuclides.

**Status.** `unresolved — not reproducible` for the published number. The agreement to
14 keV on a set 30 per cent larger is evidence that the table is being read correctly,
and is reported as that and not as a reproduction. FRDM(1992)'s residuals against
AME2020, which are my own computation on public data, are unaffected.

---

## D6 — WS4 distributes one constant more than its parameter table lists

**Disagreement.** The WS4 paper states "18 independent model parameters" and its Table I
lists exactly 18. The header of the mass table the authors distribute lists 22 named
constants: ten macroscopic, seven single-particle and five correction constants. Three of
the seven are integer switches (ZCOUL = −1, IMIRR = 1, IRES = 1), leaving 19
continuous constants against the paper's 18.

**Protocol.** The two lists were compared name by name. Every constant in Table I appears
in the distributed header. The extra one is `ct` = −0.7000, which appears in the
distributed header and in no table of the paper.

**Status.** `resolved — my count differs from the authors'`. Both counts are reported: 18
under the authors' convention, 19 continuous plus 3 switches under mine. The difference
does not affect any conclusion, and it is a small instance of the general point that a
distributed implementation carries numbers the paper does not enumerate.

---

## D7 — Five model papers could not be retrieved

**Disagreement.** Not a numerical disagreement: HFB-14, HFB-24, HFB-27, HFB-31 and BSkG3
are published in Physical Review C, Physical Review Letters and the European Physical
Journal A, none of which is openly retrievable, and none has an arXiv preprint that I
could locate. Their parameter counts and claimed rms values are therefore unverified.

**Protocol.** arXiv abstract pages, arXiv full text, arXiv e-print sources, the arXiv
API, and publisher pages were tried. HFB-17 (arXiv:0906.2607) and HFB-21
(arXiv:1009.3840) were retrieved this way and are used; the others were not.

**Status.** `unresolved — not reproducible`. All five were requested from the principal
on 2026-09-05. Their mass tables are used, and every residual computed from them is a
computation of mine on public data. No statement about their parameter counts or their
own claimed rms appears anywhere without the label `not reproducible`.

---

## D8 — The DZ28+RBF table publishes binding energies, not mass excesses

**Disagreement.** Not a disagreement with a source but a conversion that had to be
validated before the table could be used. `DZ28_RBF.txt` gives B(DZ28) and B(DZ28+RBF) in
MeV; every other table in this work gives atomic mass excess.

**Protocol.** The conversion is ME = Z·Δ_H + N·Δ_n − B. Converting the file's plain DZ28
column with the AME2020 values of Δ_H and Δ_n and comparing against the separately
published `du_zu_28.feb95` mass-excess table leaves a mean offset of −10.8 keV with a
4.5 keV scatter, the offset growing with A. Converting instead with the two constants
hard-coded in the Duflo–Zuker driver, 7.28903 and 8.07138 MeV, which are read out of the
Fortran source rather than typed in, leaves a mean of −0.05 keV and a scatter of 0.29 keV
over all 9210 rows.

**Status.** `resolved — different convention`. The model's own conversion constants are
used, and they were already counted as parameters of the model. The 0.29 keV agreement
with the independently published mass-excess table is what licenses the use of the
binding-energy file.

---

## D9 — The evaluation DZ28+RBF was trained against is not stated in the file

**Disagreement.** The distributed table cites Wang & Liu, Phys. Rev. C 84 (2011) 051303,
whose radial-basis-function correction was trained on the 2149 measured masses of AME2003.
The file header carries the date 2026-06-22, so it may have been regenerated since.

**Protocol.** The residual pattern was used to test whether it had been retrained on a
later evaluation. Against AME2020 the rms is 0.190 MeV on nuclides already measured in
AME2012 and 0.464 MeV on the 121 measured after it. A model trained on AME2020 masses
would show no such gap. The gap is a factor 2.4, so it was not trained on AME2020, and the
pattern is consistent with the AME2003 training set the paper names.

**Status.** `resolved — inferred, and labelled as inferred`. The training vintage is
assigned as AME2003 and the paper states that this is an inference from the residuals
rather than a statement read from the file.
