#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Check the canonical files: schema, then the checks X1 to X13 of docs/PLAN.md.

    python3 scripts/validate.py [--data DIR]

One line for each problem: file, id, check, words. Exit 1 when any.
It writes nothing, so it is its own ``--check``. The folder above DIR is read
for ``method/``, ``measures/``, ``build/`` and ``tests/``; a file that is not
there yet is skipped, so that an empty or partly filled ``data/`` passes.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import brlib

VERIFIED = ("machine_verified",)
BOUNDS = {  # form -> (low is set, high is set); None means either
    "two_sided": (True, True),
    "upper_only": (False, True),
    "lower_only": (True, False),
    "point": (None, None),
}
CODE = re.compile(r"^[A-Z][A-Z0-9_]*$")


class Report:
    """The problems found, in the order they were found."""

    def __init__(self, root):
        self.root = root
        self.lines = []

    def add(self, path, ident, check, words):
        try:
            path = Path(path).relative_to(self.root).as_posix()
        except ValueError:
            path = str(path)
        self.lines.append(f"{path}\t{ident}\t{check}\t{words}")


def read_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def read_all(data, report):
    """{kind: [(path, record)]} in the order of the files; bad lines reported."""
    found = {}
    for kind in brlib.KINDS:
        found[kind] = []
        for path in brlib.files(kind, data):
            lines = path.read_text(encoding="utf-8").splitlines()
            for number, line in enumerate(lines, 1):
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as fault:
                    report.add(path, f"line {number}", "schema", f"not JSON: {fault.msg}")
                    continue
                if isinstance(record, dict):
                    found[kind].append((path, record))
                else:
                    report.add(path, f"line {number}", "schema", "a line is not an object")
    return found


def name(record):
    """The words that name a record in a message."""
    if "evidence_id" in record:
        return f"{record.get('evidence_id')}@{record.get('revision')}"
    if "revision" in record:
        return f"{record.get('id')}@{record['revision']}"
    return brlib._sort_key(record)[0]


def check_schema(found, report):
    """Report schema faults; give back the records that have none, for the other checks."""
    good = {}
    for kind, (schema_name, _) in brlib.KINDS.items():
        good[kind] = []
        for path, record in found[kind]:
            before = len(report.lines)
            body = record
            if kind == "scopes" and "not_applicable" in record:
                body = {k: v for k, v in record.items() if k != "not_applicable"}
                if not CODE.match(str(record["not_applicable"])):
                    report.add(path, name(record), "schema", "not_applicable is not a reason code")
            for message in brlib.errors(body, schema_name):
                report.add(path, name(record), "schema", message)
            if len(report.lines) == before:
                good[kind].append((path, record))
    return good


def x1_ids(found, report):
    """Unique ids; one cluster for one publication."""
    for kind, pairs in found.items():
        seen = {}
        for path, record in pairs:
            key = name(record) if kind != "audits" else f"{name(record)} {record.get('field')} {record.get('finding')}"
            if key in seen:
                report.add(path, key, "X1", f"the id is used twice in {kind}")
            seen[key] = path
    for field in ("doi", "pmid"):
        first = {}
        for path, source in found["sources"]:
            value = source.get(field)
            if not value:
                continue
            other = first.setdefault(value.lower(), source)
            if other.get("independence_cluster") != source.get("independence_cluster"):
                report.add(path, source.get("id"), "X1",
                           f"same {field} as {other.get('id')} in another independence_cluster")


