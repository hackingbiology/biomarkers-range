#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The big table: every row of the last full review of each test, with its two levels of authority. ``--check`` for CI.

The levels come from the program that checked the review (ai4l-biomarkers/tools/check.py), never from this page.
Rows whose quotation or numbers the program did not find again are left out and counted. Values stay in the printed unit.
"""

import json
import sys
from pathlib import Path

import units
from overview import TESTS

ROOT = Path(__file__).resolve().parent.parent
KINDS = ("reference_interval", "decision_limit", "optimal", "context_limit", "population_percentiles", "context_effect")
PLACES = {"WORLD": 0, "EU": 1, "US": 2, "CN": 3}
KEEP = ("id", "kind", "step", "low", "high", "low_included", "high_included", "unit", "sex", "age_from", "age_to", "ancestry", "for_whom", "said_by", "region", "relation", "document", "year", "url", "quote", "interests")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def order(row: dict) -> tuple:
    return PLACES.get(row["region"], 5 if row["region"] == "not stated" else 4), row["region"], KINDS.index(row["kind"]), row["W"], row["E"], row["said_by"] or "", -(row["year"] or 0)


def same_unit(test: str, row: dict, masses: dict) -> dict:
    """The limits in the common unit of the test, only where the printed unit is another one."""
    low, high = (units.common(test, row.get(k), row.get("unit"), masses) for k in ("low", "high"))
    return {"cu": units.COMMON[test][0], **({"cl": low} if low else {}), **({"ch": high} if high else {})} if low or high else {}


def tests() -> list[dict]:
    out, masses = [], units.masses()
    for folder in sorted((ROOT / "ai4l-biomarkers/creation").iterdir()):
        done = [p.parent for p in folder.glob("*_full_*/log.json") if "passed" in load(p)]
        if not done:
            continue
        last = max(done, key=lambda p: (p.name.split("_")[0], int(p.name.rsplit("_", 1)[1])))
        review, checked, log = load(last / "rows.json"), {r["id"]: r for r in load(last / "check.json")["rows"]}, load(last / "log.json")
        rows, left = [], 0
        for r in review["rows"]:
            c = checked.get(r["id"], {})
            if c.get("quotation_in_document") != "yes" or not c.get("numbers_in_quotation") or c.get("fields"):
                left += 1
                continue
            rows.append({k: r.get(k) for k in KEEP if r.get(k) is not None} | {"region": r["region"], "said_by": r["said_by"], "year": r.get("year") if isinstance(r.get("year"), int) else None, "W": c["W"], "E": c["E"]} | same_unit(folder.name, r, masses))
        rows.sort(key=order)
        out.append({"id": folder.name, "name": TESTS[folder.name], "day": log["day"], "model": log["model"], "passed": log.get("passed", False), "folder": str(last.relative_to(ROOT)), "left_out": left, "rows": rows})
    return out


def main() -> int:
    data = json.dumps(tests(), ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/")
    head = '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    page = head + (ROOT / "table/page.template.html").read_text(encoding="utf-8").replace("/*DATA*/", f"const DATA={data};")
    path = ROOT / "table/index.html"
    if "--check" in sys.argv:
        fine = path.exists() and path.read_text(encoding="utf-8") == page
        print("table: up to date" if fine else "table: not up to date")
        return 0 if fine else 1
    path.write_text(page, encoding="utf-8")
    all_tests = tests()
    print(f"table: {len(all_tests)} tests, {sum(len(t['rows']) for t in all_tests)} rows, {sum(t['left_out'] for t in all_tests)} left out")
    return 0


if __name__ == "__main__":
    sys.exit(main())
