#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The European Union, country by country: who has reference values, from where, and how much they differ.

``--fetch`` downloads the documents again and takes every number again from them (eu/values.json).
Without options: compares the values and writes eu/comparison.json, eu/README.md and eu/index.html.
``--check`` fails when these files are not up to date. Numbers are taken by a program, except those of a
table published as a picture, marked as such. No threshold is ours.
"""

import csv
import hashlib
import io
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

from sources import CACHE, download, words

EU = Path(__file__).resolve().parent.parent / "eu"
LABS = {"commit": "4fda6882f47343fb9df2f34bf77a6a69262f642e", "name": "LifeFrom Lab Reference Ranges 1.0.0, CC BY 4.0",
        "url": "https://raw.githubusercontent.com/caraulani/lab-reference-ranges/{}/data/ranges.csv"}
SLUGS = {"creatinine-serum": "creatinine", "uric-acid": "uric-acid", "sodium-serum": "sodium", "potassium-serum": "potassium", "calcium-total": "calcium",
         "magnesium-serum": "magnesium", "albumin-serum": "albumin", "serum-iron": "iron", "urea": "urea", "total-bilirubin": "bilirubin", "glucose-fasting": "glucose",
         "hemoglobin": "hemoglobin", "hematocrit": "hematocrit", "rbc": "rbc", "wbc": "wbc", "platelet-count": "platelets", "mcv": "mcv",
         "neutrophils-absolute": "neutrophils", "lymphocytes-absolute": "lymphocytes"}
PLACES = {"norip": ["FI", "SE", "NO", "IS"], "mhh": ["DE"], "ulm": ["DE"], "essen": ["DE"]}
STATUS = ["list", "partial", "study", "local", "none"]


def load(name: str) -> object:
    return json.loads((EU / name).read_text(encoding="utf-8"))


def dump(value: object) -> str:
    return json.dumps(value, indent=1, ensure_ascii=False) + "\n"


def number(text: str, scale: int = 0) -> str:
    return format(Decimal(text.replace(",", ".")).scaleb(scale), "f")


def fetch() -> int:
    CACHE.mkdir(exist_ok=True)
    documents, bad, texts, values = load("documents.json"), 0, {}, []
    for name, d in documents.items():
        path = CACHE / f"eu-{name}.{d['format']}"
        try:
            download(d["url"], path)
        except OSError:
            if "mirror" not in d:
                raise
            download(d["mirror"], path)
        if d["sha256"] and hashlib.sha256(path.read_bytes()).hexdigest() != d["sha256"]:
            print(f"FILE CHANGED  {name}")
            bad += 1
        texts[name] = "" if d["format"] == "png" else words(path, d["format"])
    for row in load("rows.json"):
        if image := row.get("image"):  # a table published as a picture: read by eye, the fingerprint of the picture is checked
            values.append({"measure": row["measure"], "sex": row["sex"], "age": row["age"], "unit": row["unit"], **image, "countries": documents[row["document"]]["countries"],
                           "document": row["document"], "level": documents[row["document"]]["level"], "as_printed": row["note"]})
            continue
        found = re.search(row["pattern"], texts[row["document"]])
        if not found:
            print(f"NOT FOUND  {row['document']} {row['measure']} {row['sex']}")
            bad += 1
            continue
        values.append({"measure": row["measure"], "sex": row["sex"], "age": row["age"], "unit": row["unit"], "low": number(found["low"], row["scale"]),
                       "high": number(found["high"], row["scale"]), "countries": documents[row["document"]]["countries"], "document": row["document"],
                       "level": documents[row["document"]]["level"], "as_printed": found[0][-60:]})
    path = CACHE / "eu-labs.csv"
    download(LABS["url"].format(LABS["commit"]), path)
    for r in csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))):
        measure = SLUGS.get(r["marker_slug"])
        if r["source_id"] not in PLACES or not measure or r["applies_at_age_40"] != "yes" or r["interval_kind"] != "reference_interval" or not r["low_common"] or not r["high_common"]:
            continue
        tens = 1 if measure == "hemoglobin" and r["unit_common"] == "g/dL" else 0
        values.append({"measure": measure, "sex": {"M": "male", "F": "female"}.get(r["sex"], "any"), "age": r["age_printed"], "unit": "g/L" if tens else r["unit_common"],
                       "low": number(r["low_common"], tens), "high": number(r["high_common"], tens), "countries": PLACES[r["source_id"]], "document": r["source_id"],
                       "level": "national" if r["source_id"] == "norip" else "hospital", "as_printed": f"{r['range_as_printed']} {r['unit_printed']}"})
    (EU / "values.json").write_text(dump(values), encoding="utf-8")
    print(f"{len(values)} values, {bad} problems")
    return 1 if bad else 0


def compare(values: list[dict]) -> list[dict]:
    """For a 40-year-old adult: the lowest and highest limits among the national documents, and the results judged differently."""
    out = []
    for measure in sorted({v["measure"] for v in values}):
        mine = [v for v in values if v["measure"] == measure]
        for sex in ["male", "female"] if any(v["sex"] != "any" for v in mine) else ["any"]:
            here = [v for v in mine if v["sex"] in (sex, "any")]
            units = {v["unit"] for v in here}
            if len(units) != 1:
                raise ValueError(f"{measure}: different units {units}")
            national = [v for v in here if v["level"] != "hospital"]
            if len({v["document"] for v in national}) < 2:
                continue
            lows, highs = [Decimal(v["low"]) for v in national], [Decimal(v["high"]) for v in national]
            spread = max((max(lows) - min(lows)) / max(lows), (max(highs) - min(highs)) / max(highs))
            out.append({"measure": measure, "sex": sex, "unit": units.pop(), "low_from": str(min(lows)), "low_to": str(max(lows)), "high_from": str(min(highs)), "high_to": str(max(highs)),
                        "same": spread == 0, "widest_gap_percent": str(round(spread * 100, 1)),
                        "values": [{k: v[k] for k in ("countries", "low", "high", "document", "level", "age")} for v in here]})
    return sorted(out, key=lambda c: -Decimal(c["widest_gap_percent"]))


def readme(countries: list[dict], comparison: list[dict], documents: dict) -> str:
    union = [c for c in countries if c["group"] == "EU"]
    count = {s: [c for c in union if c["status"] == s] for s in STATUS}
    shown = {s: [c for c in countries if c["status"] == s] for s in STATUS}
    title = {"list": "A national list", "partial": "A partial list", "study": "A national study, not a list", "local": "Only local studies", "none": "Nothing found"}
    out = ["# Reference values in the European Union", "", "Written by `scripts/eu.py`. The page is `index.html`; the data are the `.json` files.", "",
           "**There is no list of the European Union.** " + "; ".join(f"{title[s].lower()}: {len(count[s])}" for s in STATUS) + ", out of 27 countries. Norway, Iceland and Liechtenstein, in the European Economic Area, are shown and not counted.", "",
           "\"Nothing found\" means that our searches found nothing. It does not prove that nothing exists: tell us in an issue.", "",
           "| Country | What there is | Who, year | Tests | Where the values come from | Notes | Link |", "|---|---|---|---|---|---|---|"]
    for s in STATUS:
        out += [f"| {c['name']}{' (EEA)' if c['group'] == 'EEA' else ''} | **{title[s]}** | {c['who'] or '—'}{', ' + str(c['year']) if c['year'] else ''} | {c['tests'] or '—'} | {c['origin'] or '—'} | {c['note']} | {f'[source]({c["url"]})' if c['url'] else '—'} |" for c in shown[s]]
    out += ["", "## The same test, compared", "", "For an adult aged 40. Only national documents. *Widest gap* is the larger of the two differences, between the lowest and highest lower limit or upper limit, as a share of the highest.", "",
            "| Test | Sex | Unit | Lower limit | Upper limit | Widest gap | By document |", "|---|---|---|---|---|---|---|"]
    for c in comparison:
        each = "; ".join(f"{'/'.join(v['countries'])} {v['low']}–{v['high']}" for v in c["values"] if v["level"] != "hospital")
        out.append(f"| {c['measure']} | {c['sex']} | {c['unit']} | {c['low_from']} to {c['low_to']} | {c['high_from']} to {c['high_to']} | {c['widest_gap_percent']}% | {each} |")
    out += ["", "## Documents", ""] + [f"- **{'/'.join(d['countries'])}** [{d['title']}]({d['url']}), {d['year']}. Origin of the values: {d['origin']}." for d in documents.values()]
    out += [f"- **DE, Nordic chemistry** {LABS['name']}, commit `{LABS['commit'][:7]}`, https://github.com/caraulani/lab-reference-ranges. The three German sources are single hospitals: shown, never counted as national.", ""]
    return "\n".join(out)


def main() -> int:
    if "--fetch" in sys.argv and fetch():
        return 1
    countries, documents, values = load("countries.json"), load("documents.json"), load("values.json")
    if (len({c["code"] for c in countries if c["group"] == "EU"}), sum(c["group"] == "EEA" for c in countries)) != (27, 3):
        raise ValueError("27 countries of the Union and 3 of the European Economic Area")
    comparison = compare(values)
    page = (EU / "page.template.html").read_text(encoding="utf-8").replace("/*DATA*/", "const DATA=" + json.dumps({"countries": countries, "comparison": comparison, "documents": documents}, ensure_ascii=False).replace("</", "<\\/") + ";")
    page = '<!doctype html>\n<html lang="it">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n' + page
    files = {"comparison.json": dump(comparison), "README.md": readme(countries, comparison, documents), "index.html": page}
    if "--check" in sys.argv:
        old = [n for n, t in files.items() if not (EU / n).exists() or (EU / n).read_text(encoding="utf-8") != t]
        print("not up to date: " + ", ".join(old) if old else "eu: up to date")
        return 1 if old else 0
    for name, text in files.items():
        (EU / name).write_text(text, encoding="utf-8")
    print(f"{len(countries)} countries, {len(comparison)} comparisons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