def x1_references(found, ctx, report):
    def need(path, record, field, table, what):
        value = record.get(field)
        if value is not None and value not in table:
            report.add(path, name(record), "X1", f"{field} {value!r} is not a {what}")

    for kind in ("artifacts", "cohorts"):
        for path, record in found[kind]:
            need(path, record, "source_id", ctx["sources"], "source")
    for path, row in found["evidence"]:
        need(path, row, "measure_id", ctx["measures"], "measure")
        need(path, row, "source_id", ctx["sources"], "source")
        need(path, row, "artifact_id", ctx["artifacts"], "artifact")
        need(path, row, "cohort_id", ctx["cohorts"], "cohort")
        cohort = ctx["cohorts"].get(row.get("cohort_id"))
        stratum = row.get("stratum_id")
        if stratum is not None and stratum not in {s.get("id") for s in (cohort or {}).get("strata", [])}:
            report.add(path, name(row), "X1", f"stratum_id {stratum!r} is not a stratum of its cohort")
        if row.get("supersedes") is not None and (row.get("id"), row["supersedes"]) not in ctx["revisions"]:
            report.add(path, name(row), "X1", f"supersedes revision {row['supersedes']}, which is not there")
    for path, search in found["searches"]:
        need(path, search, "measure_id", ctx["measures"], "measure")
        for source_id in search.get("source_ids", []):
            if source_id not in ctx["sources"]:
                report.add(path, name(search), "X1", f"source_ids {source_id!r} is not a source")
    for path, scope in found["scopes"]:
        need(path, scope, "measure_id", ctx["measures"], "measure")
    for path, source in found["sources"]:
        if source.get("issuer_region") == "JOINT" and not source.get("jurisdiction"):
            report.add(path, name(source), "X1", "issuer_region JOINT without the regions in jurisdiction")
        for relation in source.get("relations", []):
            if relation.get("type") in ("summary_of", "copy_of") and relation.get("target") not in ctx["sources"]:
                report.add(path, name(source), "X1", f"relation {relation['type']}: {relation.get('target')!r} is not a source")
    for path, audit in found["audits"]:
        if (audit.get("evidence_id"), audit.get("revision")) not in ctx["revisions"]:
            report.add(path, name(audit), "X1", "evidence_id and revision name no evidence row")
        if audit.get("status") in ("confirmed_error", "dismissed") and not audit.get("reason"):
            report.add(path, name(audit), "X1", f"status {audit['status']} without a reason")
        if audit.get("status") == "dismissed" and not audit.get("place"):
            report.add(path, name(audit), "X1", "status dismissed without the place where the document was read again")


def x2_canonical(found, data, report):
    for kind, (schema_name, _) in brlib.KINDS.items():
        for path in brlib.files(kind, data):
            records = [r for p, r in found[kind] if p == path]
            again = "".join(brlib.canonical(records, schema_name))
            if again.encode("utf-8") != path.read_bytes():
                report.add(path, "-", "X2", "the file is not in canonical form: write it with brlib.write_jsonl")


def x3_bounds(path, row, report):
    low, high = row.get("low"), row.get("high")
    want = BOUNDS.get(row.get("form"))
    if want is None:
        return
    for word, value, wanted in (("low", low, want[0]), ("high", high, want[1])):
        if wanted is not None and (value is not None) != wanted:
            report.add(path, name(row), "X3",
                       f"form {row['form']}: {word} must be {'set' if wanted else 'null'}")
        included = row.get(f"{word}_included")
        if value is None and included is not None:
            report.add(path, name(row), "X3", f"{word}_included is set and {word} is null")
        if value is not None and included is None and "BOUND_INCLUSION_UNKNOWN" not in row.get("reasons", []):
            report.add(path, name(row), "X3",
                       f"{word} is set, {word}_included is null and the reason BOUND_INCLUSION_UNKNOWN is missing")
    if low is None and high is None:
        report.add(path, name(row), "X3", "no bound is set")
    if low is not None and high is not None:
        if row["form"] == "point" and brlib.D(low) != brlib.D(high):
            report.add(path, name(row), "X3", "form point: low and high differ")
        if row["form"] != "point" and not brlib.D(low) < brlib.D(high):
            report.add(path, name(row), "X3", f"low {low} is not below high {high}")


def anchored(pattern):
    """True when the pattern compiles, names low or high, and holds a word outside the groups."""
    try:
        groups = re.compile(pattern).groupindex
    except re.error:
        return False
    rest = re.sub(r"\(\?P<\w+>.*?\)|\\[A-Za-z]|\[[^\]]*\]", " ", pattern)
    return bool({"low", "high"} & set(groups)) and bool(re.search(r"[^\W\d_]{2,}", rest))


def x4_proof(path, row, ctx, report):
    if row.get("status") not in VERIFIED:
        return
    missing = [f for f in ("artifact_id", "locator", "verification") if row.get(f) is None]
    if missing:
        report.add(path, name(row), "X4", f"status {row['status']} without {', '.join(missing)}")
        return
    artifact = ctx["artifacts"].get(row["artifact_id"])
    if artifact and row["verification"].get("artifact_sha256") != artifact.get("sha256"):
        report.add(path, name(row), "X4", "verification.artifact_sha256 is not the hash of the artifact")
    if row.get("purpose") is None:
        report.add(path, name(row), "X4", f"status {row['status']} without a purpose: what the document uses the limit for was not read")
    pattern = row["locator"].get("pattern")
    if pattern is not None and not anchored(pattern):
        report.add(path, name(row), "X4",
                   "locator.pattern must name the group low or high and hold a word of the row or column")


NEGATION = re.compile(r"(?i)\b(not|no|non|never|without|except)\b|\bnon[- ]?(pregnan|fasting|diabet|smok)")


