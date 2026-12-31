#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# AI for Longevity Biomarkers, prototype — after the method of AI4L (Forever Healthy, MIT)
# Copyright (c) 2026 Associazione Hacking Biology — https://biohack.it
"""What the project already knows on a test, gathered for a review: dossier.py <test>  (prints JSON).

Everything here is a lead. Outside this repository the folder ../ may be missing: then the dossier is empty.
"""

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OTHER_NAMES = {"lipoprotein-a": ["lipoprotein a", "lipoprotein(a)", "lp(a)"], "ldl-cholesterol": ["ldl cholesterol", "ldl-c"],"hba1c": ["hba1c", "hemoglobin a1c", "glycated hemoglobin"], "apob": ["apob", "apolipoprotein b"], "hematocrit": ["hematocrit"], "creatinine": ["creatinine", "serum creatinine", "creatinine with egfr"],
               "vitamin-d": ["vitamin d (25-oh)", "25-hydroxyvitamin d", "vitamin d"],
               "egfr": ["egfr", "creatinine with egfr", "estimated glomerular filtration rate"], "uacr": ["uacr", "urine albumin/creatinine", "albumin/creatinine ratio"],
               "hemoglobin": ["hemoglobin", "haemoglobin"], "vitamin-b12": ["vitamin b12", "cobalamin"], "hs-crp": ["hs-crp", "high-sensitivity crp", "crp"], "psa-total": ["psa", "total psa", "prostate-specific antigen"], "total-testosterone": ["total testosterone", "testosterone"], "alt": ["alt", "alanine aminotransferase"], "platelets": ["platelets", "platelet count"]}


def load(name: str, empty: object) -> object:
    path = ROOT / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty


def latest(pattern: str) -> dict:
    found = sorted(ROOT.glob(pattern))
    return json.loads(found[-1].read_text(encoding="utf-8"))["answer"] if found else {}


def catalog(test: str) -> list[dict]:
    data = load("catalog/catalog.json", [])
    rows = data if isinstance(data, list) else data["rows"]
    keep = ("kind", "sex", "age_from", "age_to", "low", "high", "low_included", "high_included", "unit", "said_by", "url", "quote", "note")
    mine = [r for r in rows if r["measure"] == test]
    whole = [r for r in mine if r["kind"] != "population_percentiles"]
    return [{k: r[k] for k in keep if r.get(k) is not None} for r in whole + [r for r in mine if r["kind"] == "population_percentiles"]]


def compounds(names: list[str]) -> list[dict]:
    path = ROOT / "imports/evipedia-tests.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as file:
        rows = [r for r in csv.DictReader(file) if re.sub(r"\s*\([^)]*\)", "", r["test"]).strip().lower() in names]
    rows.sort(key=lambda r: "](http" not in r["context"])
    return [{"compound": r["review"], "value": r["value"][:160], "why": r["why"][:200], "context": r["context"][:260]} for r in rows[:40]]


def dossier(test: str) -> dict:
    names = OTHER_NAMES.get(test, [test.replace("-", " ")])
    same = lambda text: text.lower().replace("-", " ") in [n.replace("-", " ") for n in names]  # noqa: E731
    stages = load("knowledge/stages.json", {"rows": [], "sources": {}})
    specific = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "method/specific/answers").glob("*/*.json"))]
    return {
        "note": "Leads only. Open every source again.",
        "checked_before": catalog(test),
        "steps_read": [{**r, "source": stages["sources"][r["source"]]} for r in stages["rows"] if same(r["test"])],
        "diseases_and_bodies_from_memory": [r for r in load("knowledge/diseases.json", {"rows": []})["rows"] if same(r["test"])],
        "steps_from_memory": [t for t in latest("method/direct/answers/stages_*.json").get("tests", []) if same(t["test"])],
        "persons_from_memory": [r for r in latest("method/direct/answers/optimal_*.json").get("rows", []) if same(r["test"])],
        "specific_questions": [{"place": a["place"], "way": a["way"], "answer": a["answer"]} for a in specific if same(a["test"])],
        "compounds_in_evipedia": compounds(names),
    }


if __name__ == "__main__":
    print(json.dumps(dossier(sys.argv[1]), indent=1, ensure_ascii=False))
