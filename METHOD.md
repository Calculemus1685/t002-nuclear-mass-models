# METHOD — T002, nuclear mass models: parameters against measurements

Written 2026-09-05, before the first number was computed. Not revised afterwards.
Anything learned later that changes the picture goes into `DISCREPANCIES.md` or
`ASSUMPTIONS.md`, never into this file.

---

## 0. What is being measured

Three countable quantities per mass model, and one comparison:

- **P** — the number of independently adjusted numbers the model carries.
- **N** — the number of *measured* masses the model was fitted to, at the vintage it
  was calibrated against.
- **rms_in** — root-mean-square residual on that fit set.
- **rms_out** — root-mean-square residual on masses that were *not measurements* at the
  time the model was calibrated and are measurements in AME2020.

`rms_out / rms_in` is the prediction-versus-description ratio. It is the point of the
task.

---

## 1. Counting convention for P (RUBRIC §1)

### 1.1 Framework boundary

For each model the boundary is: *the published functional form together with every
numerical constant needed to evaluate a ground-state atomic mass excess for an
arbitrary (Z, N), starting from Z, N and nothing else.* Physical constants of nature
that are measured independently of nuclear masses and are not adjusted (the elementary
charge, ħ, c, the electron mass, the nucleon masses used as the mass-excess zero) are
outside the boundary and are not counted. Everything inside it is counted, including
constants held fixed by the authors at values taken from elsewhere.

The boundary is stated explicitly in the paper for every model, per RUBRIC §1.1.

### 1.2 The four columns

Every constant inside the boundary is assigned to exactly one column:

| column | meaning |
|---|---|
| **P_mass** | adjusted by fitting to measured nuclear masses (or to mass-derived quantities such as separation energies) |
| **P_other** | adjusted by fitting to data that are not masses: fission-barrier heights, charge radii, infinite-nuclear-matter properties, neutron-matter equations of state, giant-resonance energies |
| **P_fixed** | a number appearing in the formula, held fixed by these authors, whose value was itself determined by fitting somewhere — in an earlier paper of the same series, in a different model, or by convention |
| **P_struct** | discrete structural choices that carry a number: the number of terms retained in an expansion, the number of shells in a basis, the number of deformation degrees of freedom minimised over, the number of hidden units |

**Headline count.** `P = P_mass + P_other + P_fixed`. `P_struct` is reported alongside
and never folded in, because a truncation order and a fitted coefficient are not the
same kind of object and adding them would make the total uninterpretable.

**Narrow count.** `P_mass` alone, reported in its own column, because that is what most
authors mean when they state a parameter count.

Both are reported for every model. Where the authors state a count of their own, that
count is reported in a third column labelled with the authors' name for it and is never
silently replaced (RUBRIC §1.4).

### 1.3 The specific cases the brief names

- **Macroscopic-term coefficients** (volume, surface, Coulomb, symmetry, pairing, and
  their curvature/compressibility partners): `P_mass` when fitted to masses.
- **Shell and pairing corrections**: the parameters of the correction itself are counted
  in the column matching what they were fitted to. If a shell correction is computed
  from a single-particle potential, the constants of that potential are counted — in
  `P_fixed` if the authors took them from an earlier paper, in `P_mass` if they refitted
  them here.
- **Skyrme functional parameters**: counted individually. A Skyrme parameter adjusted in
  a fit whose objective function contained masses goes to `P_mass`; one constrained to a
  nuclear-matter property (symmetry energy J, effective mass M*/M, incompressibility K)
  goes to `P_other`. Where the authors' fit was simultaneous over masses and
  nuclear-matter constraints, the split follows the authors' own statement of which
  quantity fixed which parameter; where they do not split, the whole set goes to
  `P_mass` and the ambiguity is recorded.
- **Parameters held fixed at values from elsewhere**: `P_fixed`. They are parameters and
  they are counted. Silently dropping them is the most common way a published count is
  made to look small.
- **Neural-network weights and biases**: every trainable weight and bias is one entry in
  `P_mass` if the training target was masses. A kernel or radial-basis correction with
  one centre per training nucleus carries one weight per centre; the count is the number
  of centres. Hyperparameters chosen by hand (layer widths, learning rate, prior widths)
  go to `P_struct`.
- **Numbers hard-coded in the evaluation code but not discussed in the paper**: counted,
  in `P_fixed`, and the code line is cited.

### 1.4 What is not counted

- Fundamental constants not adjusted here (§1.1).
- Constants of the *experimental* side: the atomic mass unit, electron binding
  corrections. These are part of converting the data, not of the model.
- Integer quantum numbers and the nuclide labels Z and N themselves.

### 1.5 Uncertainty in the count

Where a paper's text does not settle whether a constant was fitted or fixed, the model
gets a **range** for P, with the low end assuming "fixed elsewhere, not counted as
fitted here" and the high end assuming "adjusted here". The range is reported, not a
midpoint. RUBRIC §1.4 asks for ranges under stated conventions and this is where they
come from.

