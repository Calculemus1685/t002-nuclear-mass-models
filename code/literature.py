#!/usr/bin/env python3
"""Which sources were actually retrieved, according to the project's own register.

`literature/REGISTER.md` is append-only: a row with state `requested` records a want, and
a later row with state `received` records the file arriving.  The draft marks a reference
`[not retrieved]` on the strength of this file rather than on a judgment of mine, so that
the paper cannot claim to have read something the register says never arrived, and cannot
keep calling a source unread after it has come in.
"""
from __future__ import annotations

import os
from pathlib import Path

# Relativ zu dieser Datei, nicht zu einem Heimatverzeichnis: code/ -> T00x/ ->
# nuclear/ -> workspaces/ -> Projektwurzel. Mit AGENTIC_REGISTER ueberschreibbar,
# damit das Repo auch ohne den Literaturordner laeuft.
_WURZEL = Path(__file__).resolve().parents[4]
REGISTER = Path(os.environ.get("AGENTIC_REGISTER",
                               _WURZEL / "literature" / "REGISTER.md"))


def received_identifiers(task: str | None = None) -> set[str]:
    """DOIs and arXiv ids the register records as received."""
    out: set[str] = set()
    for line in REGISTER.read_text().splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.split("|")[1:-1]]
        if len(cells) < 4 or cells[2] != "received":
            continue
        if task and cells[1] != task:
            continue
        out.add(cells[3])
    return out


def marker(identifier: str, received: set[str]) -> str:
    """The bracketed note a reference carries in the draft, or nothing."""
    return "" if identifier in received else r" \; [not retrieved]"


if __name__ == "__main__":
    got = received_identifiers("T002")
    print(f"{len(got)} source(s) received for T002:")
    for d in sorted(got):
        print("  ", d)
