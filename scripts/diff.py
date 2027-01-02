#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Say what changed between two releases.

    python3 scripts/diff.py OLD NEW --out build/release [--check]

OLD and NEW are release folders. Writes ``changes.jsonl`` (schema ``change``) and
``changes.md``. A decision that says the same thing gives no line, also when the
rules or a revision number behind it changed.
"""

import argparse
import json
import sys
from pathlib import Path

import brlib
import build_db

TABLES = ("measure", "source", "artifact", "cohort", "evidence", "decision")
BOUND = {"low", "low_included", "high", "high_included", "unit", "form",
         "quantile_low", "quantile_high", "low_ci", "high_ci"}
SCOPE = {"measure_id", "kind", "sex", "context", "stage", "stated_by", "endpoint", "cohort_id", "stratum_id",
         "age_state", "age_from", "age_from_included", "age_to", "age_to_included", "age_unit"}
PROOF = {"artifact_id", "locator", "verification"}
# what does not change the meaning of a record
SILENT = {"evidence": {"revision", "supersedes"}, "decision": {"rules_version", "rules_sha256", "content_sha256"}}
GONE = ("superseded", "retracted")


def read(folder):
    """The manifest and the records of a release, by table and id. Evidence: the current revision."""
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    tables = {}
    for table in TABLES:
        rows = build_db.read_table(folder / "reference.sqlite", table)
        if table == "evidence":
            rows = brlib.current(rows)
        if table == "decision":
            for row in rows:  # a new revision of a candidate is not a new answer
                row["candidates"] = [{k: v for k, v in c.items() if k != "revision"} for c in row["candidates"]]
        tables[table] = brlib.index(rows)
    return manifest, tables


def kind_of_change(table, fields, before, after, rules_changed, touched):
    """(change_type, severity) for a record that is in both releases."""
    if table == "evidence":
        if fields & BOUND:
            return "correction", "bound"
        if fields & SCOPE:
            return "correction", "scope"
        if fields & {"status", "human_review"}:
            return "review", "label"
        return ("source_updated" if fields & PROOF else "editorial"), "none"
    if table == "source":
        if "status" in fields and after["status"] in GONE:
            return "source_withdrawn", "label"
        return ("licence", "label") if "rights" in fields else ("source_updated", "none")
    if table == "decision":
        severity = "state" if fields & {"state", "pending_state"} else "scope"
        if fields <= {"signoff", "state", "pending_state"} and "signoff" in fields:
            return "review", severity
        if after["scope"]["measure_id"] in touched["added"]:
            return "new_evidence", severity
        if after["scope"]["measure_id"] in touched["changed"] or not rules_changed:
            return "correction", severity
        return "policy", severity
    return ("source_updated" if table == "artifact" else "editorial"), ("none" if table == "artifact" else "label")


def changes(old, new):
    """The change records between two release folders, in a fixed order."""
    (old_manifest, old_tables), (new_manifest, new_tables) = read(old), read(new)
    head = {"release_old": old_manifest["release"], "release_new": new_manifest["release"]}
    rules_changed = old_manifest["rules_sha256"] != new_manifest["rules_sha256"]
    touched = {"added": set(), "changed": set()}  # measures whose evidence was added or changed
    found = []

    def line(table, ident, change_type, fields, before, after, severity):
        found.append({**head, "subject_type": table, "subject_id": ident, "change_type": change_type,
                      "fields": fields, "before": before, "after": after, "reason": None, "severity": severity})

    for table in TABLES:
        before_all, after_all = old_tables[table], new_tables[table]
        edge = "state" if table == "decision" else "label" if table == "evidence" else "none"
        for ident in sorted(set(before_all) | set(after_all)):
            before, after = before_all.get(ident), after_all.get(ident)
            if before is None or after is None:
                line(table, ident, "added" if before is None else "removed", [], before, after, edge)
                if table == "evidence":
                    touched["added" if before is None else "changed"].add((after or before)["measure_id"])
                continue
            fields = {k for k in after if after[k] != before.get(k)} - SILENT.get(table, set())
            if not fields:
                continue
            change_type, severity = kind_of_change(table, fields, before, after, rules_changed, touched)
            names = sorted(fields)
            line(table, ident, change_type, names, {k: before.get(k) for k in names},
                 {k: after[k] for k in names}, severity)
            if table == "evidence":
                touched["changed"].add(after["measure_id"])
    if rules_changed:
        keys = ("rules_version", "rules_sha256")
        fields = [k for k in keys if old_manifest[k] != new_manifest[k]]
        moved = any(c["subject_type"] == "decision" and c["change_type"] == "policy" for c in found)
        line("rules", "method/rules-v2.json", "policy", fields, {k: old_manifest[k] for k in fields},
             {k: new_manifest[k] for k in fields}, "state" if moved else "none")
    return found


def words(value):
    return "nothing" if value is None else json.dumps(value, ensure_ascii=False)


def markdown(found, old, new):
    """The summary for a reader."""
    names = [json.loads((Path(d) / "manifest.json").read_text(encoding="utf-8"))["release"] for d in (old, new)]
    out = [f"# Changes from release {names[0]} to release {names[1]}", ""]
    if not found:
        return "\n".join(out + ["Nothing changed.", ""])
    out += [f"{len(found)} changes. \"A reader notices\" says what changes for somebody who reads a value: "
            "none, label, scope, bound or state. It is not a measure of risk to health.", ""]
    for change in found:
        head = f"- **{change['change_type']}**, {change['subject_type']} `{change['subject_id']}`"
        if change["change_type"] in ("added", "removed"):
            out.append(f"{head}. A reader notices: {change['severity']}.")
            continue
        parts = [f"`{f}` from {words(change['before'][f])} to {words(change['after'][f])}" for f in change["fields"]]
        out.append(f"{head}: {'; '.join(parts)}. A reader notices: {change['severity']}.")
    return "\n".join(out + [""])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--out", default=str(brlib.ROOT / "build" / "release"))
    parser.add_argument("--check", action="store_true", help="write nothing; 1 when the two files are old")
    args = parser.parse_args()
    found = changes(args.old, args.new)
    texts = {"changes.jsonl": "".join(brlib.canonical(found, "change")), "changes.md": markdown(found, args.old, args.new)}
    out = Path(args.out)
    if args.check:
        old = [name for name, text in texts.items()
               if not (out / name).exists() or (out / name).read_text(encoding="utf-8") != text]
        print(f"diff: old or missing: {', '.join(old)}" if old else "diff: the two files are up to date")
        return 1 if old else 0
    out.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"diff: {len(found)} changes in {out / 'changes.jsonl'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
