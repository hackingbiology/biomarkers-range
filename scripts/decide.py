#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""For each scope of data/scopes.jsonl: the gates, the sets by source, the state. Writes build/decisions.jsonl.

``--scopes`` writes data/scopes.jsonl again: each measure of the first set, each decided kind, each region, female
and male, context general. A mark ``not_applicable`` typed by a person on a line is kept.
``--check`` writes nothing and exits 1 when data/scopes.jsonl or build/decisions.jsonl is old, or a rule is broken.

A decision never changes an evidence row, joins rows of two sources, or computes a bound. No field written by an
AI is read here. No person has signed anything until data/signoffs.jsonl says so.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import brlib
import gates

REVIEW_CODES = ("REVIEW_MISSING", "REVIEW_REJECTED", "SIGNOFF_OUTDATED", "REVIEWER_NOT_LISTED")
SIGNED_STATES = ("selected", "multiple_contextual")
SCOPE_KEYS = ("measure_id", "kind", "region", "sex", "context")
# the fields of an evidence row that a signature binds, beside the hash of its artifact
SIGNED_FIELDS = ("id", "revision", "measure_id", "source_id", "kind", "form", "low", "low_included", "high", "high_included", "unit",
                 "sex", "age", "context", "stage")
# reasons of the gate CURRENT that label a row without stopping it
LABEL_ONLY = ("CURRENTNESS_UNKNOWN", "SOURCE_SUPERSEDED")


def read_json(path, default):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def method_file(root, name):
    """A file of method/: the one beside the data folder, else the one of the repository."""
    path = Path(root) / "method" / name
    return path if path.exists() else brlib.ROOT / "method" / name


def decision_id(scope):
    return ".".join([scope["measure_id"], gates.KIND_SHORT[scope["kind"]], scope["region"], scope["sex"], scope["context"]]).lower()


def make_scopes(measures, rules, old):
    """The scopes of the first set, in a fixed order, with the marks of the old file kept."""
    marks = {tuple(line[k] for k in SCOPE_KEYS): line["not_applicable"] for line in old if "not_applicable" in line}
    scopes = []
    for measure in measures:
        if not measure["first_set"]:
            continue
        for kind in rules["decided_kinds"]:
            for region in rules["scope_regions"]:
                for sex in ("female", "male"):
                    scope = {"measure_id": measure["id"], "kind": kind, "region": region, "sex": sex, "context": "general"}
                    mark = marks.get(tuple(scope[k] for k in SCOPE_KEYS))
                    scopes.append({**scope, "not_applicable": mark} if mark else scope)
    return scopes


def set_signature(rows):
    """For each unit, the statements of a set as decimals: two sets agree when they say the same in a shared unit."""
    by_unit = {}
    for row in rows:
        stage = row["stage"]
        low = brlib.D(row["low"]) if row["low"] is not None else None
        high = brlib.D(row["high"]) if row["high"] is not None else None
        statement = (row["sex"], gates.band(row), (stage["name"], stage["order"]) if stage else None, row["form"],
                     low, row["low_included"], high, row["high_included"])
        by_unit.setdefault(row["unit"], set()).add(statement)
    return by_unit


def sets_agree(a, b):
    first, second = set_signature(a), set_signature(b)
    shared = set(first) & set(second)
    return bool(shared) and all(first[unit] == second[unit] for unit in shared)


def stated_context(rows, ctx):
    """What the source itself states about the people and the method of a set: (countries, assay), None when not stated."""
    cohorts = {row["cohort_id"] for row in rows}
    if len(cohorts) != 1 or None in cohorts:
        return (None, None)
    cohort = ctx["cohorts"][cohorts.pop()]
    assay = cohort["assay"]
    return (frozenset(cohort["countries"]) or None, (assay["method"], assay["platform"]) if assay["method"] else None)


def contexts_differ(sets, ctx):
    """True when every set states its countries and no two share one, or every set states its method and no two are equal."""
    stated = [stated_context(rows, ctx) for rows in sets]
    countries = [s[0] for s in stated]
    assays = [s[1] for s in stated]
    apart = all(countries) and all(not (a & b) for i, a in enumerate(countries) for b in countries[i + 1:])
    other_method = all(assays) and len(set(assays)) == len(assays)
    return apart or other_method


def age_coverage(rows):
    """The ages in years that the rows cover, merged. `to` null means no upper limit."""
    bands = sorted(((b[0] if b[0] is not None else brlib.D(0), b[2]) for b in map(gates.band, rows)),
                   key=lambda b: (b[0], b[1] is None, b[1] or 0))
    merged = []
    for start, end in bands:
        if merged and (merged[-1][1] is None or start <= merged[-1][1]):
            if merged[-1][1] is not None and (end is None or end > merged[-1][1]):
                merged[-1][1] = end
        else:
            merged.append([start, end])
    return [{"from": text(start), "to": text(end) if end is not None else None} for start, end in merged]


