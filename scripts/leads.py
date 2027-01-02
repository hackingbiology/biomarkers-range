#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Turn the rows of the AI reviews of December 2026 into leads: words and an address, no number.

    python3 scripts/leads.py [--check] [--reviews ai4l-biomarkers/creation] [--out method/ask/leads]

A lead says where somebody should read. It is not evidence: no program that decides or
exports reads ``method/ask/leads/``, and a lead carries no bound, so none can slip in.
"""

import argparse
import json
import sys
from pathlib import Path

import brlib

KEYS = ("measure_id", "claim", "source_url", "where", "from_run")


def claim(row):
    """What the review says the source holds, in words; the numbers stay in the source."""
    parts = [row.get("kind"), row.get("for_whom"),
             f"said by {row['said_by']}" if row.get("said_by") else None,
             f"in \"{row['document']}\"" + (f" ({row['year']})" if row.get("year") else "") if row.get("document") else None]
    return "; ".join(str(p).strip() for p in parts if p)


def leads_of(reviews):
    """{measure: [lead]} from every <measure>/<run>/rows.json, in the order of the runs and of their rows."""
    found = {}
    for path in sorted(Path(reviews).glob("*/*/rows.json")):
        measure_id, run = path.parent.parent.name, path.parent.name
        rows = json.loads(path.read_text(encoding="utf-8")).get("rows", [])
        for row in rows:
            url = row.get("url")
            if not isinstance(url, str) or not url.startswith(("http://", "https://")) or not claim(row):
                continue
            lead = {"measure_id": measure_id, "claim": claim(row), "source_url": url,
                    "where": row.get("place") or "not stated", "from_run": f"{measure_id}/{run}"}
            if lead not in found.setdefault(measure_id, []):
                found[measure_id].append(lead)
    return found


def text_of(leads):
    return "".join(json.dumps({k: lead[k] for k in KEYS}, ensure_ascii=False) + "\n" for lead in leads)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reviews", default=str(brlib.ROOT / "ai4l-biomarkers" / "creation"))
    parser.add_argument("--out", default=str(brlib.ROOT / "method" / "ask" / "leads"))
    parser.add_argument("--check", action="store_true", help="write nothing; 1 when a stored file is old")
    args = parser.parse_args()
    out = Path(args.out)
    texts = {out / f"{measure_id}.jsonl": text_of(leads) for measure_id, leads in leads_of(args.reviews).items()}
    stored = set(out.glob("*.jsonl")) if out.is_dir() else set()
    old = sorted(str(p) for p in stored | set(texts)
                 if p not in texts or not p.exists() or p.read_text(encoding="utf-8") != texts[p])
    if args.check:
        print(f"leads: old, missing or not wanted: {', '.join(old)}" if old else "leads: the files are up to date")
        return 1 if old else 0
    out.mkdir(parents=True, exist_ok=True)
    for path in stored - set(texts):
        path.unlink()
    for path, text in texts.items():
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"leads: {sum(t.count(chr(10)) for t in texts.values())} leads for {len(texts)} measures in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