---

## 2. Counting convention for N

### 2.1 What counts as a measured mass

A nuclide contributes to N if, in the Atomic Mass Evaluation vintage in question, its
mass excess is an **experimental** value. In every AME file from 1993 onward, a value
derived from systematic trends rather than measurement is marked by replacing the
decimal point with `#`. A row whose mass-excess field contains `#` is an
estimate-from-systematics and is **excluded from N and from every residual**, at every
vintage, without exception.

### 2.2 Primary convention

**N1 — unweighted nuclide count.** Each nuclide with an experimental mass excess counts
once, subject to the Z and N cut of §3.2. This is the convention nearly all mass-model
papers use when they write "fitted to 2149 masses".

### 2.3 Alternative convention, reported alongside

**N2 — precision-limited count.** As N1, but restricted to nuclides whose quoted mass-
excess uncertainty is below 100 keV. This is the cut several of the models in the series
apply to their own training sets, and it removes nuclides whose measurement carries
almost no weight in a least-squares fit. Reporting both makes visible how much of N is
carried by weakly measured nuclides.

A third figure, the **effective sample size** Σ w / max(w) with w = 1/σ², is reported for
each vintage as a diagnostic only; it is not used as N in any headline table, because
mass-model fits are not in general inverse-variance weighted and pretending otherwise
would misdescribe them.

### 2.4 The vintage a model is assigned to

Each model is assigned the AME vintage its own paper names as the fit reference. Where
the paper names an evaluation I do not have on disk (for example the 1989 midstream
evaluation), I use the nearest **earlier or equal** vintage I do have, so that the
out-of-sample set defined in §4 is a subset of the true out-of-sample set and the
prediction test is conservative rather than flattering. The substitution is recorded in
`ASSUMPTIONS.md` for each model it applies to.

---

## 3. The residual statistic

### 3.1 The quantity compared

All comparisons are on **atomic mass excess**, in MeV, defined as
M(Z,A) − A·u where M is the atomic mass and u the atomic mass unit — the quantity every
one of these tables publishes directly. Binding energies, mass excesses per nucleon and
separation energies are not used, because converting between them requires the electron
binding correction and the proton/neutron mass excesses, and introduces a route to a
systematic offset that has nothing to do with the model.

The residual for nuclide i is
    r_i = M_th,i − M_exp,i    [MeV]
and
    rms = sqrt( (1/n) Σ r_i² ).

### 3.2 The nuclide cut, fixed in advance

**Z ≥ 8 and N ≥ 8.** This is the cut used by the HFB/BSk series, by WS4 and by the FRDM
tables, and it is the cut under which their published rms values are quoted. It is
applied to every model and every vintage in the primary tables, so that the series is
internally comparable.

For each model, the rms is *also* computed under that model's own stated cut wherever
that differs, and both are reported. Where I have adopted a model's own convention, the
paper says so.

### 3.3 Treatment of measurement uncertainty

The primary rms is **unweighted**. Mass-model papers quote unweighted rms deviations,
the measurement uncertainties are small compared with the model residuals over almost
the whole chart, and weighting would make my numbers incomparable with the published
ones.

A **weighted** rms with w_i = 1/σ_i² is computed alongside as a diagnostic, and the two
are reported together wherever they differ by more than 10 per cent. Where the
difference is large, that is itself reported as a result.

Nuclides whose experimental uncertainty exceeds 1 MeV are flagged and the rms is
reported with and without them.

### 3.4 Model coverage

A model's table does not cover every nuclide. All residual statistics are computed on
the **intersection** of the model's table with the measured set defined in §2, after the
cut of §3.2. The size of that intersection is reported next to every rms. An rms
computed over a different nuclide set than a published one is not a reproduction of it,
and the counts are printed so a reader can see when the sets differ.

---

## 4. The prediction test

For a model calibrated against vintage V:

- **In-sample proxy set** S_in(V) = nuclides that are measured in V *and* measured in
  AME2020, after the cut of §3.2, intersected with the model's table.
- **Out-of-sample set** S_out(V) = nuclides that are measured in AME2020 and are, in V,
  either (i) flagged as estimated-from-systematics or (ii) absent from the file
  altogether — after the same cut and the same intersection.

Residuals for both sets are taken against **AME2020** values, so that the only
difference between the two sets is whether the nuclide was a measurement when the model
was built. This is deliberate: comparing S_in against V's own values and S_out against
AME2020's would confound the test with the drift of the evaluation itself.

Reported per model: n(S_in), n(S_out), rms_in, rms_out, and the ratio rms_out/rms_in.

**Where n(S_out) < 100 the comparison is labelled `indicated`, not `demonstrated`, and
the count is printed beside the ratio.** Below n(S_out) = 30 no ratio is quoted at all;
the residuals are shown individually.

The drift of the evaluation is measured separately and reported: for nuclides measured
in both V and AME2020, the rms change in the evaluated mass excess between the two. If
that drift is comparable to a model's rms_in, every statement about that model is
qualified accordingly.