def text(number):
    """A decimal as text, at most three places, without an exponent or trailing zeros."""
    rounded = number.quantize(brlib.D("0.001"))
    whole = rounded.to_integral_value()
    return f"{whole:f}" if rounded == whole else f"{rounded.normalize():f}"


def evidence_digest(row, artifacts):
    """The hash of what a signature must cover in one evidence row: the numbers, for whom, and the file they were found in."""
    artifact = artifacts.get(row["artifact_id"])
    body = {key: row[key] for key in SIGNED_FIELDS}
    body["artifact_sha256"] = artifact["sha256"] if artifact else None
    line = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


def content_sha256(decision, ctx):
    """The hash that a signoff must carry.

    It covers the record as it is before any signature, without content_sha256 and signoff, and the digest of the
    evidence row of each candidate. So a bound that is edited without a new revision also ends a signature.
    """
    body = {k: v for k, v in decision.items() if k not in ("content_sha256", "signoff")}
    if body["state"] in SIGNED_STATES:
        body["state"], body["pending_state"] = "machine_candidate", body["state"]
    body["reasons"] = [code for code in body["reasons"] if code not in REVIEW_CODES]
    if body["state"] == "machine_candidate":
        body["reasons"].append("REVIEW_MISSING")
    body["evidence"] = {c["evidence_id"]: evidence_digest(ctx["evidence"][c["evidence_id"]], ctx["artifacts"]) for c in decision["candidates"]}
    line = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


def why_nothing(candidates, rows):
    """Reasons of a scope without an eligible set. First what stops the rows that come closest to passing, then the rest.

    Among equals the order is that of the gates, so a row whose original was not read says that before its age.
    Only rows of the right kind and sex count. A reason of the gate CURRENT is left out when another is there: that gate
    labels a row and does not stop it.
    """
    if not rows:
        return ["NO_EVIDENCE_FOR_MEASURE"]
    in_play = [c for c in candidates if c["gates"]["KIND"] == "pass" and "SEX_OTHER" not in c["reasons"]]
    if not in_play:
        return ["NO_EVIDENCE_OF_KIND"]

    def stopped(candidate):
        return sum(1 for gate in gates.MUST_PASS if candidate["gates"][gate] in ("fail", "unknown"))

    def ranked(group):
        counts, place = {}, {}
        for candidate in group:
            for position, code in enumerate(candidate["reasons"]):
                counts[code] = counts.get(code, 0) + 1
                place[code] = min(place.get(code, position), position)
        return sorted(counts, key=lambda code: (-counts[code], place[code], code))

    fewest = min(stopped(c) for c in in_play)
    near = ranked([c for c in in_play if stopped(c) == fewest])
    found = near + [code for code in ranked(in_play) if code not in near]
    return [code for code in found if code not in LABEL_ONLY] or found


def eligible_sets(rows, scope, ctx):
    """(candidates by evidence id, eligible sets by source id). A set is the rows of one source for the scope, whole."""
    candidates = {}
    members = {}
    for row in rows:
        answers, reasons = gates.evaluate(row, scope, ctx)
        candidates[row["id"]] = {"evidence_id": row["id"], "revision": row["revision"], "disposition": "excluded",
                                 "gates": {**answers, "PARTITION": "not_applicable"}, "reasons": reasons}
        if answers["KIND"] == "pass" and "SEX_OTHER" not in reasons and "CONTEXT_OTHER" not in reasons:
            members.setdefault(row["source_id"], []).append(row)
    eligible = {}
    for source_id in sorted(members):
        own = [candidates[row["id"]] for row in members[source_id]]
        passing = [c for c in own if all(c["gates"][g] == "pass" for g in gates.ROW_GATES if g != "CURRENT")]
        if len(passing) < len(own):
            # a set is taken whole: the rows that pass wait for the others of their source
            for candidate in passing:
                candidate["gates"]["PARTITION"] = "unknown"
                candidate["reasons"].append("SET_NOT_WHOLE")
            continue
        answer, reasons = gates.partition(members[source_id], scope, ctx)
        for candidate in own:
            candidate["gates"]["PARTITION"] = answer
            candidate["reasons"] += [code for code in reasons if code not in candidate["reasons"]]
        if answer == "pass" and not any("SOURCE_RETRACTED" in c["reasons"] for c in own):
            eligible[source_id] = members[source_id]
    return candidates, eligible


def in_force_first(eligible, candidates):
    """Sets of a source in force when there is one; else all, with the caveat that says so."""
    def state(source_id):
        answers = {candidates[row["id"]]["gates"]["CURRENT"] for row in eligible[source_id]}
        return "pass" if answers == {"pass"} else "fail" if "fail" in answers else "unknown"
    states = {source_id: state(source_id) for source_id in eligible}
    if not eligible or "pass" in states.values():
        return {s: rows for s, rows in eligible.items() if states[s] == "pass"}, []
    caveats = [code for answer, code in (("fail", "OLDER_VERSION"), ("unknown", "CURRENTNESS_UNKNOWN")) if answer in states.values()]
    return eligible, caveats


