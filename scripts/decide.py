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
AI is read here, except a remark of the second reading (data/audits/), which can only stop a row.

People review the method, not each value (DECISIONS D-29). A named person signs one exact version of the method in
method/signoffs.jsonl. With that signature a result of the program is `selected` or `multiple_contextual`; without
it the same result is `machine_candidate`. A change of the method makes the signature void; a change of the data
does not.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import brlib
import gates

# The files that are the method: what a person signs. The rules (gates, decision table, lists), the register of
# published methods (an approved method would change results) and the list of European countries (it decides what
# answers the region EU). Not signed: method/reason-codes.json, which holds words only, and the code, which is
# checked by the tests.
METHOD_FILES = ("rules-v2.json", "partition/registry.json", "search/countries.json")
SIGNED_STATES = ("selected", "multiple_contextual", "conditional")
SCOPE_KEYS = ("measure_id", "kind", "region", "sex", "context")
# reasons of the gate CURRENT that label a row without stopping it
LABEL_ONLY = ("CURRENTNESS_UNKNOWN",)
# DECISIONS D-32: the reasons of an unknown that become the conditions of a conditional answer
CONDITIONS = ("SPECIMEN_UNKNOWN", "SEX_NOT_REPORTED", "AGE_NOT_REPORTED", "AGE_BOUND_INCLUSION_UNKNOWN", "BOUND_INCLUSION_UNKNOWN",
              "TRACEABILITY_NOT_REPORTED", "PARTITION_NOT_DESCRIBED")
CANDIDATE_STATES = ("machine_candidate", "conditional_candidate")
# reasons that put a row outside the question, so that it is no part of the set of its source
OUTSIDE = ("SEX_OTHER", "CONTEXT_OTHER", "AGE_GROUP_OTHER", "PURPOSE_NOT_GENERAL", "ONLY_FOR_A_DISEASE")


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


def decimals(text):
    return len(text.split(".")[1]) if "." in text else 0


def same_value(a, b, measure, ctx):
    """Do two printed bounds say the same? Each is (text, unit), or None for a side that is not there.

    Equal as decimals in the same unit; or, through a stored factor, equal when one is turned into the unit of the
    other and rounded to the figures that the other prints (5.6 mmol/L and 100 mg/dL of glucose). None: no factor.
    """
    if a is None or b is None:
        return a is None and b is None
    for (value, unit), (other, target) in ((a, b), (b, a)):
        turned = gates.convert(value, unit, target, measure, ctx)
        if turned is None:
            return None
        if turned == brlib.D(other) or turned.quantize(brlib.D(1).scaleb(-decimals(other))) == brlib.D(other):
            return True
    return False


def side(row, name):
    return (row[name], row["unit"]) if row[name] is not None else None


def compare_bands(a, b, measure, ctx):
    """Two rows that are not steps of a scale and fit the same people: agree, sign, differ, or None when units have no factor."""
    low, high = same_value(side(a, "low"), side(b, "low"), measure, ctx), same_value(side(a, "high"), side(b, "high"), measure, ctx)
    if low is None or high is None:
        return None
    if not (low and high):
        return "differ"
    flags = all(a[f] == b[f] or None in (a[f], b[f]) for f in ("low_included", "high_included"))
    return "agree" if flags else "by_hand"


def upper_side(row, name):
    """Does the exact value of this bound belong to the step above it? None when the source does not say."""
    included = row[f"{name}_included"]
    if included is None:
        return None
    return included if name == "low" else not included


