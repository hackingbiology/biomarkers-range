#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The steps between normal and disease, as each body names them: knowledge/stages.json and its table.

``--fetch`` opens the sources and looks for each quotation. Without options writes knowledge/stages.md.
"""

import json
import re
import sys
from pathlib import Path

from sources import CACHE, download, words

ROOT = Path(__file__).resolve().parent.parent
LIPIDS = "measures/panels.json"


def fetch(data: dict) -> int:
    CACHE.mkdir(exist_ok=True)
    bad, texts = 0, {}
    for name, s in data["sources"].items():
        if s["text"]:
            path = CACHE / f"stage-{name}.{'pdf' if s['text'].endswith('.pdf') else 'html'}"
            download(s["text"], path)
            texts[name] = re.sub(r"\s+", "", words(path, path.suffix[1:]))
    for r in data["rows"]:
        if r["source"] not in texts:
            print(f"by hand  {r['source']} {r['test']}: the page does not let programs in")
        elif re.sub(r"\s+", "", r["quote"]) not in texts[r["source"]]:
            print(f"NOT FOUND  {r['source']} {r['test']} {r['step']}")
            bad += 1
    print(f"{len(data['rows'])} steps, {bad} problems")
    return bad


def main() -> int:
    data = json.loads((ROOT / "knowledge/stages.json").read_text(encoding="utf-8"))
    if "--fetch" in sys.argv and fetch(data):
        return 1
    draft = json.loads(sorted((ROOT / "method/direct/answers").glob("stages_*.json"))[-1].read_text(encoding="utf-8"))["answer"]["tests"]
    panel = json.loads((ROOT / LIPIDS).read_text(encoding="utf-8"))["lipids"]
    tests = list(dict.fromkeys(r["test"] for r in data["rows"]))
    out = ["# The steps between normal and disease", "", "Written by `scripts/stages.py`. Many tests have a milder or earlier form with its own limit. There are three kinds, never to be mixed:", "",
           "1. **Risk of the disease:** prediabetes is not diabetes, and many people never get there.", "2. **The disease without symptoms:** for example a thyroid that works too little, seen only in the blood.",
           "3. **Only a band of a scale:** a mildly lower kidney function is not a disease by itself, says KDIGO.", "",
           "So a mild step is shown with its name and its body, never as \"ill\" and never as \"fine\".", "", "## Read in the documents", "",
           "| Test | Step | Kind | Limit | Unit | For whom | Body, year | Note |", "|---|---|---|---|---|---|---|---|"]
    for t in tests:
        for r in (r for r in data["rows"] if r["test"] == t):
            s = data["sources"][r["source"]]
            out.append(f"| {t} | {r['step']} | {r['kind']} | {r['limit']} | {r['unit']} | {r['for_whom'] or 'adults'} | [{s['body']}]({s['url']}), {s['year']} | {r['note'] or '—'} |")
    missing = [m for m in panel["always"] if m not in tests]
    out += ["", f"**{panel['name']}:** {', '.join(panel['always'])}. ApoB and Lp(a) are always part of it. No step read yet for: {', '.join(missing) or 'none'}.", "",
            "## Draft, from the memory of an AI", "", "Names only, to be confirmed in the documents. No value was asked for.", "", "| Test | Mild form? | Steps | Where the bodies disagree |", "|---|---|---|---|"]
    out += [f"| {t['test']} | {'yes' if t['has_mild_form'] else 'no'} | {'; '.join(s['name'] + ' (' + s['body'] + ')' for s in t['steps'])} | {t['debate']} |".replace("\n", " ") for t in draft]
    text, path = "\n".join(out) + "\n", ROOT / "knowledge/stages.md"
    if "--check" in sys.argv:
        return 0 if path.read_text(encoding="utf-8") == text else 1
    path.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