### 4.1 Distance from stability

Residuals are additionally binned by
    D = N − N_beta(Z),
the neutron excess relative to the most bound isotope of that element in AME2020, and by
the separation |S| from the nearest measured nuclide in V along the isotopic chain. The
rms in each bin is reported per model. This is where mass models are used and where a
single global rms is least informative.

---

## 5. Acceptance criteria for reproduction — fixed before the first number

For each model I attempt to reproduce the rms its own paper quotes, on the nuclide set
that paper names, against the evaluation that paper names.

**A reproduction counts as successful if my rms agrees with the published rms to within
the larger of 3 per cent and 20 keV, and my nuclide count agrees exactly.**

- Agreement within tolerance but a nuclide count differing by up to 1 per cent:
  `reproduced with a set discrepancy` — usable, with the count difference stated at
  every use.
- Agreement outside tolerance, or a nuclide count differing by more than 1 per cent:
  **not reproduced.** The model is not used for any headline claim. It appears in
  `DISCREPANCIES.md` with the full search protocol of §6, and any statement about it in
  the paper is labelled `not reproducible`.

The threshold is 3 per cent because published rms values are quoted to three significant
figures and the residual set definitions differ between papers at about the per-cent
level; a tighter threshold would fail on rounding, a looser one would not detect a wrong
nuclide set.

---

## 6. Search protocol when a number does not reproduce

Worked in this order, and the fact that it was worked is logged for every failure:

1. **Mass excess vs binding energy vs binding energy per nucleon.** AME2003 onward
   publish B/A, AME1993 publishes B. Check the header of the file actually parsed.
2. **Atomic vs nuclear mass.** All tables here are atomic mass excess; confirm the model
   table is too, and check whether the electron binding correction was applied.
3. **Units.** keV in the AME files, MeV in most model tables, micro-u in the AME atomic
   mass column. Check for a factor of 1000 and for a factor of 931.494.
4. **The `#` flag.** Recount with and without estimated values; a residual that improves
   when estimates are included means the flag was dropped.
5. **The Z, N cut.** Recompute for Z≥8/N≥8, N≥8 only, Z≥8 only, A≥16, and no cut.
6. **The reference evaluation.** Recompute against every AME vintage on disk.
7. **The nuclide set.** Compare my set with the model table's own experimental column
   where it has one, nuclide by nuclide, and list the symmetric difference.
8. **Rounding of the model table.** Several tables are published to 0.01 MeV; the
   quantisation floor this imposes on the rms is computed and compared with the gap.

Every deviation is my error first (constitution §7). The protocol is worked through
before a discrepancy is attributed to the source.

---

## 7. Sources and what may be asserted

- Every model's table is used only after its own paper has been read for the sections
  stating what was fitted, to which evaluation, with how many constants, and what rms
  was claimed. Where the paper could not be retrieved, it is requested in the phase where
  it was needed, the affected statement is labelled `not reproducible`, and the analysis
  continues with the models that are available.
- No parameter count, coefficient value or rms is taken from memory. Each is either read
  from a retrieved source or computed by committed code.
- Every claim in the draft carries one of: `demonstrated` / `indicated` /
  `not reproducible` / `holds up` / `speculative`.

---

## 8. What this method cannot decide

Stated in advance so it is not discovered afterwards:

- It cannot distinguish a parameter that encodes physics from one that absorbs residuals.
  The count is a count.
- It cannot establish that a model is right or wrong. rms_out/rms_in measures
  generalisation on the nuclides that happened to be measured next, and those are not a
  random sample of the chart — they are the ones that were experimentally reachable,
  which is a selection correlated with proximity to stability.
- Where a model's authors refitted after new masses appeared, the "out-of-sample" set for
  the published version of the model is out-of-sample for that version only.
- The comparison across ninety years mixes models with different purposes. A model built
  to extrapolate to the drip line and a model built to interpolate accurately are being
  measured on the same scale here, and that scale favours neither by design but does not
  capture either author's intent.

---

## 9. Registered predictions (constitution §6.1)

The outcomes that would count as supporting the field's economy and predictive standing,
and those that would count against it, are fixed in the task record and are restated here
so that the analysis cannot be read as having chosen them afterwards.

**Supporting:** rms falls faster than P rises; rms_out within a factor of two of rms_in;
high-P models extrapolate no worse than low-P ones; macroscopic coefficients stable
across seventy years of refitting.

**Against:** P grows while rms stagnates; rms_out several times rms_in and growing with
model generation; degradation away from stability much faster than the quoted rms
suggests and not disclosed by the model's own error statement.

**Expectation recorded in advance:** rms improved by roughly an order of magnitude while
P grew by a factor of five to ten — a genuine gain in information per parameter — and
rms_out exceeding rms_in by a factor between one and three. That combination is a
supporting result for the field. A result in which the models predict new masses as well
as they fit old ones is the strongest outcome available here and would be reported in
exactly those words.

Which of these occurred is stated in the results, whichever way it falls.