def x13_words(path, row, report):
    """DECISIONS D-36, D-39: words are positive and a flag says no; a note that limits says of what.

    A superseded revision is history: it stays as it was written and is not checked here.
    """
    if row.get("status") == "superseded":
        return
    for item in row.get("context", []):
        if NEGATION.search(item.get("words", "")):
            report.add(path, name(row), "X13", f"context {item.get('code')!r}: the words {item.get('words')!r} hold a negation; write them positive and set negated")
    for note in row.get("use_notes", []):
        if NEGATION.search(note.get("words", "")):
            report.add(path, name(row), "X13", f"use note {note.get('words')!r}: the words hold a negation; the type not_for says no")
        if note.get("type") in ("only_for", "not_for") and note.get("of") is None:
            report.add(path, name(row), "X13", f"use note {note.get('words')!r}: {note['type']} does not say of what")
    if row.get("purpose") is None and row.get("use_notes"):
        report.add(path, name(row), "X13", "use notes on a row whose purpose was not read")


def x5_review(path, row, ctx, report):
    if row.get("status") == "contested" and not row.get("reasons"):
        report.add(path, name(row), "X5", "status contested without a reason")


def x6_x7_x8_voice_and_rights(path, row, ctx, report):
    source = ctx["sources"].get(row.get("source_id")) or {}
    if source.get("type") == "named_person" and row.get("kind") != "stated_optimal":
        report.add(path, name(row), "X6", f"a named person gives only stated_optimal, not {row.get('kind')}")
    if row.get("kind") == "stated_optimal" and row.get("stated_by") is None:
        report.add(path, name(row), "X6", "stated_optimal without stated_by")
    if source.get("type") == "population_survey" and row.get("kind") != "population_percentiles":
        report.add(path, name(row), "X7", f"a survey gives only population_percentiles, not {row.get('kind')}")
    if row.get("quote") is not None and source and not (source.get("rights") or {}).get("quote_allowed"):
        report.add(path, name(row), "X8", "quote is set and the rights of the source do not allow a quotation")


def x9_derived(path, row, ctx, report):
    derivation = row.get("derivation") or {}
    if derivation.get("type") != "unit_conversion":
        return
    parents = derivation.get("parents") or []
    if len(parents) != 1 or derivation.get("factor") is None or derivation.get("factor_source") is None:
        report.add(path, name(row), "X9", "a derived row needs exactly one parent, a factor and its source")
    never = (ctx["measures"].get(row.get("measure_id")) or {}).get("never_convert_to", [])
    for parent_id in parents:
        parent = ctx["current"].get(parent_id)
        if parent is None:
            report.add(path, name(row), "X9", f"parent {parent_id!r} is not a current evidence row")
        elif parent.get("measure_id") in never:
            report.add(path, name(row), "X9",
                       f"parent of measure {parent['measure_id']}, which is never converted to {row.get('measure_id')}")


def x10_age(path, ident, age, report):
    if not isinstance(age, dict):
        return
    if age.get("state") == "stated":
        if (age.get("from") is None and age.get("to") is None) or age.get("unit") is None:
            report.add(path, ident, "X10", "age stated without from or to, or without a unit")
    elif age.get("from") is not None or age.get("to") is not None:
        report.add(path, ident, "X10", f"age {age.get('state')} with from or to set")


def x11_panels(found, ctx, root, report):
    if not found["measures"]:
        return
    measures = ctx["measures"]
    path = root / "measures" / "panels.json"
    panels = read_json(path, {})
    for key, panel in panels.items():
        for measure_id in panel.get("always", []):
            if measure_id not in measures:
                report.add(path, key, "X11", f"{measure_id} is not a measure")
            elif measures[measure_id].get("panel") != key:
                report.add(path, key, "X11", f"{measure_id} does not carry the panel {key}")
    for measure_id, measure in measures.items():
        if measure.get("panel") is not None and measure["panel"] not in panels:
            report.add(path, measure_id, "X11", f"panel {measure['panel']!r} is not in measures/panels.json")
    lipids = {"apob", "lipoprotein-a"}
    if "lipids" in panels or lipids & set(measures):
        for measure_id in sorted(lipids - set(panels.get("lipids", {}).get("always", []))):
            report.add(path, "lipids", "X11", f"the panel lipids does not hold {measure_id}")
    path = root / "measures" / "priorities.json"
    listed = set(read_json(path, {}).get("first_set", []))
    marked = {m for m, measure in measures.items() if measure.get("first_set") is True}
    for measure_id in sorted(listed ^ marked):
        where = "in the list and not marked first_set" if measure_id in listed else "marked first_set and not in the list"
        report.add(path, measure_id, "X11", where)