def conflict(kept, ctx, runs):
    """CONFLICT for the eligible sets: (state, pending_state, reason codes, chosen source ids)."""
    source_ids = sorted(kept)
    sets = [kept[s] for s in source_ids]
    agree = all(sets_agree(sets[0], other) for other in sets[1:])
    clusters = {ctx["sources"][s]["independence_cluster"] for s in source_ids}
    if agree:
        code = "ONLY_ELIGIBLE_CLUSTER" if len(clusters) == 1 else "SOURCES_AGREE"
        return "machine_candidate", "selected", [code], source_ids[:1]
    if len(clusters) == len(source_ids) and contexts_differ(sets, ctx):
        return "machine_candidate", "multiple_contextual", ["DIFFERENT_STATED_CONTEXT"], source_ids
    reasons = ["SOURCES_DIFFER_NO_APPROVED_METHOD"]
    if runs and all("METHOD_INPUTS_MISSING" in run["reasons"] for run in runs):
        reasons.append("METHOD_INPUTS_MISSING")
    return "conflict", None, reasons, []


def runs_of(kept, runs):
    """The stored runs whose inputs are all rows of the eligible sets. They are shown; they do not decide."""
    ids = {row["id"] for rows in kept.values() for row in rows}
    return [run for run in runs if run["inputs"] and all(i["evidence_id"] in ids for i in run["inputs"])]


def decide_scope(line, rows, ctx, rules, runs):
    """The decision record for one line of scopes.jsonl, before any signoff."""
    scope = {k: line[k] for k in SCOPE_KEYS}
    decision = {"id": decision_id(scope), "scope": scope, "rules_version": rules["version"], "rules_sha256": rules["sha256"],
                "state": "insufficient_evidence", "pending_state": None, "candidates": [], "selected_evidence_ids": [],
                "selected_source_ids": [], "age_coverage": [], "run_ids": [], "reasons": [], "caveats": [],
                "content_sha256": "", "signoff": None}
    if "not_applicable" in line:
        decision.update(state="not_applicable", reasons=[line["not_applicable"]])
        return decision
    candidates, eligible = eligible_sets(rows, scope, ctx)
    kept, caveats = in_force_first(eligible, candidates)
    decision["candidates"] = [candidates[row["id"]] for row in rows]
    if not kept:
        decision["reasons"] = why_nothing(decision["candidates"], rows)
        return decision
    used = runs_of(kept, runs)
    state, pending, reasons, chosen = conflict(kept, ctx, used)
    for source_id, members in kept.items():
        for row in members:
            candidate = candidates[row["id"]]
            candidate["disposition"] = "selected" if source_id in chosen else "alternative"
            candidate["reasons"] += [code for code in reasons if code not in candidate["reasons"]]
    selected = [row for source_id in chosen for row in kept[source_id]]
    decision.update(state=state, pending_state=pending, run_ids=sorted(run["id"] for run in used),
                    selected_evidence_ids=sorted(row["id"] for row in selected), selected_source_ids=chosen,
                    age_coverage=age_coverage(selected) if selected else [],
                    reasons=reasons + (["REVIEW_MISSING"] if state == "machine_candidate" else []), caveats=caveats)
    if selected and decision["age_coverage"] != [{"from": "0", "to": None}]:
        decision["caveats"] = caveats + ["AGE_COVERAGE_PARTIAL"]
    return decision


def apply_signoff(decision, signoffs, reviewers):
    """REVIEW: a listed person signed exactly this content. Anything else leaves the state as the program found it."""
    mine = [s for s in signoffs if s["decision_id"] == decision["id"]]
    same = sorted((s for s in mine if s["content_sha256"] == decision["content_sha256"]), key=lambda s: (s["verdict"] != "rejected", s["day"]))
    if mine and not same:
        decision["reasons"].append("SIGNOFF_OUTDATED")
    if not same or decision["state"] != "machine_candidate":
        return
    signoff = same[0] if same[0]["verdict"] == "rejected" else same[-1]
    if signoff["reviewer"] not in reviewers:
        decision["reasons"].append("REVIEWER_NOT_LISTED")
        return
    decision["signoff"] = signoff
    decision["reasons"].remove("REVIEW_MISSING")
    if signoff["verdict"] == "rejected":
        decision["reasons"].append("REVIEW_REJECTED")
        return
    decision["state"], decision["pending_state"] = decision["pending_state"], None


