#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Count where the work is: writes build/coverage.json from data/ and build/decisions.jsonl.

Every count has its denominator (`of`) and says in words what is counted (`what`). An outcome that another
program computes has the value null and names that program: it is unknown here, not zero.
``--check`` writes nothing and exits 1 when build/coverage.json is old.
"""

import argparse
import json
import sys
from pathlib import Path

import brlib
import decide

GATES = ("KIND", "IDENTITY", "PROVENANCE", "CURRENT", "SCOPE", "TRANSFER", "PARTITION")
MUST_PASS = ("KIND", "IDENTITY", "PROVENANCE", "SCOPE", "TRANSFER", "PARTITION")
ANSWERS = ("pass", "fail", "unknown", "not_applicable")
STATES = ("selected", "multiple_contextual", "conditional", "machine_candidate", "conditional_candidate", "conflict", "insufficient_evidence", "not_applicable", "not_evaluated", "withdrawn")
SIGNED = ("selected", "multiple_contextual", "conditional")
FULL = ("selected", "multiple_contextual", "machine_candidate")
CONDITIONAL = ("conditional", "conditional_candidate")
# the summary of several scopes, from the most advanced
SUMMARY = ("signed", "machine_candidate", "conditional", "conflict", "insufficient_evidence", "not_evaluated", "withdrawn", "not_applicable")
RESULT = ("signed", "machine_candidate", "conditional")
VERIFIED = ("machine_verified",)
NO_ROWS = ("NO_EVIDENCE_OF_KIND", "NO_EVIDENCE_FOR_MEASURE")
# reasons of the gate CURRENT that label a row without stopping it
LABEL_ONLY = ("CURRENTNESS_UNKNOWN",)
ELSEWHERE = {
    "O1": ("two builds give the same tables and files", "make check"),
    "O4": ("rows of the export with artifact hash, locator and day of the check", "scripts/export_biohackit.py"),
    "O5": ("rows marked machine_verified whose numbers are not found again at their place", "scripts/extract.py --check"),
    "O6": ("rows of the export that biohack.it can load", "scripts/export_biohackit.py"),
    "O7": ("published examples of methods that give their printed number", "tests/test_methods.py"),
    "O9": ("old rows (first catalog and LifeFrom) that became exactly one evidence record", "scripts/migrate.py --check"),
}


def read_json(path, default):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def tally(values, keys=None):
    """Counts by value, in the order of `keys` or sorted; every key of `keys` is present."""
    counts = {key: 0 for key in keys or ()}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts if keys else dict(sorted(counts.items()))


def count(value, of, what):
    return {"value": value, "of": of, "what": what}


def markers(measures):
    """The measures of the first set grouped into markers: measures that must never be converted into each other are one marker."""
    first = [m for m in measures if m["first_set"]]
    ids = {m["id"] for m in first}
    group = {m["id"]: m["id"] for m in first}
    for measure in first:
        for other in measure["never_convert_to"]:
            if other in ids:
                low, high = sorted((group[measure["id"]], group[other]))
                group = {key: low if value == high else value for key, value in group.items()}
    found = {}
    for measure in first:
        found.setdefault(group[measure["id"]], []).append(measure["id"])
    return [{"id": key, "measure_ids": sorted(members)} for key, members in sorted(found.items())]


def cell(decision, searches, clusters):
    scope = decision["scope"]
    in_play = [c for c in decision["candidates"] if c["gates"]["KIND"] == "pass" and not set(c["reasons"]) & {"SEX_OTHER", "AGE_GROUP_OTHER"}]
    chosen = [c for c in decision["candidates"] if c["disposition"] in ("selected", "alternative")]
    search = searches.get((scope["measure_id"], scope["region"], scope["kind"]))
    return {
        "measure_id": scope["measure_id"], "region": scope["region"], "kind": scope["kind"], "sex": scope["sex"],
        "state": decision["state"], "pending_state": decision["pending_state"], "reasons": decision["reasons"],
        "search": search["result"] if search else "not_searched",
        "rows": len(in_play),
        "rows_verified": sum(1 for c in in_play if c["gates"]["PROVENANCE"] == "pass"),
        "clusters_eligible": len({clusters[c["evidence_id"]] for c in chosen}),
        "ages_covered": decision["age_coverage"],
        "caveats": decision["caveats"],
    }


def summary_state(states):
    """One word for several scopes: the most advanced state that any of them reached."""
    if any(state in ("selected", "multiple_contextual") for state in states):
        return "signed"
    if "machine_candidate" in states:
        return "machine_candidate"
    if any(state in CONDITIONAL for state in states):
        return "conditional"
    for state in SUMMARY[3:]:
        if state in states:
            return state
    return "not_evaluated"


def main_reason(cells, state):
    """The reason that explains most of the scopes in the summary state; a stopped row tells more than an empty kind."""
    finer = ("SOURCES_DIFFER_BY_STEP_OR_SIGN", "SOURCES_NOT_COMPARABLE")
    firsts = [next((code for code in c["reasons"] if code in finer), c["reasons"][0]) for c in cells if c["state"] == state and c["reasons"]]
    counts = tally([code for code in firsts if code not in NO_ROWS] or firsts)
    return min(counts, key=lambda code: (-counts[code], code)) if counts else None


def overview(marker_list, cells, regions):
    """For each marker and region: did any question get a result, and if not, the main reason."""
    found = []
    for marker in marker_list:
        for region in regions:
            mine = [c for c in cells if c["measure_id"] in marker["measure_ids"] and c["region"] == region]
            states = [c["state"] for c in mine]
            state = summary_state(states)
            with_result = sorted({c["kind"] for c in mine if c["state"] in FULL + CONDITIONAL})
            conditions = [code for c in mine if c["state"] in CONDITIONAL for code in c["caveats"] if code in decide.CONDITIONS]
            found.append({
                "marker_id": marker["id"], "region": region, "state": state,
                "reason": None if state in RESULT else main_reason(mine, state),
                "kinds_with_result": with_result,
                "kinds": {kind: sorted({summary_state([c["state"]]) for c in mine if c["kind"] == kind and c["state"] in FULL + CONDITIONAL + ("conflict",)})
                          for kind in sorted({c["kind"] for c in mine if c["state"] in FULL + CONDITIONAL + ("conflict",)})},
                "conditions": sorted(set(conditions), key=conditions.index) if state == "conditional" else [], "scopes": len(mine), "by_state": tally(states),
                "clusters_eligible": max((c["clusters_eligible"] for c in mine), default=0),
            })
    return found


def headline(overview_rows, marker_list):
    """The first look: markers and marker-region pairs with a result, and why the others have none."""
    result = RESULT
    with_result = {o["marker_id"] for o in overview_rows if o["state"] in result}
    reasons = tally(o["reason"] for o in overview_rows if o["reason"])
    return {
        "markers_with_result": count(len(with_result), len(marker_list), "markers of the first set with a result in at least one region"),
        "pairs_with_result": count(sum(1 for o in overview_rows if o["state"] in result), len(overview_rows), "pairs of marker and region with a result for at least one kind of value"),
        "pairs_by_state": {"of": len(overview_rows), "what": "pairs of marker and region, by the most advanced state of their questions",
                           **tally((o["state"] for o in overview_rows), ("signed", "machine_candidate", "conditional", "conflict", "insufficient_evidence", "not_applicable", "not_evaluated", "withdrawn"))},
        "pairs_by_reason": {"of": sum(reasons.values()), "what": "pairs of marker and region without a result, by their main reason",
                            "reasons": dict(sorted(reasons.items(), key=lambda item: (-item[1], item[0])))},
    }


def row_fates(rows, decisions, decided_kinds):
    """For each current row of the first set: the first gate that stops it in the question it fits best."""
    best = {}
    for decision in decisions:
        for candidate in decision["candidates"]:
            if candidate["gates"]["KIND"] == "fail":
                continue
            stopped = [g for g in MUST_PASS if candidate["gates"][g] in ("fail", "unknown")] + (["CURRENT"] if candidate["gates"]["CURRENT"] == "fail" else [])
            held = best.get(candidate["evidence_id"])
            rank = (candidate["disposition"] == "excluded", len(stopped), len(candidate["reasons"]))
            if held is None or rank < held["rank"]:
                best[candidate["evidence_id"]] = {"stopped": stopped, "reasons": candidate["reasons"], "disposition": candidate["disposition"], "rank": rank}
    fates = []
    for row in rows:
        held = best.get(row["id"])
        if row["kind"] not in decided_kinds and not (held and "KIND" in held["stopped"]):
            fates.append({"fate": "shown_side_by_side", "stopped": [], "reasons": []})
        elif held is None:
            fates.append({"fate": "not_asked", "stopped": [], "reasons": []})
        elif held["disposition"] != "excluded":
            # in an answer: with every gate passed, or with a condition (DECISIONS D-32)
            fates.append({"fate": "conditional" if held["stopped"] else "eligible", "stopped": [], "reasons": []})
        elif not held["stopped"]:
            fates.append({"fate": "stopped", "stopped": ["CURRENT"], "reasons": held["reasons"]})
        else:
            fates.append({"fate": "stopped", "stopped": held["stopped"], "reasons": held["reasons"]})
    return fates


def stops(rows, decisions, decided_kinds):
    fates = row_fates(rows, decisions, decided_kinds)
    stopped = [f for f in fates if f["fate"] == "stopped"]
    reasons = tally(code for f in stopped for code in f["reasons"] if code not in LABEL_ONLY or f["stopped"] == ["CURRENT"])
    return {
        "of": len(fates),
        "what": "current evidence rows of the first set; each row is counted once, in the question of its own kind that it fits best",
        "by_fate": tally((f["fate"] for f in fates), ("eligible", "conditional", "stopped", "shown_side_by_side", "not_asked")),
        "first_gate": tally((f["stopped"][0] for f in stopped), GATES),
        "any_gate": tally((gate for f in stopped for gate in f["stopped"]), GATES),
        "by_reason": dict(sorted(reasons.items(), key=lambda item: (-item[1], item[0]))),
    }


def evidence_counts(rows, first_ids, voices, clusters):
    def split(field):
        return {key: {"rows": sum(1 for r in rows if r[field] == key), "verified": sum(1 for r in rows if r[field] == key and r["status"] in VERIFIED)}
                for key in sorted({r[field] for r in rows})}
    return {
        "of": len(rows), "what": "current evidence rows of every measure (the latest revision of each)",
        "first_set": sum(1 for r in rows if r["measure_id"] in first_ids),
        "verified": sum(1 for r in rows if r["status"] in VERIFIED),
        "by_status": tally(r["status"] for r in rows), "by_kind": split("kind"), "by_through": split("through"),
        "by_voice": tally(voices[r["source_id"]] for r in rows),
        "clusters": len({clusters[r["source_id"]] for r in rows}),
    }


def source_rows(sources, artifacts, rows):
    return [{"id": s["id"], "redistribution": s["rights"]["redistribution"], "status": s["status"],
             "artifacts": sum(1 for a in artifacts if a["source_id"] == s["id"]),
             "rows": sum(1 for r in rows if r["source_id"] == s["id"]),
             "rows_verified": sum(1 for r in rows if r["source_id"] == s["id"] and r["status"] in VERIFIED)} for s in sources]


def method_state(root, rules):
    """O10: is this version of the method signed, by whom, which version (DECISIONS D-29)."""
    review = decide.method_review(root)
    signoff = review["signoff"] if review["state"] == "signed" else None
    return {
        "signed": review["state"] == "signed", "state": review["state"],
        "reviewer": signoff["reviewer"] if signoff else None, "role": signoff["role"] if signoff else None, "day": signoff["day"] if signoff else None,
        "rules_version": rules.get("version"), "method_sha256": review["method_sha256"], "files": [f"method/{name}" for name in decide.METHOD_FILES],
        "what": "one signature of a named person on one exact version of the method; people review the method, not each value",
    }


def audit_counts(rows, audits):
    """The second reading by an independent AI: how many verified rows it read, and what it left open."""
    verified = {(r["id"], r["revision"]) for r in rows if r["status"] in VERIFIED}
    mine = [a for a in audits if (a["evidence_id"], a["revision"]) in verified]
    stopped = {(a["evidence_id"], a["revision"]) for a in mine if decide.gates.audit_finding(a)}
    read = {(a["evidence_id"], a["revision"]) for a in mine}
    # a remark on an older revision does not stop the present one, and does not count as a reading of it
    older = {a["evidence_id"] for a in audits} & {key[0] for key in verified - read}
    state = {key[0]: "remark" if key in stopped else "read" for key in read}
    state.update({evidence_id: "older_revision" for evidence_id in older})
    return {
        "of": len(verified), "what": "evidence rows found again by a program; a row is read a second time when data/audits/ holds a line for its present revision",
        "rows_read": len({(a["evidence_id"], a["revision"]) for a in mine}), "rows_stopped": len(stopped),
        "rows_changed_since": len(older), "rows_never_read": len(verified) - len({key[0] for key in read}) - len(older),
        "remarks": tally((a["status"] for a in mine), ("open", "confirmed_error", "dismissed", "no_finding")),
        "rows": dict(sorted(state.items())),
    }


def outcomes(cells, decisions, rows, overview_rows, markers_n, method):
    candidates = [c for d in decisions for c in d["candidates"]]
    found = {
        "O2": count(sum(1 for c in cells if c["state"] != "not_evaluated"), len(cells), "scopes of the first set with a stated result"),
        "O3": count(sum(1 for r in rows if r["status"] in VERIFIED), len(rows), "evidence rows that a program found again in the original"),
        "O8": count(sum(1 for c in candidates if c["reasons"] or c["disposition"] == "selected"), len(candidates), "candidates of decisions with a reason code, or selected"),
        "O10": {**count(1 if method["signed"] else 0, 1, f"the method (rules {method['rules_version']}) is signed by a named person"), "signed_by": method["reviewer"]},
        "O11": count(sum(1 for o in overview_rows if o["clusters_eligible"] > 0), len(overview_rows),
                     f"pairs of marker and region ({markers_n} markers, 4 regions) with at least one independent source that passes every gate"),
    }
    for key, (what, program) in ELSEWHERE.items():
        found[key] = {"value": None, "of": None, "what": what, "computed_by": program}
    return {key: found[key] for key in sorted(found, key=lambda k: int(k[1:]))}


def coverage(data=None):
    """The content of build/coverage.json for a data folder and the decisions built beside it."""
    data = Path(data) if data else brlib.DATA
    root = data.parent
    rules = read_json(root / "method" / "rules-v2.json", None) or read_json(brlib.ROOT / "method" / "rules-v2.json", {})
    words = read_json(root / "method" / "reason-codes.json", None) or read_json(brlib.ROOT / "method" / "reason-codes.json", {})
    decisions = sorted(brlib.read_jsonl(root / "build" / "decisions.jsonl"), key=lambda d: d["id"])
    runs = brlib.read_jsonl(root / "build" / "runs.jsonl")
    measures = brlib.load("measures", data)
    sources = brlib.load("sources", data)
    rows = brlib.current(brlib.load("evidence", data))
    first_ids = {m["id"] for m in measures if m["first_set"]}
    clusters = {s["id"]: s["independence_cluster"] for s in sources}
    by_row = {r["id"]: clusters[r["source_id"]] for r in rows}
    searches = {(s["measure_id"], s["region"], s["kind"]): s for s in brlib.load("searches", data)}
    cells = [cell(d, searches, by_row) for d in decisions if d["scope"]["measure_id"] in first_ids]
    marker_list = markers(measures)
    method = method_state(root, rules)
    audits = brlib.load("audits", data)
    regions = list(rules.get("scope_regions", ()))
    overview_rows = overview(marker_list, cells, regions)
    candidates = [c for d in decisions for c in d["candidates"]]
    used = {code for c in cells for code in c["reasons"] + c["caveats"]} | {code for c in candidates for code in c["reasons"]} | {code for d in decisions for code in d["caveats"]}
    used |= {code for r in rows for code in r["reasons"]} | {"METHOD_NOT_SIGNED"} | {code for run in runs for code in run["reasons"]}
    used |= {line["not_applicable"] for line in brlib.load("scopes", data) if "not_applicable" in line}
    old = [r for r in rows if r["legacy_id"] is not None]
    return {
        "outcomes": outcomes(cells, decisions, rows, overview_rows, len(marker_list), method),
        "headline": headline(overview_rows, marker_list),
        "markers": marker_list,
        "overview": overview_rows,
        "scopes": {"of": len(cells), "what": "scopes of the first set: measure, kind, region, sex", "by_state": tally((c["state"] for c in cells), STATES),
                   "by_search": tally((c["search"] for c in cells), ("found", "not_found", "not_reachable", "not_searched"))},
        "cells": cells,
        "evidence": evidence_counts(rows, first_ids, {s["id"]: s["voice"] for s in sources}, clusters),
        "gates": {gate: {**tally((c["gates"][gate] for c in candidates), ANSWERS), "of": len(candidates),
                         "what": "answers of this gate, one for each evidence row in each scope of its measure"} for gate in GATES},
        "stops": stops([r for r in rows if r["measure_id"] in first_ids], decisions, rules.get("decided_kinds", ())),
        "sources": source_rows(sources, brlib.load("artifacts", data), rows),
        "methods": {"of": len(runs), "what": "stored runs of published methods; none decides", "by_status": tally((r["status"] for r in runs), ("completed", "not_applicable", "indeterminate", "error"))},
        "migration": {"of": len(old), "what": "current evidence rows that come from the first catalog or from an import (they carry the id of their old row)",
                      "by_fate": tally(r["status"] for r in old),
                      "by_through": {key: tally(r["status"] for r in old if r["through"] == key) for key in sorted({r["through"] for r in old})}},
        "method": method,
        "audits": audit_counts(rows, audits),
        "measures": [{"id": m["id"], "name": m["name"], "priority": m["priority"], "first_set": m["first_set"],
                      "rows": sum(1 for r in rows if r["measure_id"] == m["id"]),
                      "rows_verified": sum(1 for r in rows if r["measure_id"] == m["id"] and r["status"] in VERIFIED)} for m in measures],
        "panels": read_json(root / "measures" / "panels.json", {}),
        "reason_words": {code: words.get(code) for code in sorted(used)},
        "rules_version": rules.get("version"),
    }


def text(found):
    return json.dumps(found, indent=1, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=str(brlib.DATA))
    parser.add_argument("--out", help="default: build/coverage.json beside the data folder")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = Path(args.data).resolve()
    out = Path(args.out) if args.out else data.parent / "build" / "coverage.json"
    found = coverage(data)
    if args.check:
        fine = out.exists() and out.read_text(encoding="utf-8") == text(found)
        print("coverage: up to date" if fine else f"coverage: {out} is not up to date: run coverage.py")
        return 0 if fine else 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text(found), encoding="utf-8")
    states = ", ".join(f"{state} {n}" for state, n in found["scopes"]["by_state"].items() if n)
    print(f"coverage: {found['scopes']['of']} scopes of the first set: {states or 'none'}; {found['evidence']['verified']} of {found['evidence']['of']} rows found again by a program")
    return 0


if __name__ == "__main__":
    sys.exit(main())
