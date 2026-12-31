#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Take the table of tests out of every review of Evipedia: which test, which value, why, for which compound.

``--fetch`` downloads the corpus and writes imports/evipedia-tests.csv. Always writes knowledge/evipedia-spread.md:
for each test, how many different optimal values the reviews give. The cells are copied as they are: they are
leads, not sources. Evipedia by Forever Healthy, CC BY 4.0.
"""

import collections
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from sources import CACHE, download

ROOT = Path(__file__).resolve().parent.parent
URL = "https://evipedia.ai/evipedia-corpus.jsonl"
TABLE = re.compile(r"(?m)^\|[^\n]*Optimal[^\n]*\|\s*\n\|[-:| ]+\|\s*\n((?:\|[^\n]*\n?)+)")
SAME = {  # names that mean the same test; anything else stays apart
    "hba1c": ["hba1c", "hemoglobin a1c", "glycated hemoglobin"], "alt": ["alt", "alanine aminotransferase"], "ast": ["ast", "aspartate aminotransferase"],
    "fasting glucose": ["fasting glucose", "fasting plasma glucose", "fasting blood glucose"], "ldl cholesterol": ["ldl cholesterol", "ldl-c"],
    "triglycerides": ["triglycerides", "fasting triglycerides"], "hs-crp": ["hs-crp", "high-sensitivity c-reactive protein", "hscrp"], "ferritin": ["ferritin", "serum ferritin"],
    "apob": ["apob", "apolipoprotein b"], "vitamin d (25-oh)": ["25-hydroxyvitamin d", "25(oh)d", "vitamin d"], "fasting insulin": ["fasting insulin"], "tsh": ["tsh", "thyroid-stimulating hormone"],
    "homocysteine": ["homocysteine", "plasma homocysteine", "fasting homocysteine"], "total testosterone": ["total testosterone"], "uric acid": ["serum uric acid", "uric acid"], "hdl cholesterol": ["hdl cholesterol", "hdl-c"],
}


def bare(text: str) -> str:
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).strip(" *")


def fetch() -> None:
    CACHE.mkdir(exist_ok=True)
    path = CACHE / "evipedia-corpus.jsonl"
    download(URL, path)
    rows, reviews = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        review = json.loads(line)
        reviews += 1
        for table in TABLE.finditer(review["markdown"]):
            for row in table[1].strip().split("\n"):
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))] + ["", "", ""]
                rows.append([review["slug"], bare(cells[0]), cells[1], cells[2], cells[3]])
    with (ROOT / "imports/evipedia-tests.csv").open("w", encoding="utf-8", newline="") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(["review", "test", "value", "why", "context"])
        out.writerows(rows)
    pin = {"url": URL, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "reviews": reviews, "rows": len(rows), "licence": "CC BY 4.0, Forever Healthy, evipedia.ai"}
    (ROOT / "imports/evipedia-tests.json").write_text(json.dumps(pin, indent=1) + "\n", encoding="utf-8")
    print(f"{reviews} reviews, {len(rows)} rows")


def numbers(cell: str) -> str:
    """The value without words, so that '<5.4%' and 'below 5.4%' are the same."""
    text = bare(cell).lower().replace("–", "-").replace("≤", "<").replace("≥", ">")
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"\b(below|under|less than)\b", "<", re.sub(r"\b(above|over|at least)\b", ">", text))
    return re.sub(r"\s+", "", "".join(re.findall(r"[<>]?\s*\d+(?:\.\d+)?(?:\s*-\s*\d+(?:\.\d+)?)?|men|women|;", text))[:60]).strip(";")


def main() -> int:
    if "--fetch" in sys.argv:
        fetch()
    pin = json.loads((ROOT / "imports/evipedia-tests.json").read_text(encoding="utf-8"))
    with (ROOT / "imports/evipedia-tests.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    out = ["# What the reviews of Evipedia say about the same test", "",
           f"Written by `scripts/evipedia.py`. {pin['reviews']} reviews, {len(rows)} rows of tests. Evipedia by Forever Healthy, CC BY 4.0. The cells are copied, not judged.", "",
           "Each review of AI4L looks for the values again. Here, for each test: in how many reviews it appears, in how many the cell gives a goal of its own and not the usual range or \"no established target\", how many different goals that makes, and the most frequent ones. "
           "A different goal is not always a mistake: some reviews speak of a disease or a treatment. \"Without a link\" counts the goals whose whole row has no link to a source.", "",
           "| Test | Reviews | With a goal | Different goals | Without a link | Most frequent |", "|---|---|---|---|---|---|"]
    for name, others in SAME.items():
        mine = [r for r in rows if re.sub(r"\s*\([^)]*\)", "", r["test"]).strip().lower() in others]
        goals = [r for r in mine if "standard reference" not in r["value"].lower() and "no established" not in r["value"].lower() and numbers(r["value"])]
        kinds = collections.Counter(numbers(r["value"]) for r in goals)
        bare_rows = sum("](http" not in "".join(r.values()) for r in goals)
        out.append(f"| {name} | {len({r['review'] for r in mine})} | {len(goals)} | {len(kinds)} | {bare_rows} | {'; '.join(f'{k} ({n})' for k, n in kinds.most_common(5))} |")
    text, path = "\n".join(out) + "\n", ROOT / "knowledge/evipedia-spread.md"
    if "--check" in sys.argv:
        return 0 if path.read_text(encoding="utf-8") == text else 1
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
