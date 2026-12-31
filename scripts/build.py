#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Check rows/, sources/ and measures/, and write catalog/. No dependency.

``--check`` exits 1 when a rule is broken or a generated file is old.
"""

import csv
import io
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYERS = {"official": "Official", "research": "Research", "opinion": "Named expert"}
KINDS = {
    "reference_interval": "Reference interval",
    "population_percentiles": "Distribution in a population",
    "decision_limit": "Decision limit",
    "optimal": "Optimal, by whom",
    "context_limit": "Limit in a situation",
}
REGIONS = {"US", "EU", "CN", "INT"}
AUTHORITIES = {"standard", "guideline", "study", "dataset", "person"}
CONTEXTS = {"medicine", "supplement", "condition", "state", "method"}
STATES = {"draft", "reviewed", "contested", "withdrawn"}


def numbers(text: str) -> set[Decimal]:
    return {Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", text)}


def problems(rows: list[dict], sources: dict, measures: dict) -> list[str]:
    out, seen = [], set()
    for r in rows:
        name, src = r["id"], sources.get(r["source"])
        if name in seen:
            out.append(f"{name}: id used twice")
        seen.add(name)
        if src is None or not src["url"].startswith("https://") and not src["url"].startswith("http://"):
            out.append(f"{name}: source missing")
            continue
        if src["region"] not in REGIONS or src["authority"] not in AUTHORITIES:
            out.append(f"{name}: region or authority of the source")
        if src["layer"] not in LAYERS or (src["countries"] and src["region"] != "EU"):
            out.append(f"{name}: layer or countries of the source")
        if r["measure"] not in measures or r["kind"] not in KINDS or r["status"] not in STATES:
            out.append(f"{name}: measure, kind or status")
        if r["low"] is None and r["high"] is None:
            out.append(f"{name}: no bound")
        for side in ("low", "high"):
            if r[side] is None:
                continue
            try:
                value = Decimal(r[side])
            except InvalidOperation:
                out.append(f"{name}: {side} is not a number")
                continue
            if value not in numbers(r["quote"]):
                out.append(f"{name}: {side} {r[side]} is not in the quotation")
        if r["low"] and r["high"] and Decimal(r["low"]) >= Decimal(r["high"]):
            out.append(f"{name}: low is not below high")
        if r["sex"] not in ("any", "male", "female"):
            out.append(f"{name}: sex")
        if any(c["type"] not in CONTEXTS for c in r["applies_when"]):
            out.append(f"{name}: situation")
        if r["kind"] == "context_limit" and not r["applies_when"]:
            out.append(f"{name}: a limit in a situation names the situation")
        if src["authority"] == "person" and r["kind"] != "optimal":
            out.append(f"{name}: a person can only give an optimal value")
        if src["authority"] == "dataset" and r["kind"] != "population_percentiles":
            out.append(f"{name}: a dataset gives a distribution, not a limit")
    return out


def bound(r: dict) -> str:
    low, high = r["low"], r["high"]
    if low and high:
        return f"{low} – {high}"
    return f"{'≥' if r.get('low_included', True) else '>'} {low}" if low else f"{'≤' if r.get('high_included', True) else '<'} {high}"


def who(r: dict) -> str:
    start, end = r["age_from"], r["age_to"]
    age = f"{start}–{end}" if start and end else f"{start}+" if start else f"up to {end}" if end else "adults"
    words = [{"any": "all", "male": "men", "female": "women"}[r["sex"]], age]
    if r.get("ancestry", "all") != "all":
        words.append(r["ancestry"])
    return ", ".join(words + [c["words"] for c in r.get("applies_when", [])])


def layer_of(r: dict) -> str:
    """Who speaks, for an imported row: read from the words of its source, so approximate."""
    said = r["said_by"]
    if r["basis"] == "functional" or re.search(r"lamkin|rupa health|optimaldx|functional medicine|fm optimal", said, re.IGNORECASE):
        return "commercial"
    if "Attia" in said and "AHA" not in said:
        return "opinion"
    if re.search(r"\b(WHO|KDIGO|AHA|ACC|ESC|EAS|AGA|NCEP|CDC|MedlinePlus|International Diabetes Federation|American Diabetes|American Heart|guideline)\b", said, re.IGNORECASE):
        return "official"
    return "research" if re.search(r"et al|consortium", said, re.IGNORECASE) else "laboratory"


def rules_of(r: dict) -> list[str]:
    """The rules of method/rules.json that brought the row where it is."""
    voice = {"official": "V1", "research": "V2", "opinion": "V3", "laboratory": "V4"}
    out = ["S2"] if r["layer"] == "commercial" else ["S1", voice[r["layer"]]]
    out += ["K1", "P1", "N1"]
    if r["through"] == "own" and r["evidence"]["how"] == "text":
        out.append("N2")
    return out


def cell(words: str) -> str:
    return " ".join(words.replace("|", "/").split())


def everything(data: dict) -> list[dict]:
    """Our rows and those of the imports, in one shape."""
    out = []
    for r in data["rows"]:
        s = data["sources"][r["source"]]
        out.append({**r, "layer": s["layer"], "region": s["region"], "countries": s["countries"], "said_by": f"{s['body']}, {s['year'] or 'no date'}", "url": s["url"], "through": "own", "state": r["status"]})
    for r in data["imports"]["longevity-ranges"]["rows"]:
        out.append({**r, "layer": layer_of(r), "region": None, "countries": [], "url": r["urls"][0] if r["urls"] else None, "through": "longevity-ranges",
                    "state": "imported" if r["bounds_in_quote"] else "imported, bound derived from the quotation"})
    for r in data["imports"]["nhanes-lab-percentiles"]["rows"]:
        out.append({**r, "layer": "research", "region": "US", "countries": [], "said_by": f"NHANES {r['cycles']}, {r['people']} people", "url": "https://github.com/caraulani/nhanes-lab-percentiles", "through": "nhanes-lab-percentiles", "state": "imported"})
    for remark in json.loads((ROOT / "imports/remarks.json").read_text(encoding="utf-8")):  # what a later reading found on imported rows
        hit = [r for r in out if all(r.get(k) == remark[k] for k in ("through", "measure", "kind", "low", "high"))]
        if not hit:
            raise ValueError(f"remark without a row: {remark['measure']}")
        for r in hit:
            r["state"] = f"{remark['says']}: {remark['why']}"
    version = json.loads((ROOT / "method/rules.json").read_text(encoding="utf-8"))["version"]
    return [{**r, "rules": rules_of(r), "rules_version": version} for r in out]


def page(key: str, m: dict, rows: list[dict]) -> str:
    out = [f"# {m['name']}", "", f"Domain: {m['domain']} · LOINC: {m['loinc'] or 'none'} · Unit: {m['unit']} · Can be compared: {m['comparable']}", "",
           "Written by `scripts/build.py`. **Not medical advice; rows marked draft or imported were not reviewed by us.**", ""]
    order = {"official": "Official bodies and guidelines", "research": "Research and surveys", "opinion": "Named experts", "laboratory": "Reference laboratories"}
    for layer, title in order.items():
        found = [r for r in rows if r["layer"] == layer]
        if not found:
            continue
        out += [f"## {title}", "", "| Kind | Value | For whom | Region | Said by | State |", "|---|---|---|---|---|---|"]
        for r in found:
            said = f"[{cell(r['said_by'])[:120]}]({r['url']})" if r["url"] else cell(r["said_by"])[:120]
            where = (r["region"] or "see source") + (f" ({', '.join(r['countries'])})" if r["countries"] else "")
            out.append(f"| {KINDS[r['kind']]} | **{bound(r)}** {r['unit']} | {who(r)} | {where} | {said} | {r['state']} |")
        out.append("")
    if notes := [f"- {bound(r)} {r['unit']}: {' '.join(filter(None, [r.get('meaning'), r.get('note')]))}" for r in rows if r["through"] == "own" and (r.get("meaning") or r.get("note"))]:
        out += ["## Notes", "", *notes, ""]
    if left := sum(r["layer"] == "commercial" for r in rows):
        out += [f"Left out: {left} from commercial or functional medicine lists. They stay in the data, marked `commercial`.", ""]
    return "\n".join(out)


def index(data: dict, rows: list[dict]) -> str:
    counts: dict[str, dict[str, int]] = {}
    for r in rows:
        counts.setdefault(r["measure"], {}).setdefault(r["layer"], 0)
        counts[r["measure"]][r["layer"]] += 1
    out = ["# Catalog", "", "Written by `scripts/build.py`. `·` means that no row exists yet.", ""]
    for domain in dict.fromkeys(m["domain"] for m in data["measures"].values()):
        out += [f"## {domain}", "", "| Measure | Official | Research | Experts | Laboratories |", "|---|:-:|:-:|:-:|:-:|"]
        for key, m in sorted(data["measures"].items(), key=lambda x: x[1]["name"].lower()):
            if m["domain"] == domain:
                c = counts.get(key, {})
                name = f"[{m['name']}]({key}.md)" if c else m["name"]
                out.append(f"| {name} | " + " | ".join(str(c.get(x, "·")) for x in ("official", "research", "opinion", "laboratory")) + " |")
        out.append("")
    return "\n".join(out)


def table(rows: list[dict]) -> str:
    keys = ["measure", "kind", "layer", "region", "sex", "age_from", "age_to", "ancestry", "low", "low_included", "high", "high_included", "unit", "said_by", "url", "quote", "through", "state"]
    handle = io.StringIO()
    writer = csv.writer(handle, lineterminator="\n")
    writer.writerow([*keys, "applies_when", "rules"])
    for r in rows:
        writer.writerow([*(r.get(k) for k in keys), ";".join(f"{c['type']}:{c['code']}" for c in r.get("applies_when", [])), " ".join(r["rules"])])
    return handle.getvalue()


def read() -> dict:
    def load(path: Path) -> dict | list:
        return json.loads(path.read_text(encoding="utf-8"))

    sources: dict = {}
    for f in sorted((ROOT / "sources").glob("*.json")):
        sources |= load(f)
    return {"measures": load(ROOT / "measures/measures.json"), "sources": sources, "rows": [r for f in sorted((ROOT / "rows").glob("*.json")) for r in load(f)],
            "imports": {f.stem: load(f) for f in sorted((ROOT / "imports").glob("*.json")) if f.stem != "PINS"}}


def main() -> int:
    data = read()
    found = problems(data["rows"], data["sources"], data["measures"])
    rows = everything(data)
    found += [f"{r['measure']}: not in measures.json" for r in rows if r["measure"] not in data["measures"]]
    files = {}
    if not found:
        folder = ROOT / "catalog"
        by: dict[str, list[dict]] = {}
        for r in rows:
            by.setdefault(r["measure"], []).append(r)
        files = {folder / f"{k}.md": page(k, data["measures"][k], v) for k, v in by.items()}
        files |= {folder / "README.md": index(data, rows), folder / "catalog.csv": table(rows), folder / "catalog.json": json.dumps({"measures": data["measures"], "rows": rows}, indent=0, ensure_ascii=False) + "\n"}
        if "--check" in sys.argv:
            found += [f"{f.name}: run python3 scripts/build.py" for f, t in files.items() if not f.exists() or f.read_text(encoding="utf-8") != t]
        else:
            folder.mkdir(exist_ok=True)
            for f in folder.iterdir():
                f.unlink()
            for f, t in files.items():
                f.write_text(t, encoding="utf-8")
    print("\n".join(found) or f"{len(rows)} rows, {len(data['rows'])} of our own, {len({r['measure'] for r in rows})} of {len(data['measures'])} measures")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