def compare_scales(a_rows, b_rows, measure, ctx):
    """Steps of a scale are compared as scales: the cut points of one beside those of the other (DECISIONS D-35).

    agree: every cut point of the shorter scale is one of the longer, with the exact value on the same side.
    by_hand: a shared cut point puts the exact value on different sides, or the scales share only some cut points.
    differ: no cut point in common. None: the units have no stored factor between them.
    """
    def cuts(rows):
        return [(side(row, name), upper_side(row, name)) for row in rows for name in ("low", "high") if row[name] is not None]

    def matches(cut, others):
        answers = [(same_value(cut[0], other[0], measure, ctx), other[1]) for other in others]
        if answers and all(answer is None for answer, _ in answers):
            return None
        return [where for answer, where in answers if answer]
    first, second = cuts(a_rows), cuts(b_rows)
    found = {"a": [matches(cut, second) for cut in first], "b": [matches(cut, first) for cut in second]}
    if None in found["a"] or None in found["b"]:
        return None
    if not any(found["a"]):
        return "differ"
    if not (all(found["a"]) or all(found["b"])):
        return "by_hand"
    # every cut point of one scale is in the other: do they put the exact value on the same side?
    sides = {}
    for scale, own in (("a", first), ("b", second)):
        for (value, where), shared in zip(own, found[scale]):
            if shared:
                key = next(k for k in list(sides) + [value] if same_value(k, value, measure, ctx))
                sides.setdefault(key, {"a": set(), "b": set()})[scale].add(where)
    for held in sides.values():
        known = [held[scale] - {None} for scale in ("a", "b")]
        if known[0] and known[1] and known[0] != known[1]:
            return "by_hand"
    return "agree"


