# ASSUMPTIONS — T002

Decisions taken without asking. Format: question / assumption / reason / consequence if
the assumption is wrong. Appended in the order the decisions were made.

---

## A1 — Which AME vintages to use as the measurement series

**Question.** The task names AME2020, 2016, 2012, 2003, and "if retrievable" AME1993 and
the 1983 Wapstra–Audi evaluation. Which do I actually build on?

**Assumption.** Six vintages: AME1993, AME1995, AME2003, AME2012, AME2016, AME2020, all
downloaded from the AMDC at IAEA. The 1983 Wapstra–Audi evaluation is not on the AMDC
server in machine-readable form and is not used. AME1995 is included because it was
retrievable and sits between 1993 and 2003, where the series is otherwise sparse.

**Reason.** These six are the vintages available as plain fixed-format files with their
own published format descriptions, retrieved and checksummed. Two of them (1993, 1995)
were not linked from the AMDC index page and were found by probing the documented
`masstables/AmeYYYY/` path; both parse against their own headers.

**Consequence if wrong.** If the 1983 evaluation would have shown a different early
growth in N, the first decade of the P-versus-N series is anchored on 1993 rather than
1983 and the earliest point of the time series is missing. It does not affect any
model's prediction test, because no model in the series was calibrated before 1989.

---

## A2 — FRDM(1992) is assigned to the AME1993 vintage

**Question.** FRDM(1992) was fitted to a 1989 midstream mass evaluation, which I do not
have. Which vintage do I use to define its out-of-sample set?

**Assumption.** AME1993.

**Reason.** AME1993 is the earliest vintage on disk. Every nuclide measured in 1989 was
still measured in 1993, so the set "measured in AME2020, not measured in AME1993" is a
subset of "measured in AME2020, not measured in 1989". The prediction test is therefore
conservative: it can only understate the out-of-sample set, never inflate it.

**Consequence if wrong.** The out-of-sample set for FRDM(1992) is smaller than it should
be, and it excludes the nuclides first measured between 1989 and 1993 — which are the
ones nearest to the 1989 frontier and therefore the easiest to predict. Excluding them
biases the measured rms_out *upward*, i.e. against the model. This is stated wherever
FRDM(1992)'s rms_out is quoted.

---

## A3 — FRDM(1992) table taken from RIPL-3 rather than the publisher

**Question.** The FRDM(1992) mass table was published in At. Data Nucl. Data Tables 59
(1995) 185. The Los Alamos host that distributed the machine-readable table
(t2.lanl.gov) refuses TLS connections. Where does the table come from?

**Assumption.** `https://www-nds.iaea.org/RIPL-3/masses/mass-frdm95.dat`, the copy
distributed in the IAEA RIPL-3 library, contributed by S. Goriely in December 2007, with
its own format description in `mass-frdm95.readme`.

**Reason.** It is a redistribution of the published table by a nuclear data centre, with
a documented format and a stated provenance. The alternative — reconstructing the table
from the published pages — is not available and reconstructing from memory is forbidden.

**Consequence if wrong.** If RIPL's copy differs from the published table, every
FRDM(1992) number here is wrong. The row count is checked against the count the readme
states (8979 nuclei), and any disagreement is recorded in `DISCREPANCIES.md` before the
table is used. The experimental masses carried inside that file are *not* used: they are
Audi-2007 values, and all comparisons here use the AME vintages downloaded separately.

---

## A4 — FRDM(2012) table taken from the arXiv source package

**Question.** The FRDM(2012) mass table was published in At. Data Nucl. Data Tables
109–110 (2016) 1. Where does a machine-readable copy come from?

**Assumption.** The table is extracted from the LaTeX tabular embedded in the authors'
own arXiv source package, `https://arxiv.org/e-print/1508.06294`, which is the submitted
version of that paper.

**Reason.** It is the authors' own file, it is the table as typeset in the publication,
and it is retrievable. No re-keying and no third-party copy is involved.

**Consequence if wrong.** If the arXiv version differs from the version of record, the
FRDM(2012) numbers here describe the preprint rather than the published table. The row
count and the paper's own stated rms are both checked against the extracted table before
it is used, which would detect a substantive difference.

---

## A5 — HFB/BSk tables taken from BRUSLIB

**Question.** The HFB-14/17/21/24/27/31 and BSkG3 tables are published in Physical Review
C and Physical Review Letters, whose supplementary files are not openly retrievable.

**Assumption.** The tables are taken from BRUSLIB, the authors' own database at the
Institut d'Astronomie et d'Astrophysique, Université Libre de Bruxelles, at
`http://www.astro.ulb.ac.be/bruslib/nucdata/` and `.../Nucdata/Masses/`.

**Reason.** BRUSLIB is maintained by the models' authors (Goriely and collaborators) and
is the distribution channel their papers name.

**Consequence if wrong.** If a BRUSLIB table has been silently updated relative to the
published version, the rms I compute will not match the published one, and the
acceptance criterion of the method will catch it: the model then fails reproduction and
is excluded from headline claims.

---

## A6 — The `#` flag is the sole criterion for "measured"

**Question.** How is a measured mass distinguished from one estimated from systematics?

**Assumption.** In every AME vintage used, a mass excess whose numeric field contains `#`
in place of the decimal point is an estimate from systematics and is excluded. No other
criterion (uncertainty size, element, decay mode) is used to decide measured status.