def decide(data=None, ctx=None):
    """Every decision, in the order of data/scopes.jsonl."""
    data = Path(data) if data else brlib.DATA
    root = data.parent
    ctx = ctx or gates.context(data)
    rules_path = method_file(root, "rules-v2.json")
    rules = {**read_json(rules_path, {}), "sha256": brlib.sha256_file(rules_path)}
    registry = read_json(method_file(root, "partition/registry.json"), [])
    methods = registry.get("methods", list(registry.values())) if isinstance(registry, dict) else registry
    approved = [m["id"] for m in methods if isinstance(m, dict) and m.get("approved")]
    if approved:
        raise SystemExit(f"decide: method {approved[0]} is approved, and rules {rules['version']} do not say how a run settles a difference")
    reviewers = {r["name"] if isinstance(r, dict) else r for r in read_json(method_file(root, "reviewers.json"), [])}
    signoffs = brlib.load("signoffs", data)
    runs = brlib.read_jsonl(root / "build" / "runs.jsonl")
    by_measure = {}
    for row in ctx["evidence"].values():
        by_measure.setdefault(row["measure_id"], []).append(row)
    decisions = []
    for line in brlib.load("scopes", data):
        rows = sorted(by_measure.get(line["measure_id"], []), key=lambda row: row["id"])
        decision = decide_scope(line, rows, ctx, rules, runs)
        decision["content_sha256"] = content_sha256(decision, ctx)
        apply_signoff(decision, signoffs, reviewers)
        decisions.append(decision)
    return decisions


def problems(decisions, data):
    """Broken rules in the decisions: schema, a candidate without a reason, a signed state without a signature, an unknown code."""
    known = read_json(method_file(Path(data).parent, "reason-codes.json"), {})
    found = []
    for decision in decisions:
        found += [f"{decision['id']}: {message}" for message in brlib.errors(decision, "decision")]
        if decision["state"] in SIGNED_STATES and not decision["signoff"]:
            found.append(f"{decision['id']}: state {decision['state']} without a signoff")
        if decision["state"] == "not_evaluated":
            found.append(f"{decision['id']}: not evaluated")
        codes = set(decision["reasons"] + decision["caveats"])
        for candidate in decision["candidates"]:
            codes |= set(candidate["reasons"])
            if candidate["disposition"] != "selected" and not candidate["reasons"]:
                found.append(f"{decision['id']}: candidate {candidate['evidence_id']} has no reason")
        found += [f"{decision['id']}: reason code {code} is not in method/reason-codes.json" for code in sorted(codes - set(known))]
    return found


def explained(decisions):
    """O8: (candidates with a reason code or disposition selected, all candidates)."""
    candidates = [c for d in decisions for c in d["candidates"]]
    return sum(1 for c in candidates if c["reasons"] or c["disposition"] == "selected"), len(candidates)


def summary(decisions):
    counts = {}
    for decision in decisions:
        counts[decision["state"]] = counts.get(decision["state"], 0) + 1
    done, total = explained(decisions)
    states = ", ".join(f"{state} {counts[state]}" for state in sorted(counts))
    return f"{len(decisions)} scopes: {states or 'none'}; O8 {done} of {total} candidates explained"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=str(brlib.DATA))
    parser.add_argument("--out", help="default: build/decisions.jsonl beside the data folder")
    parser.add_argument("--scopes", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = Path(args.data).resolve()
    out = Path(args.out) if args.out else data.parent / "build" / "decisions.jsonl"
    scopes_path = data / "scopes.jsonl"
    rules = read_json(method_file(data.parent, "rules-v2.json"), {})
    scopes = make_scopes(brlib.load("measures", data), rules, brlib.read_jsonl(scopes_path))
    if args.scopes:
        brlib.write_jsonl(scopes_path, scopes, brlib.KINDS["scopes"][0])
        if not (data / "signoffs.jsonl").exists():
            brlib.write_jsonl(data / "signoffs.jsonl", [], brlib.KINDS["signoffs"][0])
        marked = sum(1 for scope in scopes if "not_applicable" in scope)
        print(f"decide: {len(scopes)} scopes in {scopes_path}, {marked} marked not_applicable")
        return 0
    decisions = decide(data)
    found = problems(decisions, data)
    if args.check:
        written = scopes_path.read_text(encoding="utf-8") if scopes_path.exists() else ""
        if written != "".join(brlib.canonical(scopes, brlib.KINDS["scopes"][0])):
            found.append(f"{scopes_path}: not up to date: run decide.py --scopes")
        if out.exists() and out.read_text(encoding="utf-8") != "".join(brlib.canonical(decisions, "decision")):
            found.append(f"{out}: not up to date: run decide.py")
    for line in found:
        print(f"decide: {line}")
    if found:
        return 1
    if not args.check:
        brlib.write_jsonl(out, decisions, "decision")
    print(f"decide: {summary(decisions)}{' (check)' if args.check else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
