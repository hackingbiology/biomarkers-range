#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""From the test to its diseases and to the bodies that set a limit: knowledge/diseases.json and its table.

``--draft`` takes the last answer of the AI (method/direct/diseases.md) and looks every disease up in MeSH at the
National Library of Medicine: a name that MeSH does not know is marked, never corrected. Every link starts as
"draft" and becomes "confirmed" only by hand, with the address of a document of that body.

``--match`` looks for each draft in the big table: an AI says which row, already proved by its quotation, is the limit of
that body for that disease; this program accepts it only if the row exists for that test. The state becomes "read".
"""

import json
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from table import tests

ROOT = Path(__file__).resolve().parent.parent
SAME = {"fasting glucose": "fasting-glucose", "HbA1c": "hba1c", "TSH": "tsh", "LDL cholesterol": "ldl-cholesterol", "triglycerides": "triglycerides", "creatinine with eGFR": "egfr", "urine albumin/creatinine": "uacr",
        "ferritin": "ferritin", "haemoglobin": "hemoglobin", "vitamin D (25-OH)": "vitamin-d", "homocysteine": "homocysteine", "apolipoprotein B": "apob", "lipoprotein(a)": "lipoprotein-a", "high-sensitivity CRP": "hs-crp", "vitamin B12": "vitamin-b12",
        "uric acid": "uric-acid", "ALT": "alt", "potassium": "potassium", "calcium": "calcium", "sodium": "sodium", "platelets": "platelets", "PSA": "psa-total", "IGF-1": "igf-1", "total testosterone": "total-testosterone"}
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


def match() -> None:
    path = ROOT / "knowledge/diseases.json"
    data, limits = json.loads(path.read_text(encoding="utf-8")), {t["id"]: {r["id"]: r for r in t["rows"] if r["kind"] in ("decision_limit", "context_limit", "reference_interval") and (r.get("low") or r.get("high"))} for t in tests()}
    prompt = (ROOT / "method/direct/match.md").read_text(encoding="utf-8")
    for test in dict.fromkeys(r["test"] for r in data["rows"] if limits.get(SAME.get(r["test"], ""))):
        rows = limits[SAME[test]]
        links = {f"{i}.{k}": b for i, r in enumerate(data["rows"]) if r["test"] == test for k, b in enumerate(r["bodies"]) if b["state"] == "draft"}
        if not links:
            continue
        asked = [{"link": n, "disease": data["rows"][int(n.split(".")[0])]["disease"], "body": b["name"], "region": b["region"]} for n, b in links.items()]
        given = [{k: r.get(k) for k in ("id", "said_by", "document", "for_whom", "step", "low", "high", "unit", "quote")} for r in rows.values()]
        run = subprocess.run(["claude", "-p", "--model", "claude-opus-5-6", "--effort", "low", "--output-format", "json", "--tools", ""], input=f"{prompt}\n\nTest: {test}\nLinks: {json.dumps(asked, ensure_ascii=False)}\nRows: {json.dumps(given, ensure_ascii=False)}",
                             capture_output=True, text=True, timeout=900, check=True)
        out = json.loads(run.stdout)
        text = out["result"]
        answer, refused = json.loads(text[text.index("{"):text.rindex("}") + 1]), 0
        for n, b in links.items():
            found = answer.get(n) or []
            good = [i for i in found if i in rows]
            refused += len(found) - len(good)
            b.update({"state": "read" if good else "draft", "rows": good, "urls": sorted({rows[i]["url"] for i in good if rows[i].get("url")})})
        print(f"{test}: {sum(b['state'] == 'read' for b in links.values())} of {len(links)} read, {refused} invented rows refused, {out['total_cost_usd']:.2f} USD", flush=True)
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    if "--draft" in sys.argv:
        draft()
    if "--match" in sys.argv:
        match()
    data = json.loads((ROOT / "knowledge/diseases.json").read_text(encoding="utf-8"))
    rows = data["rows"]
    links = [b for r in rows for b in r["bodies"]]
    unknown = sorted({r["disease"] for r in rows if not r["mesh_code"]})
    out = ["# From the test to its diseases, to the bodies that set the limit", "", f"Written by `scripts/diseases.py` from `diseases.json`. First draft by an AI from memory (`{data['from']}`): "
           f"{len(rows)} pairs of test and disease, {len({b['name'] for b in links})} bodies, {len(links)} links, **{sum(b['state'] == 'read' for b in links)} read** (◦: a limit of that body for that disease is in the [big table](../table/index.html), with its quotation; the pairing is by an AI) and **{sum(b['state'] == 'confirmed' for b in links)} confirmed** by a person (✓).", "",
           "These bodies mostly give limits for a decision and goals for people who are ill. They are not the usual values of healthy people, and not optimal values for everybody.", "",
           "Names not found in MeSH: " + (", ".join(unknown) or "none") + ".", "",
           "| Test | Disease (MeSH) | Used for | World | Europe | United States | China | Single countries | Not known |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        place = {"world": [], "europe": [], "us": [], "china": [], "other": []}
        for b in r["bodies"]:
            region = b["region"].lower()
            text = (b.get("short") or b["name"]) + (f" {b['year']}" if b.get("year") else "") + (", takes it from another" if "adopt" in b.get("relation", "").lower() else "") + {"draft": "", "read": " ◦", "confirmed": " ✓"}[b["state"]]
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
