#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Explain the answer of a release for one exact question.

    python3 scripts/explain.py MEASURE --kind K --region R --sex S [--age N] [--context general] [--release DIR]

Text on standard output, read from the release only: the state, the chosen set with
source and place, every other candidate with its reasons and gates, the runs, the
caveats and whether the method is signed. No AI is called and nothing is computed from two rows.
"""

import argparse
import json
import sys
from pathlib import Path

import brlib
import build_db

DECIDED = ("reference_interval", "decision_limit", "therapeutic_target", "critical_limit")
NOTICE = "Not medical advice. This text describes what sources state; it does not say what a person should do."


def load(release):
    """The manifest and the tables of the release, each by id (evidence by id and revision)."""
    release = Path(release)
    manifest = json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    tables = {t: build_db.read_table(release / "reference.sqlite", t)
              for t in ("measure", "source", "artifact", "evidence", "decision", "run")}
    by_id = {t: brlib.index(rows) for t, rows in tables.items() if t != "evidence"}
    by_id["evidence"] = {(r["id"], r["revision"]): r for r in tables["evidence"]}
    by_id["current"] = brlib.current(tables["evidence"])
    return manifest, by_id


def included(flag):
    return {1: "included", 0: "not included", None: "inclusion not stated"}[flag]


def bounds(row):
    low = f"from {row['low']} ({included(row['low_included'])})" if row["low"] is not None else "no lower bound stated"
    high = f"to {row['high']} ({included(row['high_included'])})" if row["high"] is not None else "no upper bound stated"
    return f"{low}, {high}, {row['unit']}"


def age(row):
    if row["age_state"] in ("adults", "children", "older_persons"):
        return f"age as printed: {row['age_state'].replace('_', ' ')} (no age in numbers)"
    if row["age_state"] != "stated":
        return f"age {row['age_state']}"
    start = f"from {row['age_from']} ({included(row['age_from_included'])})" if row["age_from"] is not None else "no lower age"
    end = f"to {row['age_to']} ({included(row['age_to_included'])})" if row["age_to"] is not None else "no upper age"
    return f"age {start} {end} {row['age_unit']}"


def holds_age(row, years):
    """True, False, or None when the band cannot be compared with an age in years."""
    if row["age_state"] == "all":
        return True
    if row["age_state"] != "stated" or row["age_unit"] != "years":
        return None
    low, high = row["age_from"], row["age_to"]
    if low is not None and (years < brlib.D(low) or (years == brlib.D(low) and row["age_from_included"] == 0)):
        return False
    if high is not None and (years > brlib.D(high) or (years == brlib.D(high) and row["age_to_included"] != 1)):
        return False
    return True


def place(row, tables):
    locator = row["locator"]
    if locator is None:
        return "place: not stated (no locator)"
    parts = [f"page {locator['page']}" if locator["page"] is not None else None, locator["table"],
             f"row \"{locator['row']}\"" if locator["row"] else None,
             f"column \"{locator['column']}\"" if locator["column"] else None]
    artifact = tables["artifact"].get(row["artifact_id"])
    file = f"; file {artifact['url']}, SHA-256 {artifact['sha256']}" if artifact else ""
    return f"place ({locator['type']}): {', '.join(p for p in parts if p)}{file}"


def evidence_lines(row, tables, indent="  "):
    source = tables["source"][row["source_id"]]
    who = f"; stated by {row['stated_by']['name']} ({row['stated_by']['role']})" if row["stated_by"] else ""
    step = f"; step \"{row['stage']['name']}\"" if row["stage"] else ""
    context = "; ".join(("not " if c["negated"] else "") + c["words"] for c in row["context"])
    notes = [f"{indent}  {note['type'].replace('_', ' ')}: {note['words']}" for note in row["use_notes"]]
    return [
        f"{indent}{row['id']}, revision {row['revision']}: {bounds(row)}{step}",
        f"{indent}  for: sex {row['sex']}; {age(row)}; context {context or 'none stated'}",
        f"{indent}  source: {source['title']} [{source['id']}], {source['type']}, voice {source['voice']}{who}",
        f"{indent}  status: {row['status']}; the source calls it \"{row['kind_source_label']}\"; the document uses it for: {(row['purpose'] or 'not read yet').replace('_', ' ')}",
        f"{indent}  {place(row, tables)}",
    ] + notes


def codes(values):
    return ", ".join(values) if values else "none"


def decision_lines(decision, tables, years):
    out = [f"State: {decision['state']}" + (f" (becomes {decision['pending_state']} when a person signs the method)"
                                           if decision["pending_state"] else ""),
           f"Reasons: {codes(decision['reasons'])}", f"Caveats: {codes(decision['caveats'])}"]
    signoff = decision["signoff"]
    out.append("Review: found and checked by a program in the original document. People review the method, not each value. "
               + (f"The method (rules {signoff['rules_version']}) was read by {signoff['reviewer']} ({signoff['role']}) on {signoff['day']}, verdict {signoff['verdict']}."
                  if signoff else "This version of the method is not signed by a person yet."))
    ages = "; ".join(f"{a['from']} to {a['to'] if a['to'] is not None else 'no upper age'} years"
                     for a in decision["age_coverage"])
    out += [f"Ages covered by the chosen set: {ages or 'none listed'}", ""]
    groups = {"selected": [], "alternative": [], "excluded": []}
    for candidate in decision["candidates"]:
        groups[candidate["disposition"]].append(candidate)
    titles = (("selected", "Chosen set"), ("alternative", "Alternatives, shown side by side"),
              ("excluded", "Other candidates, not used"))
    for key, title in titles:
        out.append(f"{title}: {len(groups[key])}" + ("" if groups[key] else " (none)"))
        for candidate in groups[key]:
            row = tables["evidence"][(candidate["evidence_id"], candidate["revision"])]
            out += evidence_lines(row, tables)
            out.append(f"    reasons: {codes(candidate['reasons'])}")
            out.append("    gates: " + ", ".join(f"{g} {a}" for g, a in candidate["gates"].items()))
            if key == "selected" and years is not None:
                fits = holds_age(row, years)
                answer = {True: "holds", False: "does not hold", None: "cannot be compared with"}[fits]
                out.append(f"    age {years} years: this row {answer} that age")
        out.append("")
    out.append(f"Runs of published methods: {len(decision['run_ids'])}" + ("" if decision["run_ids"] else " (none)"))
    for run_id in decision["run_ids"]:
        run = tables["run"].get(run_id)
        out.append(f"  {run_id}: " + (f"method {run['method_id']}, status {run['status']}, reasons {codes(run['reasons'])}"
                                      if run else "not in this release"))
    return out


def explain(release, measure_id, kind, region, sex, context="general", years=None):
    """(the lines of text, exit code)."""
    manifest, tables = load(release)
    measure = tables["measure"].get(measure_id)
    if measure is None:
        return [f"{measure_id} is not a measure of release {manifest['release']}."], 1
    out = [f"{measure['name']} [{measure_id}]: {kind}, region {region}, sex {sex}, context {context}",
           f"Release {manifest['release']}, rules {manifest['rules_version']}.", NOTICE, ""]
    wanted = {"measure_id": measure_id, "kind": kind, "region": region, "sex": sex, "context": context}
    decision = next((d for d in tables["decision"].values() if d["scope"] == wanted), None)
    if decision is not None:
        return out + decision_lines(decision, tables, years), 0
    rows = [r for r in tables["current"] if r["measure_id"] == measure_id and r["kind"] == kind]
    if kind in DECIDED:
        out.append("State: not_evaluated. This release holds no decision for this question.")
    else:
        out.append("No decision is made for this kind. Every row is shown side by side with who states it; "
                   "nothing is chosen, ranked or averaged.")
    out += ["", f"Rows of this kind for the measure, any region and sex: {len(rows)}" + ("" if rows else " (none)")]
    for row in rows:
        out += evidence_lines(row, tables)
    return out, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("measure")
    parser.add_argument("--kind", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--sex", required=True)
    parser.add_argument("--age", help="years; says which rows of the chosen set hold this age")
    parser.add_argument("--context", default="general")
    parser.add_argument("--release", default=str(brlib.ROOT / "build" / "release"))
    args = parser.parse_args()
    years = brlib.D(args.age) if args.age is not None else None
    lines, code = explain(args.release, args.measure, args.kind, args.region, args.sex, args.context, years)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
