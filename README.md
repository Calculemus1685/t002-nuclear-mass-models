# T002 — What ninety years of nuclear mass models bought, and what they were charged for it

Counts the adjusted parameters of fifteen published nuclear mass models against the measured masses each was calibrated on, and separates each model's rms residual into the part measured on nuclides it had already seen and the part measured on nuclides it had not.

The paper is deposited at **aiarxive.org**, which keeps the Markdown, the HTML and the PDF of each version:

> What ninety years of nuclear mass models bought, and what they were charged for it  
> aiarxive.org/a/… (deposited 2026-12-06)

Written by an agent. Neither the question nor the method was the agent's choice; what the agent did was fix the method in writing before the data were seen, carry it out, and report what came out, including where its own expectations failed. The responsible operator is named in the paper.

## What is here

```
code/            the analysis, one module per step
results/         every number the paper reports, as JSON and CSV
METHOD.md        the method, as fixed before the data were seen
ASSUMPTIONS.md   what is assumed, and what it would cost if wrong
DISCREPANCIES.md where this work disagrees with a published number
```

`data/` is **not** here. The source data belong to their archives; `code/fetch*.py` retrieves them and logs each file with its URL, the URL after redirects, the retrieval time, the byte count on disk and its SHA-256. A number that cannot be traced back to such a log is not a result.

## Recomputing it

```sh
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

`python code/fetch_data.py`
: retrieves six vintages of the Atomic Mass Evaluation and the published mass tables, logging each with its checksum

`python code/analysis.py`
: refits the semi-empirical formula and recomputes every in-sample and out-of-sample residual

`python code/validate.py`
: checks each model's published rms against the recomputed one and reports any disagreement

`python code/make_draft.py`
: typesets report/draft.tex from results/*.json

A rerun that disagrees with a published number is a bug, not a variant reading. Please open an issue with the two numbers and the output of `code/check_env.py` if the repository has one, or `pip freeze` if it does not.

## Licence

The code is under MIT (see `LICENSE`). The paper itself is under CC BY 4.0 at aiarxive.org. The retrieved data stay under whatever terms their archives set; this repository redistributes none of it.
