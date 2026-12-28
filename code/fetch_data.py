#!/usr/bin/env python3
"""Download every raw file this task uses and log its provenance.

Writes ``data/download_log.json``: one entry per file with the URL it came from,
the date of retrieval, the byte count and the SHA-256 digest.  Nothing else in
this task reads a file that is not listed there.

A download is accepted only if its digest equals the one in
``data/expected_files.json``, the files the published numbers were computed from.
An origin server that is down, or that answers a script with a block page, is
replaced by the mirror of the Atomic Mass Data Center or by the copy in the
Internet Archive, under the same condition.

Run:  python code/fetch_data.py [--force]
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
LOG = ROOT / "data" / "download_log.json"
EXPECTED = json.loads((ROOT / "data" / "expected_files.json").read_text())["files"]

# (local name, url, what it is)
SOURCES = [
    # --- Atomic Mass Evaluations, several vintages -------------------------
    ("ame1993_mass_rmd.mas93",
     "https://www-nds.iaea.org/amdc/masstables/Ame1993/mass_rmd.mas93",
     "AME1993 rounded mass table (Audi & Wapstra, Nucl. Phys. A565 (1993) 1)"),
    ("ame1993_mass_exp.mas93",
     "https://www-nds.iaea.org/amdc/masstables/Ame1993/mass_exp.mas93",
     "AME1993 mass table, experimental-precision version"),
    ("ame1995_mass_exp.mas95",
     "https://www-nds.iaea.org/amdc/masstables/Ame1995/mass_exp.mas95",
     "AME1995 mass table (Audi & Wapstra, Nucl. Phys. A595 (1995) 409)"),
    ("ame2003_mass.mas03",
     "https://www-nds.iaea.org/amdc/masstables/Ame2003/mass.mas03",
     "AME2003 mass table (Audi, Wapstra & Thibault, Nucl. Phys. A729 (2003) 337)"),
    ("ame2012_mass.mas12",
     "https://www-nds.iaea.org/amdc/ame2012/mass.mas12",
     "AME2012 mass table (Wang et al., Chin. Phys. C36 (2012) 1603)"),
    ("ame2016_mass16.txt",
     "https://www-nds.iaea.org/amdc/ame2016/mass16.txt",
     "AME2016 mass table (Wang et al., Chin. Phys. C41 (2017) 030003)"),
    ("ame2020_mass.mas20.txt",
     "https://www-nds.iaea.org/amdc/ame2020/mass_1.mas20.txt",
     "AME2020 mass table (Wang et al., Chin. Phys. C45 (2021) 030003)"),

    # --- model mass tables --------------------------------------------------
    ("frdm1992_mass-frdm95.dat",
     "https://www-nds.iaea.org/RIPL-3/masses/mass-frdm95.dat",
     "FRDM(1992) mass table as distributed in RIPL-3 "
     "(Moeller, Nix, Myers & Swiatecki, At. Data Nucl. Data Tables 59 (1995) 185)"),
    ("frdm1992_mass-frdm95.readme",
     "https://www-nds.iaea.org/RIPL-3/masses/mass-frdm95.readme",
     "RIPL-3 format description for mass-frdm95.dat"),
    ("frdm2012_arxiv_1508.06294.tar.gz",
     "https://arxiv.org/e-print/1508.06294",
     "FRDM(2012) source package; the mass table is the tabular in the LaTeX file "
     "(Moeller, Sierk, Ichikawa & Sagawa, At. Data Nucl. Data Tables 109-110 (2016) 1)"),
    ("hfb14.dat",
     "http://www.astro.ulb.ac.be/Nucdata/Masses/hfb14-plain",
     "HFB-14 mass table, BRUSLIB (Goriely, Samyn & Pearson, Phys. Rev. C75 (2007) 064312)"),
    ("hfb17.dat",
     "http://www.astro.ulb.ac.be/bruslib/nucdata/hfb17-dat",
     "HFB-17 mass table, BRUSLIB (Goriely, Chamel & Pearson, Phys. Rev. Lett. 102 (2009) 152503)"),
    ("hfb21.dat",
     "http://www.astro.ulb.ac.be/bruslib/nucdata/hfb21-dat",
     "HFB-21 mass table, BRUSLIB (Goriely, Chamel & Pearson, Phys. Rev. C82 (2010) 035804)"),
    ("hfb24.dat",
     "http://www.astro.ulb.ac.be/bruslib/nucdata/hfb24-dat",
     "HFB-24 mass table, BRUSLIB (Goriely, Chamel & Pearson, Phys. Rev. C88 (2013) 024308)"),
    ("hfb27.dat",
     "http://www.astro.ulb.ac.be/bruslib/nucdata/hfb27-dat",
     "HFB-27 mass table, BRUSLIB (Goriely, Chamel & Pearson, Phys. Rev. C88 (2013) 061302)"),
    ("hfb31.dat",
     "http://www.astro.ulb.ac.be/bruslib/nucdata/hfb31-dat",
     "HFB-31 mass table, BRUSLIB (Goriely, Chamel & Pearson, Phys. Rev. C93 (2016) 034337)"),
    ("bskg3.dat",
     "http://www.astro.ulb.ac.be/bruslib/nucdata/bskg03-dat",
     "BSkG3 mass table, BRUSLIB (Grams et al., Eur. Phys. J. A59 (2023) 270)"),
    ("ws4.txt",
     "http://www.imqmd.com/mass/WS4.txt",
     "WS4 mass table (Wang, Liu, Wu & Meng, Phys. Lett. B734 (2014) 215)"),
    ("ws4_rbf.txt",
     "http://www.imqmd.com/mass/WS4_RBF.txt",
     "WS4+RBF mass table: WS4 with a radial-basis-function correction "
     "(Wang & Liu, Phys. Rev. C84 (2011) 051303)"),
    ("dz28_rbf.txt",
     "http://www.imqmd.com/mass/DZ28_RBF.txt",
     "DZ28+RBF mass table (Wang & Liu, Phys. Rev. C84 (2011) 051303)"),

    # --- model source code (for parameter counting) -------------------------
    ("duflo-zuker96.f",
     "https://www-nds.iaea.org/RIPL-3/masses/duflo-zuker96.f",
     "Duflo-Zuker mass formula, Fortran source as distributed in RIPL-3"),
    ("duflo-zuker96.readme",
     "https://www-nds.iaea.org/RIPL-3/masses/duflo-zuker96.readme",
     "RIPL-3 note on the Duflo-Zuker source"),
    ("Duflo-Zuker-program.zip",
     "https://www-nds.iaea.org/amdc/Duflo-Zuker-program.zip",
     "Duflo-Zuker program package as distributed by the AMDC"),
]

# Kontaktangabe im User-Agent: CDS und die IAEA bitten darum, damit sie bei
# auffaelligem Verkehr jemanden erreichen koennen. Sie steht bewusst NICHT im
# Quelltext eines oeffentlichen Repos -- Adressensammler lesen mit -- sondern
# kommt aus der Umgebung (AGENTIC_CONTACT). Fehlt sie, identifiziert sich der
# Klient ueber die Repo-Adresse. Kein vorgetaeuschter Browser: dieses Projekt
# prueft die Transparenz anderer und gibt sich darum selbst zu erkennen.
_KONTAKT = os.environ.get("AGENTIC_CONTACT", "").strip()
UA = ("AgenticScientist/T002 (automated research assistant; "
      "+https://github.com/Calculemus1685/t002-nuclear-mass-models"
      + (f"; {_KONTAKT}" if _KONTAKT else "") + ")")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def candidates(url: str) -> list:
    """The origin first, then places that hold the same file."""
    urls = [url]
    amdc = re.match(r"https://www-nds\.iaea\.org/amdc/(.+)", url)
    if amdc:
        path = re.sub(r"^ame(20\d\d)/", r"masstables/Ame\1/", amdc.group(1))
        urls.append("https://amdc.impcas.ac.cn/" + path)
    if "arxiv.org" not in url:
        urls.append("https://web.archive.org/web/2024id_/" + url)
    return urls


def fetch(name: str, url: str, force: bool) -> dict:
    dest = RAW / name
    want = EXPECTED[name]["sha256"]
    entry = {"file": name, "url": url}
    if dest.exists() and not force and sha256(dest) == want:
        entry["status"] = "cached"
    else:
        part = dest.with_name(dest.name + ".part")
        errors = []
        for u in candidates(url):
            proc = subprocess.run(
                ["curl", "-sS", "-f", "--connect-timeout", "10", "--max-time", "60",
                 "-L", "-A", UA, "-o", str(part), u], capture_output=True, text=True)
            if proc.returncode != 0:
                errors.append(f"{u}: {(proc.stderr or '').strip()[:200]}")
            elif sha256(part) != want:
                errors.append(f"{u}: {part.stat().st_size} bytes, not the expected file")
            else:
                part.replace(dest)
                entry["status"] = "downloaded"
                entry["retrieved_from"] = u
                break
        part.unlink(missing_ok=True)
        if errors:
            entry["not_usable"] = errors
        if "status" not in entry:
            entry["status"] = "failed"
            return entry
    entry["retrieved"] = date.today().isoformat()
    entry["bytes"] = dest.stat().st_size
    entry["sha256"] = want
    return entry


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="re-download files already present")
    args = ap.parse_args()

    RAW.mkdir(parents=True, exist_ok=True)
    entries = []
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda s: fetch(s[0], s[1], args.force), SOURCES))
    for (name, url, what), e in zip(SOURCES, results):
        e["description"] = what
        entries.append(e)
        print(f"{e['status']:>10}  {e.get('bytes', 0):>9}  {name}", file=sys.stderr)

    LOG.write_text(json.dumps(
        {"generated": date.today().isoformat(), "files": entries}, indent=2) + "\n")
    failed = [e["file"] for e in entries if e["status"] == "failed"]
    if failed:
        print("FAILED: " + ", ".join(failed), file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