def compare_sets(a_rows, b_rows, measure, ctx):
    """Like with like (DECISIONS D-32): rows for the same situation, a sex and ages that meet, units with a stored factor.

    agree, differ, by_hand (they differ only by a step or by how a sign or an end is written), or not_comparable.
    """
    found = []
    for a in a_rows:
        for b in b_rows:
            like = gates.situation(a, ctx)[0] == gates.situation(b, ctx)[0] and gates.sexes_meet(a, b) and gates.bands_overlap(gates.band(a), gates.band(b))
            if like and a["stage"] is None and b["stage"] is None:
                found.append(compare_bands(a, b, measure, ctx))
    # a scale is compared as a scale, also with one limit alone of the other source: does that limit fall on a cut point?
    if any(row["stage"] is not None for row in a_rows + b_rows):
        for unit in sorted({row["unit"] for row in a_rows}):
            mine = [row for row in a_rows if row["unit"] == unit]
            theirs = [b for b in b_rows if any(gates.situation(a, ctx)[0] == gates.situation(b, ctx)[0] and gates.sexes_meet(a, b)
                                               and gates.bands_overlap(gates.band(a), gates.band(b)) for a in mine)]
            if theirs and any(row["stage"] is not None for row in mine + theirs):
                found.append(compare_scales(mine, theirs, measure, ctx))
    found = [answer for answer in found if answer is not None]
    if not found:
        return "not_comparable"
    return "differ" if "differ" in found else "by_hand" if "by_hand" in found else "agree"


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
    """The ages in years that the rows cover, merged. `to` null means no upper limit.

    A row whose age is a printed word (adults) gives no years: the caveat AGE_ADULTS_AS_PRINTED says it instead.
    """
    numbered = [row for row in rows if row["age"]["state"] in ("stated", "all")]
    bands = sorted(((b[0] if b[0] is not None else brlib.D(0), b[2]) for b in map(gates.band, numbered)),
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


def method_sha256(root):
    """The hash of the method: one line for each file of METHOD_FILES with its own hash."""
    lines = []
    for name in METHOD_FILES:
        path = method_file(root, name)
        lines.append(f"{name} {brlib.sha256_file(path) if path.exists() else 'absent'}\n")
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def method_review(root):
    """Gate REVIEW: did a listed person sign exactly this version of the method?

    Gives {"state", "signoff", "reasons", "method_sha256"}. state is signed, rejected, outdated, not_listed or
    not_signed. Only `signed` turns a result of the program into selected or multiple_contextual.
    """
    root = Path(root)
    current = method_sha256(root)
    signoffs = brlib.read_jsonl(root / "method" / "signoffs.jsonl")
    for signoff in signoffs:
        faults = brlib.errors(signoff, "signoff")
        if faults:
            raise SystemExit(f"decide: method/signoffs.jsonl: {faults[0]}")
    reviewers = {r["name"] if isinstance(r, dict) else r for r in read_json(method_file(root, "reviewers.json"), [])}
    same = sorted((s for s in signoffs if s["method_sha256"] == current), key=lambda s: s["day"])
    found = {"state": "not_signed", "signoff": None, "reasons": ["METHOD_NOT_SIGNED"], "method_sha256": current}
    rejected = [s for s in same if s["verdict"] == "rejected"]
    listed = [s for s in same if s["verdict"] == "approved" and s["reviewer"] in reviewers]
    if rejected:
        found.update(state="rejected", signoff=rejected[-1], reasons=["METHOD_REJECTED"])
    elif listed:
        found.update(state="signed", signoff=listed[-1], reasons=[])
    elif same:
        found.update(state="not_listed", reasons=["METHOD_NOT_SIGNED", "REVIEWER_NOT_LISTED"])
    elif signoffs:
        found.update(state="outdated", reasons=["METHOD_NOT_SIGNED", "METHOD_SIGNOFF_OUTDATED"])
    return found


FIRST_CAVEATS = ("REFERENCE_INTERVAL_NOT_A_GOAL",)


def why_nothing(candidates, rows):
    """Reasons of a scope without an eligible set. First what stops the rows that come closest to passing, then the rest.

    Among equals the order is that of the gates, so a row whose original was not read says that before its age.
    Only rows of the right kind and sex, of sources that speak for the region, count. A reason of the gate CURRENT is left out when another is there: that gate
    labels a row and does not stop it.
    """
    if not rows:
        return ["NO_EVIDENCE_FOR_MEASURE"]
    in_play = [c for c in candidates if c["gates"]["KIND"] == "pass" and not set(c["reasons"]) & {"SEX_OTHER", "AGE_GROUP_OTHER"}]
    if not in_play:
        return ["NO_EVIDENCE_OF_KIND"]
    # the reasons of a region come from the sources of that region: what a source of another place lacks says nothing here
    in_play = [c for c in in_play if "REGION_NOT_COVERED" not in c["reasons"]]
    if not in_play:
        return ["REGION_NOT_COVERED"]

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
    """(candidates by evidence id, full sets by source id, conditional sets by source id).

    A set is the rows of one source for the scope, whole. Full: every row passes every gate. Conditional (DECISIONS
    D-32): no gate fails, kind and proof pass, and some gate answers unknown. A fail, or a number not found in the
    original, stops the set.
    """
    candidates = {}
    members = {}
    for row in rows:
        answers, reasons = gates.evaluate(row, scope, ctx)
        candidates[row["id"]] = {"evidence_id": row["id"], "revision": row["revision"], "disposition": "excluded",
                                 "gates": {**answers, "PARTITION": "not_applicable"}, "reasons": reasons}
        if answers["KIND"] == "pass" and not set(reasons) & set(OUTSIDE):
            members.setdefault(row["source_id"], []).append(row)
    full, conditional = {}, {}
    for source_id in sorted(members):
        own = [candidates[row["id"]] for row in members[source_id]]

        def stopped(candidate):
            answers = candidate["gates"]
            return "fail" in answers.values() or answers["PROVENANCE"] != "pass"
        if any(stopped(c) for c in own):
            # a set is taken whole: the rows that could answer wait for the others of their source
            for candidate in own:
                if not stopped(candidate):
                    candidate["gates"]["PARTITION"] = "unknown"
                    candidate["reasons"].append("SET_NOT_WHOLE")
            continue
        answer, reasons = gates.partition(members[source_id], scope, ctx)
        for candidate in own:
            candidate["gates"]["PARTITION"] = answer
            candidate["reasons"] += [code for code in reasons if code not in candidate["reasons"]]
        if answer == "fail":
            continue
        whole = all(c["gates"][g] == "pass" for c in own for g in gates.MUST_PASS)
        (full if whole else conditional)[source_id] = members[source_id]
    return candidates, full, conditional


def in_force_first(eligible, candidates):
    """Sets of a source in force when there is one; else those of which we do not know, with the caveat that says so."""
    def in_force(source_id):
        return all(candidates[row["id"]]["gates"]["CURRENT"] == "pass" for row in eligible[source_id])
    known = {s: rows for s, rows in eligible.items() if in_force(s)}
    if known or not eligible:
        return known, []
    return eligible, ["CURRENTNESS_UNKNOWN"]


def precedence(source_id, members, ctx):
    """Among sets that say the same: the longer scale first (D-35), then an original before a summary (D-31)."""
    summary = any(relation["type"] == "summary_of" for relation in ctx["sources"][source_id]["relations"])
    return (-sum(1 for row in members if row["stage"] is not None), summary)


def conflict(kept, ctx, runs, measure):
    """CONFLICT for the eligible sets: (state, pending_state, reason codes, chosen source ids)."""
    source_ids = sorted(kept)
    sets = [kept[s] for s in source_ids]
    answers = {compare_sets(sets[0], other, measure, ctx) for other in sets[1:]}
    clusters = {ctx["sources"][s]["independence_cluster"] for s in source_ids}
    if answers <= {"agree"}:
        code = "ONLY_ELIGIBLE_CLUSTER" if len(clusters) == 1 else "SOURCES_AGREE"
        # DECISIONS D-35: among scales that agree the longer one is given; the others stay named as alternatives
        order = {s: precedence(s, kept[s], ctx) for s in source_ids}
        chosen = min(source_ids, key=lambda s: (order[s], s))
        reasons = [code] + (["LONGER_SCALE_GIVEN"] if len({steps for steps, _ in order.values()}) > 1 else [])
        if any(steps == order[chosen][0] and summary for steps, summary in order.values()) and not order[chosen][1]:
            # DECISIONS D-31: with scales of one length the original comes before the summary
            reasons.append("ORIGINAL_BEFORE_SUMMARY")
        situations = {gates.situation(row, ctx) for row in kept[chosen]}
        if len(situations) > 1:
            # DECISIONS D-33: one source, different values by situation: the whole set, never one of them alone
            return "machine_candidate", "multiple_contextual", reasons + ["VALUES_BY_SITUATION"], [chosen]
        return "machine_candidate", "selected", reasons, [chosen]
    if len(clusters) == len(source_ids) and contexts_differ(sets, ctx):
        return "machine_candidate", "multiple_contextual", ["DIFFERENT_STATED_CONTEXT"], source_ids
    reasons = ["SOURCES_DIFFER_NO_APPROVED_METHOD"]
    if "differ" not in answers:
        reasons.append("SOURCES_DIFFER_BY_STEP_OR_SIGN" if "by_hand" in answers else "SOURCES_NOT_COMPARABLE")
    if runs and all("METHOD_INPUTS_MISSING" in run["reasons"] for run in runs):
        reasons.append("METHOD_INPUTS_MISSING")
    return "conflict", None, reasons, []


REPEATS = ("derived_from", "adopts", "quotes", "translates", "shares_issuer")


def repeating(eligible, ctx, measure):
    """DECISIONS D-40: {source that repeats: {"of": the source it repeats, "other_sign": it words a sign otherwise}}.

    A source repeats another when its record says so (derived_from, adopts, quotes, translates, shares_issuer), both are
    of one independence cluster, both could answer, and every limit of it that can be set beside the other is one of
    the other's limits. The same number with another wording of the sign is still the same limit.
    """
    found = {}
    for source_id, members in eligible.items():
        source = ctx["sources"][source_id]
        for relation in source["relations"]:
            other = relation["target"]
            if relation["type"] not in REPEATS or other not in eligible or other == source_id or other in found:
                continue
            if ctx["sources"][other]["independence_cluster"] != source["independence_cluster"]:
                continue
            theirs = [(side(row, name), upper_side(row, name)) for row in eligible[other] for name in ("low", "high") if row[name] is not None]
            matches = []
            for row in members:
                for name in ("low", "high"):
                    if row[name] is None:
                        continue
                    answers = [(same_value(side(row, name), cut, measure, ctx), where) for cut, where in theirs]
                    if all(answer is None for answer, _ in answers):
                        continue  # another scale or unit: nothing to set beside it
                    sides = {where for answer, where in answers if answer}
                    mine = upper_side(row, name)
                    matches.append((bool(sides), mine is not None and bool(sides - {None}) and mine not in sides))
            if matches and all(hit for hit, _ in matches):
                found[source_id] = {"of": other, "other_sign": any(other_sign for _, other_sign in matches)}
                break
    return found


def runs_of(kept, runs):
    """The stored runs whose inputs are all rows of the eligible sets. They are shown; they do not decide."""
    ids = {row["id"] for rows in kept.values() for row in rows}
    return [run for run in runs if run["inputs"] and all(i["evidence_id"] in ids for i in run["inputs"])]


def decide_scope(line, rows, ctx, rules, runs):
    """The decision record for one line of scopes.jsonl, before the gate REVIEW."""
    scope = {k: line[k] for k in SCOPE_KEYS}
    decision = {"id": decision_id(scope), "scope": scope, "rules_version": rules["version"], "rules_sha256": rules["sha256"],
                "state": "insufficient_evidence", "pending_state": None, "candidates": [], "selected_evidence_ids": [],
                "selected_source_ids": [], "age_coverage": [], "run_ids": [], "reasons": [], "caveats": [], "signoff": None}
    if "not_applicable" in line:
        decision.update(state="not_applicable", reasons=[line["not_applicable"]])
        return decision
    candidates, full, conditional = eligible_sets(rows, scope, ctx)
    decision["candidates"] = [candidates[row["id"]] for row in rows]
    measure = ctx["measures"][scope["measure_id"]]
    eligible = {**full, **conditional}
    # DECISIONS D-40: inside one cluster the document that states the limit first answers; one that repeats it is listed
    echoes = repeating(eligible, ctx, measure)
    full = {s: members for s, members in full.items() if s not in echoes}
    conditional = {s: members for s, members in conditional.items() if s not in echoes}
    # DECISIONS D-32: a full answer always comes before a conditional one
    kept, caveats = in_force_first(full, candidates)
    whole = bool(kept)
    weaker, weaker_caveats = in_force_first(conditional, candidates)
    if not kept:
        kept, caveats = weaker, weaker_caveats
    else:
        # DECISIONS D-37: a better filled form does not win. A conditional source that says something else is shown beside the full one
        against = {s: rows for s, rows in weaker.items() if any(compare_sets(rows, other, measure, ctx) in ("differ", "by_hand") for other in kept.values())}
        if not against:
            # DECISIONS D-35, D-31: nor does it hide a longer scale that says the same, or an original behind its summary
            best = min(precedence(s, members, ctx) for s, members in kept.items())
            against = {s: rows for s, rows in weaker.items() if precedence(s, rows, ctx) < best
                       and all(compare_sets(rows, other, measure, ctx) == "agree" for other in kept.values())}
        kept = {**kept, **against}
    if not kept:
        decision["reasons"] = why_nothing(decision["candidates"], rows)
        return decision
    used = runs_of(kept, runs)
    state, pending, reasons, chosen = conflict(kept, ctx, used, measure)
    whole = all(source_id in full for source_id in chosen or kept)
    if state == "machine_candidate" and not whole:
        state, pending = "conditional_candidate", "conditional"
    carried = []
    for source_id, members in kept.items():
        for row in members:
            candidate = candidates[row["id"]]
            candidate["disposition"] = "selected" if source_id in chosen else "alternative"
            own = gates.caveats(row, ctx)
            candidate["reasons"] += [code for code in reasons + own if code not in candidate["reasons"]]
            if source_id in chosen or not chosen:
                carried += [code for code in own if code not in carried]
    # an eligible source never vanishes: what is not chosen is listed beside the answer, with the reason
    for source_id, members in eligible.items():
        if source_id in kept:
            continue
        if source_id in echoes:
            why = ["REPEATS_ANOTHER_DOCUMENT"]
            if echoes[source_id]["other_sign"] and echoes[source_id]["of"] in (chosen or kept) and "SIGN_WORDED_OTHERWISE" not in carried:
                carried.append("SIGN_WORDED_OTHERWISE")
        elif source_id in full or source_id in weaker or not whole:
            answers = {compare_sets(members, other, measure, ctx) for other in kept.values()}
            why = ["SOURCES_AGREE"] if answers <= {"agree"} else ["SOURCES_NOT_COMPARABLE"]
        else:
            why = []  # a source of which we do not know whether it is in force, beside one that is: its reason says so
        for row in members:
            candidate = candidates[row["id"]]
            candidate["disposition"] = "alternative"
            candidate["reasons"] += [code for code in why if code not in candidate["reasons"]]
    selected = [row for source_id in chosen for row in kept[source_id]]
    # the conditions of a conditional answer: what the chosen rows leave unknown, in the order of the gates
    conditions = []
    for row in [] if whole else selected or [row for members in kept.values() for row in members]:
        conditions += [code for code in candidates[row["id"]]["reasons"] if code in CONDITIONS and code not in conditions]
    if len({gates.situation(row, ctx) for row in selected}) == 1 and selected and gates.situation(selected[0], ctx)[0]:
        carried.append("SITUATION_AS_PRINTED")
    caveats = conditions + sorted(carried) + caveats
    # what must be read before the numbers comes first, on every page and in the export
    caveats = [code for code in caveats if code in FIRST_CAVEATS] + [code for code in caveats if code not in FIRST_CAVEATS]
    decision.update(state=state, pending_state=pending, run_ids=sorted(run["id"] for run in used),
                    selected_evidence_ids=sorted(row["id"] for row in selected), selected_source_ids=chosen,
                    age_coverage=age_coverage(selected) if selected else [],
                    reasons=reasons, caveats=caveats)
    if decision["age_coverage"] and decision["age_coverage"] != [{"from": "0", "to": None}]:
        decision["caveats"] = caveats + ["AGE_COVERAGE_PARTIAL"]
    return decision


def apply_review(decision, review):
    """REVIEW: a result of the program is selected, multiple_contextual or conditional only when the method is signed."""
    if decision["state"] not in CANDIDATE_STATES:
        return
    decision["reasons"] += review["reasons"]
    if review["state"] == "rejected":
        decision["signoff"] = review["signoff"]
    if review["state"] == "signed":
        decision["state"], decision["pending_state"], decision["signoff"] = decision["pending_state"], None, review["signoff"]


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
    review = method_review(root)
    runs = brlib.read_jsonl(root / "build" / "runs.jsonl")
    by_measure = {}
    for row in ctx["evidence"].values():
        by_measure.setdefault(row["measure_id"], []).append(row)
    decisions = []
    for line in brlib.load("scopes", data):
        rows = sorted(by_measure.get(line["measure_id"], []), key=lambda row: row["id"])
        decision = decide_scope(line, rows, ctx, rules, runs)
        apply_review(decision, review)
        decisions.append(decision)
    return decisions


def problems(decisions, data):
    """Broken rules in the decisions: schema, a candidate without a reason, a signed state without a signed method, an unknown code."""
    known = read_json(method_file(Path(data).parent, "reason-codes.json"), {})
    found = []
    for decision in decisions:
        found += [f"{decision['id']}: {message}" for message in brlib.errors(decision, "decision")]
        if decision["state"] in SIGNED_STATES and not decision["signoff"]:
            found.append(f"{decision['id']}: state {decision['state']} without a signed method")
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