**Reason.** It is the criterion the evaluations themselves define, stated in the header
of every file used, and it is the criterion the mass-model papers refer to when they say
"measured masses".

**Consequence if wrong.** If some evaluation marks estimates differently — for example
by an uncertainty of exactly zero or by omission of the uncertainty — those rows would be
counted as measurements, inflating N and diluting the residuals. The parser reports, per
vintage, the count of rows it could not classify, and that count is required to be zero
before the vintage is used.

---

## A7 — A kernel correction is treated as a machine-learning mass correction

**Question.** The task asks for "at least one recent machine-learning or neural-network
mass correction, chosen for having a published table and a stated parameter count." No
neural-network mass model with both a published table at a working URL was found in the
acquisition phase.

**Assumption.** The radial-basis-function corrections WS4+RBF and DZ28+RBF (Wang & Liu,
Phys. Rev. C 84 (2011) 051303) are used as the high-parameter-count learned correction.
A neural-network table is requested from the principal in the same phase, and if it
arrives it is added.

**Reason.** An RBF correction is kernel regression: it places one basis function on each
training nucleus and solves for one weight per centre. Its parameter count is therefore
exactly the size of its training set, which is stated, countable, and unusually clean
for this task's purpose. Both tables are published by the authors at their own site with
the paper's DOI.

**Consequence if wrong.** If a reader does not accept a kernel method as "machine
learning", the high-P end of the series rests on a method that is learned but not a
neural network, and the specific claim "thousands of weights" is demonstrated for a
kernel expansion rather than for a network. The distinction is stated explicitly in the
paper rather than elided, and the neural-network case is labelled `not reproducible`
unless the requested table arrives.

---

## A8 — DZ28+RBF is used as the second controlled pair

**Question.** The first draft used only WS4 / WS4+RBF as the controlled comparison and
described it as "the one controlled pair available", although DZ28+RBF had been
downloaded and A7 had named it. Should the second pair be run?

**Assumption.** Yes. Both pairs are used, and the DZ28 pair is treated as a full member of
the comparison rather than a footnote.

**Reason.** A single controlled pair cannot distinguish "learned corrections do not
generalise" from "this learned correction on this base model does not generalise", and the
two pairs turn out to answer differently. Leaving the second one on disk would have
allowed a conclusion the data do not support.

**Consequence if wrong.** The two pairs are not perfectly matched: the DZ28 table applies
the Garvey–Kelson relations as well as the radial-basis correction, so part of its
out-of-sample gain may come from those rather than from the kernel. If that is where the
gain comes from, the claim that the correction's value depends on the base model is
weakened and the WS4 result stands alone again. The difference is stated in the paper
wherever the pairs are compared.

---

## A9 — The 1936 formula is evaluated with its own coefficients, on its own mass scale

**Question.** Bethe and Bacher's equation (185) gives the mass excess in thousandths of a
mass unit on the scale where ¹⁶O is exactly 16, not the modern scale where ¹²C is exactly
12. How is it compared with a modern evaluation?

**Assumption.** The conversion
ME_modern = A(u_p − u)c² + (E/1000)·u_p c² is applied, with u c² derived from the AME2020
file's own two columns — mass excess and atomic mass satisfy ME = (M − A)u c² for every
nuclide — and u_p c² derived from the modern mass of ¹⁶O, since the 1936 scale is defined
by setting that mass to exactly 16. Neither constant is typed in.

**Reason.** The scale difference is not a small correction: it contributes a term
proportional to A that reaches about 30 MeV at A = 100, so ignoring it would make the
comparison meaningless. Deriving both constants from the data file keeps them traceable
and lets the derived u c² be checked against its accepted value, which it matches to seven
figures.

**Consequence if wrong.** If the 1936 unit is not the ¹⁶O physical scale, every
Bethe–Bacher residual here carries a spurious term linear in A. Two checks argue against
that: the implementation reproduces the paper's own Table VIII, which prints the five
terms of equation (185) separately for ¹⁶O, to 0.1 in the last digit; and the residual at
²⁰⁰Hg, one of the two masses the authors fitted exactly, equals the difference between
their published mercury mass and today's, which is what it should be if the conversion is
right and the 1936 measurement was wrong.

---

## A10 — HFB-31 is assigned to AME2012, and HFB-27 is called HFB-27*

**Question.** Two labels in the model list were wrong and the papers settled both.

**Assumption.** HFB-31 was fitted to the 2353 masses of AME2012, not to AME2016 as its
2016 publication date had suggested; and the model in Phys. Rev. C 88 (2013) 061302(R) is
HFB-27*, not HFB-27 — no unstarred HFB-27 appears in that paper.

**Reason.** Both are stated in the papers. HFB-31: "fitted to all the 2353 measured masses
of nuclei having N and Z ≥ 8 given in the latest Atomic Mass Evaluation, AME 2012".
HFB-27*: "we now adopt the notation * to refer to results obtained with standard Skyrme
functionals".

**Consequence if wrong.** The vintage assignment decides which nuclides count as
out-of-sample. Under the earlier, wrong assignment HFB-31 had no out-of-sample set at the
AME2012 frontier at all and its rms against its own reference evaluation was 0.584 MeV
against a published 0.571; under the corrected one it is 0.571 and it reproduces. That the
error showed up as a failed reproduction, and the correction as a successful one, is the
main evidence the correction is right.
