#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""From the test to its diseases and to the bodies that set a limit: knowledge/diseases.json and its table.

``--draft`` takes the last answer of the AI (method/direct/diseases.md) and looks every disease up in MeSH at the
National Library of Medicine: a name that MeSH does not know is marked, never corrected. Every link starts as
"draft" and becomes "confirmed" only by hand, with the address of a document of that body.
"""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MESH = "https://id.nlm.nih.gov/mesh/lookup/descriptor?match=exact&limit=1&label="


def code(label: str) -> str | None:
    with urllib.request.urlopen(MESH + urllib.parse.quote(label), timeout=30) as answer:
        found = json.load(answer)
    return found[0]["resource"].rsplit("/", 1)[1] if found else None


def draft() -> None:
    last = sorted((ROOT / "method/direct/answers").glob("diseases_*.json"))[-1]
    answer = json.loads(last.read_text(encoding="utf-8"))["answer"]
    codes: dict[str, str | None] = {}
    rows = []
    for test in answer["tests"]:
        for d in test["diseases"]:
            if d["mesh"] not in codes:
                codes[d["mesh"]] = code(d["mesh"])
            bodies = [{**b, "state": "draft", "confirmed_by": None} for b in d["bodies"]]
            rows.append({"test": test["test"], "disease": d["mesh"], "mesh_code": codes[d["mesh"]], "role": d["role"], "bodies": bodies, "gaps": d.get("gaps", [])})
    (ROOT / "knowledge/diseases.json").write_text(json.dumps({"from": last.name, "rows": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    if "--draft" in sys.argv:
        draft()
    data = json.loads((ROOT / "knowledge/diseases.json").read_text(encoding="utf-8"))
    rows = data["rows"]
    links = [b for r in rows for b in r["bodies"]]
    unknown = sorted({r["disease"] for r in rows if not r["mesh_code"]})
    out = ["# From the test to its diseases, to the bodies that set the limit", "", f"Written by `scripts/diseases.py` from `diseases.json`. First draft by an AI from memory (`{data['from']}`): "
           f"{len(rows)} pairs of test and disease, {len({b['name'] for b in links})} bodies, {len(links)} links, **{sum(b['state'] == 'confirmed' for b in links)} confirmed**.", "",
           "These bodies mostly give limits for a decision and goals for people who are ill. They are not the usual values of healthy people, and not optimal values for everybody.", "",
           "Names not found in MeSH: " + (", ".join(unknown) or "none") + ".", "",
           "| Test | Disease (MeSH) | Used for | World | Europe | United States | China | Single countries | Not known |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        place = {"world": [], "europe": [], "us": [], "china": [], "other": []}
        for b in r["bodies"]:
            region = b["region"].lower()
            text = (b.get("short") or b["name"]) + (f" {b['year']}" if b.get("year") else "") + (", takes it from another" if "adopt" in b.get("relation", "").lower() else "") + ("" if b["state"] == "draft" else " ✓")
            place[region if region in place else "other"].append(text if region in place else f"{b['region'].upper()}: {text}")
        mesh = f"[{r['disease']}](https://id.nlm.nih.gov/mesh/{r['mesh_code']}.html)" if r["mesh_code"] else r["disease"]
        out.append(f"| {r['test']} | {mesh} | {', '.join(r['role'])} | " + " | ".join("; ".join(place[k]) or "—" for k in place) + f" | {', '.join(r['gaps']) or '—'} |")
    text, path = "\n".join(out) + "\n", ROOT / "knowledge/diseases.md"
    if "--check" in sys.argv:
        return 0 if path.read_text(encoding="utf-8") == text else 1
    path.write_text(text, encoding="utf-8")
    print(f"{len(rows)} pairs, {len(unknown)} names not in MeSH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