def reason_codes(found, ctx, root):
    """(path, id, code) for every reason code used in data/ and build/."""
    for path, row in found["evidence"]:
        for code in row.get("reasons", []):
            yield path, name(row), code
    for path, scope in found["scopes"]:
        if "not_applicable" in scope:
            yield path, name(scope), scope["not_applicable"]
    build = root / "build"
    for decision in ctx["decisions"] or []:
        codes = decision.get("reasons", []) + decision.get("caveats", [])
        for candidate in decision.get("candidates", []):
            codes += candidate.get("reasons", [])
        for code in codes:
            yield build / "decisions.jsonl", decision.get("id"), code
    for run in brlib.read_jsonl(build / "runs.jsonl"):
        for code in run.get("reasons", []):
            yield build / "runs.jsonl", run.get("id"), code


def known_codes(path):
    """The codes of method/reason-codes.json: keys of an object, or a list of codes or of objects with `code`."""
    listed = read_json(path, None)
    if listed is None:
        return None
    if isinstance(listed, dict):
        listed = listed.get("codes", listed)
    return {c["code"] if isinstance(c, dict) else c for c in listed}


def x12_codes_and_test_ids(found, ctx, root, report):
    path = root / "method" / "reason-codes.json"
    known = known_codes(path)
    used = sorted(set(reason_codes(found, ctx, root)), key=str)
    if known is None and used:
        report.add(path, "-", "X12", f"the file is missing and {len(used)} uses of reason codes cannot be checked")
    for where, ident, code in used if known is not None else []:
        if code not in known:
            report.add(where, ident, "X12", f"reason code {code} is not in method/reason-codes.json")
    ours = {r.get("id") for pairs in found.values() for _, r in pairs} - {None}
    for test_file in sorted((root / "tests").rglob("*.jsonl")) if (root / "tests").is_dir() else []:
        for record in brlib.read_jsonl(test_file):
            if isinstance(record, dict) and record.get("id") in ours:
                report.add(test_file, record["id"], "X12", "an id under tests/ is an id of data/")


def context(found, root):
    by_id = {kind: {r.get("id"): r for _, r in pairs} for kind, pairs in found.items()}
    rows = [r for _, r in found["evidence"]]
    decisions = root / "build" / "decisions.jsonl"
    return {
        **by_id,
        "current": brlib.index(brlib.current(rows)),
        "revisions": {(r["id"], r["revision"]) for r in rows},
        "decisions": brlib.read_jsonl(decisions) if decisions.exists() else None,
    }


def validate(data):
    """The list of problem lines for the data folder; empty when all is well."""
    data = Path(data).resolve()
    root = data.parent
    report = Report(root)
    every = read_all(data, report)
    found = check_schema(every, report)
    ctx = context(found, root)
    x1_ids(found, report)
    x1_references(found, ctx, report)
    x2_canonical(every, data, report)
    for path, row in found["evidence"]:
        x3_bounds(path, row, report)
        x4_proof(path, row, ctx, report)
        x13_words(path, row, report)
        x5_review(path, row, ctx, report)
        x6_x7_x8_voice_and_rights(path, row, ctx, report)
        x9_derived(path, row, ctx, report)
        x10_age(path, name(row), row.get("age"), report)
    for path, source in found["sources"]:
        if source.get("type") == "commercial_list" and source.get("voice") != "commercial":
            report.add(path, source.get("id"), "X7", "a commercial_list must have the voice commercial")
    for path, artifact in found["artifacts"]:
        source = ctx["sources"].get(artifact.get("source_id"))
        if artifact.get("committed") is True and source and (source.get("rights") or {}).get("redistribution") != "open":
            report.add(path, artifact.get("id"), "X8", "committed is true and the rights are not open")
        tail = str(artifact.get("id", "")).rpartition("@")[2]
        if tail != str(artifact.get("sha256", ""))[:12]:
            report.add(path, artifact.get("id"), "X4", "the id does not end with the first 12 characters of sha256")
    for path, cohort in found["cohorts"]:
        for stratum in cohort.get("strata", []):
            if isinstance(stratum, dict):
                x10_age(path, f"{cohort.get('id')}/{stratum.get('id')}", stratum.get("age"), report)
    x11_panels(found, ctx, root, report)
    x12_codes_and_test_ids(found, ctx, root, report)
    return report.lines


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=str(brlib.DATA), help="the data folder (default: data/)")
    parser.add_argument("--check", action="store_true", help="the same: this program never writes")
    args = parser.parse_args()
    lines = validate(args.data)
    for line in lines:
        print(line)
    if lines:
        print(f"validate: {len(lines)} problems", file=sys.stderr)
        return 1
    print("validate: no problem found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
