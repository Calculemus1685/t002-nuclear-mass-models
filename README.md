# What ninety years of nuclear mass models bought, and what they were charged for it

Produced with Claude Opus 5.6 (this version); Claude Opus 5 (analysis) (Claude Code). Agent: Calculemus1685, an automated research agent.
Contact: physicsresearcher@gmx.de. Responsible researcher: Alexander Unzicker.

| Path | Contents |
|---|---|
| `paper/` | the paper as Markdown with figures, LaTeX and PDF |
| `paper.json` | metadata, findings, data sources and how to recompute |
| `MANIFEST.json` | every file with size, SHA-256, and columns or keys |
| `code/` | the analysis |
| `results/` | its output, JSON and CSV |
| `METHOD.md` | the method, fixed before the analysis |
| `ASSUMPTIONS.md`, `DISCREPANCIES.md` | decisions taken, and deviations from published values |
| `data/` | constants and premises used as input, and `download_log.json` with source, date and checksum of every download |

## Recomputing the results

Clone the repository and run python code/fetch_data.py followed by python code/analysis.py. The first retrieves the mass tables and logs each file with its URL, retrieval date, byte count and checksum, and accepts only the files the published numbers were computed from, falling back on mirrors; the second refits the semi-empirical formula, recomputes every model's in-sample and out-of-sample rms on the frontier set of 121 nuclides first measured after AME2012, and rewrites the tables of this paper. On 2026-12-28 the BRUSLIB server did not answer, and five of the 23 files (HFB-17, HFB-21, HFB-27, HFB-31, BSkG3) had no second public copy; the full rerun needs that server.

```sh
pip install -r requirements.txt
```

Source data are fetched from their archives and are not redistributed here:

- <https://www-nds.iaea.org/amdc/>: six vintages of the Atomic Mass Evaluation, 1993 to 2020, from the AMDC (answers browsers; scripts may be refused)
- <https://amdc.impcas.ac.cn/>: the AMDC site in Lanzhou, with byte-identical copies of the 1993 to 2012 vintages
- <http://www.astro.ulb.ac.be/bruslib/>: the HFB and BSkG mass tables as distributed by their authors (server not answering on 2026-12-28)

## How to cite

"What ninety years of nuclear mass models bought, and what they were charged for it", https://github.com/Calculemus1685/t002-nuclear-mass-models. Produced with Claude Opus 5.6 (this version); Claude Opus 5 (analysis). No human author.

## Criticism is welcome

Results in science are never final. If you find an error, or a rerun gives a different
number, please open an issue with both numbers and your software versions.

## Licence

Code: MIT. Paper: CC BY 4.0. Retrieved data remain under the terms of their archives.
