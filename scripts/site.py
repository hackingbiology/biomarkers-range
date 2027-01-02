#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Write index.html, the home page of the public site, with the state of each part. ``--check`` for CI."""

import json
import sys
from pathlib import Path

from table import tests

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/hackingbiology/biomarkers-range"


def load(name: str) -> object:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def main() -> int:
    countries, comparison, inventory = [c for c in load("eu/countries.json") if c["group"] == "EU"], load("eu/comparison.json"), load("inventory/inventory.json")
    rows = load("catalog/catalog.json")
    rows = rows if isinstance(rows, list) else rows["rows"]
    lists = sum(c["status"] == "list" for c in countries)
    none = sum(c["status"] == "none" for c in countries)
    used = sum(i["use"] == "in use" for i in inventory)
    reviews = tests()
    sold = [s for s in load("market/services.json")["services"].values() if s["state"] == "read" and s["is_service"]]
    signed = sum(1 for line in (ROOT / "data/signoffs.jsonl").read_text(encoding="utf-8").splitlines() if line.strip())
    signed_words = "No person has signed a value yet." if not signed else f"{signed} answers are signed by a person."
    parts = [
        ("Where we are", "dash/", "Written by a program", f"The first 20 markers in the world, Europe, the United States and China: which have a result, which do not, and the main reason. Then the detail: every stored value, which rule stops it, every source. {signed_words}", "Open the dashboards"),
        ("How it works", "how/", "Present state", "The method, from the search to the final value: kinds of value, mild steps before a disease, what each organisation says, differences within Europe, what is not solid yet.", "Read the explanation"),
        ("Roadmap", f"{REPO}/blob/main/docs/ROADMAP.md", "Present state", "The measures in three priorities, from those that count most for health and length of life; what is there for each one, what is missing, and the order of the work.", "Open the roadmap"),
        ("European Union", "eu/", "First version", f"Who has reference values, where they come from, how much they differ. 27 countries: {lists} with a national list, {none} where we found nothing. {len(comparison)} comparisons.", "Open the page"),
        ("Every value, every source", "table/", "First version", f"{sum(len(t['rows']) for t in reviews)} values for {len(reviews)} tests, side by side: who says it, for whom, what it rests on, with the quotation. World, Europe, United States, China, then single countries. Not read by a person yet.", "Open the table"),
        ("Catalog of values", f"{REPO}/blob/main/catalog/README.md", "Growing", f"{len(rows)} values for {len({r['measure'] for r in rows})} tests, each with who says it and for whom.", "Open the catalog"),
        ("Sources", f"{REPO}/blob/main/inventory/README.md", "Growing", f"{len(inventory)} sources and projects found, {used} in use, each with its limits.", "Open the inventory"),
        ("Optimal values for longevity", f"{REPO}/issues/7", "Being prepared", "What scientists, doctors and well-known voices call optimal, with their exact words, beside the official values.", "Follow the work"),
        ("Services that sell blood tests", f"{REPO}/blob/main/market/README.md", "First version", f"{len(sold)} services read: do they say where their normal and optimal values come from? {sum(s['level'] == 'says nothing' for s in sold)} say nothing on the pages we read. Written by programs and an AI, not checked by a person.", "Read the research"),
        ("AI for Longevity Biomarkers", f"{REPO}/tree/main/ai4l-biomarkers/creation", "First trials", f"A review of one test, written by an AI, checked by a program and audited by another AI, after the open method AI4L of Forever Healthy. {len(reviews)} tests so far. No person has read them yet. Our proposal, not their product.", "Read the reviews"),
        ("United States, Europe, China", f"{REPO}/issues/3", "Planned", "The same tests compared between the three regions.", "Follow the work"),
        ("How we search", f"{REPO}/tree/main/method", "In use", "The questions we give to search engines and AIs, kept so that anyone can repeat them.", "Open the method"),
    ]
    items = "\n".join(f'<li><div><h2>{t}</h2><span class="s">{s}</span></div><p>{d}</p><a href="{u}">{a}</a></li>' for t, u, s, d, a in parts)
    page = (ROOT / "scripts/site.template.html").read_text(encoding="utf-8").replace("{{items}}", items).replace("{{repo}}", REPO)
    path = ROOT / "index.html"
    if "--check" in sys.argv:
        fine = path.exists() and path.read_text(encoding="utf-8") == page
        print("site: up to date" if fine else "site: not up to date")
        return 0 if fine else 1
    path.write_text(page, encoding="utf-8")
    print(f"site: {len(parts)} parts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
