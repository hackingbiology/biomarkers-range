#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The state of every measure by priority, counted from the data and written into docs/ROADMAP.md. ``--check`` for CI.

Priorities are in measures/priorities.json. Only the part between the two marks is written here; the rest is by hand.
"""

import json
import sys
from pathlib import Path

from diseases import SAME
from table import tests

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs/ROADMAP.md"
START, END = "<!-- state: written by scripts/roadmap.py -->", "<!-- end of state -->"
REGIONS = {"WORLD": "World", "EU": "Europe", "US": "US", "CN": "China"}
OFFICIAL = ("W1", "W2")  # law or standard of a state; guideline of an official body or a medical society


def load(name: str) -> object:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def priorities(measures: dict) -> dict[str, int]:
    """Every measure has one priority. A name that is not listed, or listed twice, stops the program."""
    data, out = load("measures/priorities.json"), {}
    for level in (1, 2):
        for names in data[str(level)].values():
            for name in names:
                if name not in measures or name in out:
                    raise SystemExit(f"priorities: {name} is unknown or listed twice")
                out[name] = level
    return {m: out.get(m, 3) for m in measures}


def state() -> dict[str, dict]:
    measures = load("measures/measures.json")
    catalog = load("catalog/catalog.json")
    rows = catalog if isinstance(catalog, list) else catalog["rows"]
    listed, reviews = {r["measure"] for r in rows}, {t["id"]: t for t in tests()}
    links: dict[str, list[bool]] = {}
    for r in load("knowledge/diseases.json")["rows"]:
        links.setdefault(SAME.get(r["test"], r["test"]), []).extend(b["state"] in ("read", "confirmed") for b in r["bodies"])
    out = {}
    for name, level in priorities(measures).items():
        review = reviews.get(name)
        found = review["rows"] if review else []
        regions = {r["region"] for r in found if r["W"] in OFFICIAL and r["kind"] in ("reference_interval", "decision_limit")}
        out[name] = {"name": measures[name]["name"], "level": level, "catalog": name in listed, "review": bool(review), "regions": [k for k in REGIONS if k in regions],
                     "optimal": any(r["kind"] == "optimal" for r in found), "links": links.get(name, []), "passed": bool(review and review["passed"])}
    return out


def text(data: dict[str, dict]) -> str:
    lines = ["| Priority | Measures | With a value in the catalog | With a review | Official values for all four regions | With an optimal value | Review passed the audit |", "|---|---|---|---|---|---|---|"]
    for level in (1, 2, 3):
        m = [d for d in data.values() if d["level"] == level]
        lines.append(f"| **{level}** | {len(m)} | {sum(d['catalog'] for d in m)} | {sum(d['review'] for d in m)} | {sum(len(d['regions']) == 4 for d in m)} | {sum(d['optimal'] for d in m)} | {sum(d['passed'] for d in m)} |")
    groups = load("measures/priorities.json")
    for level in (1, 2):
        lines += ["", f"### Priority {level}, one by one", "", "| Measure | Catalog | Review | Official values: still missing | Optimal | Links to diseases read | Audit |", "|---|---|---|---|---|---|---|"]
        for group, names in groups[str(level)].items():
            lines.append(f"| **{group}** | | | | | | |")
            for name in names:
                d = data[name]
                missing = ", ".join(v for k, v in REGIONS.items() if k not in d["regions"]) or "none"
                links = f"{sum(d['links'])} of {len(d['links'])}" if d["links"] else "–"
                lines.append(f"| {d['name']} | {'yes' if d['catalog'] else '–'} | {'yes' if d['review'] else '–'} | {missing if d['review'] else 'not searched yet'} | {'yes' if d['optimal'] else '–'} | {links} | {'passed' if d['passed'] else 'open remarks' if d['review'] else '–'} |")
    rest = sorted(d["name"] for d in data.values() if d["level"] == 3)
    return "\n".join([*lines, "", f"### Priority 3, {len(rest)} measures", "", ", ".join(rest) + "."])


def main() -> int:
    page = PAGE.read_text(encoding="utf-8")
    before, _, rest = page.partition(START)
    _, mark, after = rest.partition(END)
    if not mark:
        raise SystemExit("roadmap: the marks are missing in docs/ROADMAP.md")
    new = f"{before}{START}\n{text(state())}\n{END}{after}"
    if "--check" in sys.argv:
        print("roadmap: up to date" if new == page else "roadmap: not up to date")
        return 0 if new == page else 1
    PAGE.write_text(new, encoding="utf-8")
    print("roadmap: state written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
