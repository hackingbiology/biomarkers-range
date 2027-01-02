#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Write the state part of docs/ROADMAP.md and the table "Today" of README.md from build/coverage.json. ``--check`` for CI.

Only the part between the two marks of each page is written here; the rest is by hand. No number is typed: each
is a count of coverage.json. The order of the measures is the one of measures/priorities.json.
"""

import json
import sys
from pathlib import Path

from dashboards import KINDS, REGIONS, SHORT, UNSAID

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs/ROADMAP.md"
COVERAGE = ROOT / "build/coverage.json"
README = ROOT / "README.md"
START, END = "<!-- state: written by scripts/roadmap.py -->", "<!-- end of state -->"
TODAY, TODAY_END = "<!-- today: written by scripts/roadmap.py -->", "<!-- end of today -->"
RESULT = ("signed", "machine_candidate", "conditional")
ANSWER = {"signed": "answer", "machine_candidate": "answer", "conditional": "answer with a condition", "conflict": "sources disagree"}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cell_words(coverage, line):
    """One marker in one region, in words: the kinds of value with an answer, or why there is none."""
    if line["reason"] and line["state"] != "conflict":
        return f"nothing yet: {SHORT.get(line['reason']) or (coverage['reason_words'].get(line['reason']) or line['reason']).rstrip('.').lower()}"
    by_answer = {}
    for kind, found in line["kinds"].items():
        for state in found:
            by_answer.setdefault(ANSWER[state], []).append(KINDS[kind].lower())
    words = "; ".join(f"**{answer}**: {', '.join(kinds)}" for answer, kinds in by_answer.items())
    if line["conditions"]:
        words += " (the document does not say: " + ", ".join(UNSAID[code] for code in line["conditions"] if code in UNSAID) + ")"
    return words or "sources disagree"


def first_set(coverage):
    head = coverage["headline"]
    states = head["pairs_by_state"]
    names = {m["id"]: m["name"] for m in coverage["measures"]}
    method = coverage["method"]
    signed = f"signed by {method['reviewer']}" if method["signed"] else "not signed by a person yet"
    lines = [
        "### The first set: 20 markers in four regions", "",
        f"{head['markers_with_result']['value']} of {head['markers_with_result']['of']} markers have an answer in at least one region. "
        f"Of {states['of']} pairs of marker and region: {states['signed'] + states['machine_candidate']} with an answer, "
        f"{states['conditional']} with an answer that has a condition, {states['conflict']} where sources disagree, "
        f"{states['insufficient_evidence']} with nothing yet. "
        f"{coverage['evidence']['verified']} of {coverage['evidence']['of']} stored values were found again by a program in the original document; "
        f"{coverage['audits']['rows_read']} of those were read a second time by an independent AI. "
        f"The method (rules {method['rules_version']}) is {signed}.", "",
        "An answer is found and checked by a program in the original document. People review the method, not each value.", "",
        "| Marker | " + " | ".join(REGIONS.values()) + " |", "|---|" + "---|" * len(REGIONS),
    ]
    rows = {}
    for line in coverage["overview"]:
        rows.setdefault(line["marker_id"], {})[line["region"]] = cell_words(coverage, line)
    for marker in coverage["markers"]:
        name = " and ".join(names[m] for m in marker["measure_ids"])
        lines.append(f"| {name} | " + " | ".join(rows[marker["id"]][region] for region in REGIONS) + " |")
    return lines


def regions_with_answer(coverage, measure_id):
    found = [REGIONS[c["region"]] for c in coverage["cells"] if c["measure_id"] == measure_id and c["state"] in
             ("selected", "multiple_contextual", "conditional", "machine_candidate", "conditional_candidate")]
    return ", ".join(r for r in REGIONS.values() if r in found)


def priorities(coverage, groups):
    measures = {m["id"]: m for m in coverage["measures"]}
    lines = ["", "### The three priorities", "",
             "| Priority | Measures | In the first set | With a stored value | With a value found again by a program |", "|---|---|---|---|---|"]
    for level in (1, 2, 3):
        mine = [m for m in measures.values() if m["priority"] == level]
        lines.append(f"| **{level}** | {len(mine)} | {sum(m['first_set'] for m in mine)} | {sum(m['rows'] > 0 for m in mine)} | {sum(m['rows_verified'] > 0 for m in mine)} |")
    for level in (1, 2):
        lines += ["", f"### Priority {level}, one by one", "",
                  "| Measure | First set | Stored values | Found again by a program | Regions with an answer |", "|---|---|---|---|---|"]
        for group, names in groups[str(level)].items():
            lines.append(f"| **{group}** | | | | |")
            for name in names:
                m = measures[name]
                answer = (regions_with_answer(coverage, name) or "none yet") if m["first_set"] else "not asked yet"
                lines.append(f"| {m['name']} | {'yes' if m['first_set'] else '–'} | {m['rows']} | {m['rows_verified']} | {answer} |")
    rest = sorted((m for m in measures.values() if m["priority"] == 3), key=lambda m: m["name"].lower())
    proved = [m["name"] for m in rest if m["rows_verified"]]
    lines += ["", f"### Priority 3, {len(rest)} measures", "",
              f"With a value found again by a program: {', '.join(proved) if proved else 'none yet'}.", "",
              "All of them: " + ", ".join(m["name"] for m in rest) + "."]
    return lines


def text(coverage, groups=None):
    """The state part of the roadmap. `groups` are the priorities 1 and 2 by group; by default those of measures/priorities.json."""
    return "\n".join(first_set(coverage) + priorities(coverage, groups or load(ROOT / "measures/priorities.json")))


def today(coverage):
    """The table "Today" of README.md."""
    head, evidence, method = coverage["headline"], coverage["evidence"], coverage["method"]
    states = head["pairs_by_state"]
    read = sum(1 for source in coverage["sources"] if source["rows_verified"])
    imported = sum(v["rows"] for key, v in evidence["by_through"].items() if key != "own")
    signed = f"signed by {method['reviewer']}, {method['day']}" if method["signed"] else "not signed by a person yet"
    rows = [
        ("Measures listed", f"{len(coverage['measures'])}; the first set worked on is {head['markers_with_result']['of']} blood and urine markers"),
        ("Stored values", f"{evidence['of']:,}, each one claim of one source for one group of people"),
        ("Found again by a program in the original document", f"{evidence['verified']:,}, from {read} documents"),
        ("Taken from other open projects, original not read yet", f"{imported:,}; they are shown and answer no question"),
        ("First set: markers with an answer in at least one region", f"{head['markers_with_result']['value']} of {head['markers_with_result']['of']}"),
        ("First set: marker and region", f"{states['signed'] + states['machine_candidate']} with an answer, {states['conditional']} with an answer that has a condition, "
                                         f"{states['conflict']} where sources disagree, {states['insufficient_evidence']} with nothing yet, of {states['of']}"),
        ("Read a second time by an independent AI", f"{coverage['audits']['rows_read']:,} of {coverage['audits']['of']:,} values found by the program"),
        ("The method", f"rules {method['rules_version']}, {signed}. People review the method, not each value"),
        ("Regions asked", ", ".join(REGIONS.values())),
    ]
    return "\n".join(["| | |", "|---|---|"] + [f"| {name} | {value} |" for name, value in rows])


def written(path, start, end, body):
    """(the page with the part between its two marks replaced, the page as it is)."""
    page = path.read_text(encoding="utf-8")
    before, _, rest = page.partition(start)
    _, mark, after = rest.partition(end)
    if not mark:
        raise SystemExit(f"roadmap: the marks are missing in {path.name}")
    return f"{before}{start}\n{body}\n{end}{after}", page


def main():
    if not COVERAGE.exists():
        raise SystemExit("roadmap: build/coverage.json is not there: run make build")
    coverage = load(COVERAGE)
    pages = [(PAGE, *written(PAGE, START, END, text(coverage))), (README, *written(README, TODAY, TODAY_END, today(coverage)))]
    old = [path.relative_to(ROOT).as_posix() for path, new, page in pages if new != page]
    if "--check" in sys.argv:
        print("roadmap: up to date" if not old else f"roadmap: not up to date: {', '.join(old)}: run scripts/roadmap.py")
        return 1 if old else 0
    for path, new, _ in pages:
        path.write_text(new, encoding="utf-8")
    print("roadmap: state written in docs/ROADMAP.md and README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
