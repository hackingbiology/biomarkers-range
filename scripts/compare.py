#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Runs the published methods on the verified reference intervals (package D).

    python3 scripts/compare.py            writes build/runs.jsonl
    python3 scripts/compare.py --check    writes nothing; exit 1 when the file
                                          is old or a rule is broken

A pair is two current reference intervals of one measure, verified by a program
or reviewed by a person, with the same sex, the same unit, ages that overlap,
and sources of two independence clusters. Each method of
method/partition/registry.json that compares a pair gives at least one run for
every pair, also when the answer is `not_applicable`. The bias ratio runs where
one source gives the interval of women, of men and of both together.

A run is shown; it decides nothing (no method is approved). When an assumption
of the method is not verified for the data, the run is `not_applicable`: the
statistic stays, the verdict does not.

Pairs and runs are sorted. No random number, no clock, no network.
"""

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import brlib
import methods

REGISTRY = brlib.ROOT / "method" / "partition" / "registry.json"
OUT = brlib.ROOT / "build" / "runs.jsonl"
SCHEMA = "statistical_run"
VERIFIED = ("machine_verified", "human_reviewed")
SEXES = ("female", "male", "all")
NOT_VERIFIED = "ASSUMPTION_NOT_VERIFIED"
METHOD_KEYS = ("id", "version", "title", "doi", "estimand", "applies_to", "needs", "assumptions",
               "thresholds", "examples", "reproduced", "approved")


def read_registry(path=REGISTRY):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def registry_problems(registry):
    """What breaks the rules of the registry (FR-20, FR-22); empty when none."""
    found = []
    for method in registry:
        name = method.get("id", "?")
        found += [f"{name}: {key} is missing" for key in METHOD_KEYS if key not in method]
        if method.get("approved") is not False:
            found.append(f"{name}: approved must be false, no method is approved (FR-22)")
        for item in method.get("thresholds", []) + method.get("examples", []):
            found += [f"{name}: a threshold or an example has no {key}"
                      for key in ("where", "read_by_us", "source_doi") if key not in item]
        read = [e for e in method.get("examples", []) if e.get("read_by_us") is True]
        if method.get("reproduced") is True and not read:
            found.append(f"{name}: reproduced without an example that we read")
        if method.get("reproduced") is not True and not method.get("not_reproduced_reason"):
            found.append(f"{name}: not reproduced and no written reason")
        if method.get("thresholds") and name in methods.THRESHOLDS:
            stored = {t["name"]: t["value"] for t in method["thresholds"] if "name" in t and "value" in t}
            if stored != methods.THRESHOLDS[name]:
                found.append(f"{name}: the thresholds of the registry and of scripts/methods.py differ")
    ids = [method.get("id") for method in registry]
    found += [f"{name}: listed twice" for name in sorted({i for i in ids if ids.count(i) > 1})]
    return found


def eligible(evidence):
    """Current reference intervals that a program verified or a person reviewed."""
    return [row for row in brlib.current(evidence)
            if row["kind"] == "reference_interval" and row["status"] in VERIFIED and row["sex"] in SEXES]


def _age_bounds(age):
    """(from, from_included, to, to_included) with None for an open end; None when the age is not usable."""
    if age["state"] == "all":
        return None, True, None, True
    if age["state"] != "stated":
        return None
    try:
        start = None if age["from"] is None else Decimal(age["from"])
        end = None if age["to"] is None else Decimal(age["to"])
    except InvalidOperation:
        return None
    return start, age["from_included"] is True, end, age["to_included"] is True


def ages_overlap(a, b):
    """True when one age fits both bands. A band that is not reported overlaps nothing;
    two stated bands in different units are not compared; a shared end counts only
    when both sources say it is included."""
    first, second = _age_bounds(a), _age_bounds(b)
    if first is None or second is None:
        return False
    if a["state"] == "stated" and b["state"] == "stated" and a["unit"] != b["unit"]:
        return False
    for low, high in ((first, second), (second, first)):
        end, end_in, start, start_in = low[2], low[3], high[0], high[1]
        if end is not None and start is not None and (end < start or (end == start and not (end_in and start_in))):
            return False
    return True


def pairs(rows, clusters):
    """Sorted pairs (a, b), a before b by id, of two independence clusters."""
    rows = sorted(rows, key=lambda r: r["id"])
    found = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            same = all(a[key] == b[key] for key in ("measure_id", "sex", "unit"))
            if same and clusters[a["source_id"]] != clusters[b["source_id"]] and ages_overlap(a["age"], b["age"]):
                found.append((a, b))
    return found


def sex_triples(rows):
    """(female, male, all) of one source, cohort, measure, unit and age band."""
    groups = {}
    for row in rows:
        key = (row["measure_id"], row["source_id"], row["cohort_id"] or "", row["unit"],
               json.dumps(row["age"], sort_keys=True))
        groups.setdefault(key, {}).setdefault(row["sex"], []).append(row)
    found = []
    for key in sorted(groups):
        by_sex = groups[key]
        if all(len(by_sex.get(sex, [])) == 1 for sex in SEXES):
            found.append(tuple(by_sex[sex][0] for sex in SEXES))
    return found


def _assumptions(method, rows):
    """The assumptions of the registry; only what the data state is verified."""
    central = all(methods.is_central_95(row) for row in rows)
    return [{"code": code, "verified": central if code == "CENTRAL_95_INTERVAL" else False}
            for code in method["assumptions"]]


def _settle(result, assumptions):
    """Without every assumption verified the method is not applied: the statistic stays, the verdict goes."""
    if result["status"] != "completed" or all(a["verified"] for a in assumptions):
        return result
    limits = {side: None if result[side] is None else {**result[side], "verdict": "not_applicable"}
              for side in ("lower", "upper")}
    return {"status": "not_applicable", "reasons": result["reasons"] + [NOT_VERIFIED], **limits}


def _run(method, code_sha256, config, inputs, result, rows):
    assumptions = _assumptions(method, rows)
    result = _settle(result, assumptions)
    slug = ".".join(f"{key}-{config[key]}" for key in sorted(config))
    names = ".".join(f"{row['id']}@{row['revision']}" for row, _ in inputs)
    return {
        "id": ".".join(part for part in ("run", method["id"], slug, names) if part),
        "method_id": method["id"],
        "method_version": method["version"],
        "code_sha256": code_sha256,
        "inputs": [{"evidence_id": row["id"], "revision": row["revision"], "role": role} for row, role in inputs],
        "assumptions": assumptions,
        "config": config,
        "status": result["status"],
        "reasons": result["reasons"],
        "lower": result["lower"],
        "upper": result["upper"],
    }


def _lahti(a, b):
    return [({"scale": scale}, methods.lahti_distance(a, b, scale)) for scale in ("identity", "log")]


def _haeckel(a, b):
    return [({"reference": "a"}, methods.haeckel_equivalence(a, b)),
            ({"reference": "b"}, methods.haeckel_equivalence(b, a))]


def _sdr_limit(a, _b):
    """No field of an evidence row holds the standard error of a limit."""
    return [({}, methods.sdr_limit(None, a["low"], a["high"]))]


def _sdr_anova(a, b):
    return [({}, methods.sdr_nested_anova(a, b))]


PAIR_RUNNERS = {
    "lahti-2002-distance": _lahti,
    "haeckel-2016-equivalence": _haeckel,
    "ifcc-2017-sdr-limit": _sdr_limit,
    "ifcc-2017-sdr-anova": _sdr_anova,
}
TRIPLE_METHOD = "omuse-2020-bias-ratio"


def compare(evidence, sources, registry, code_sha256):
    """Every run, sorted by id."""
    by_id = {method["id"]: method for method in registry}
    clusters = {source["id"]: source["independence_cluster"] for source in sources}
    rows = eligible(evidence)
    missing = sorted({row["source_id"] for row in rows} - set(clusters))
    if missing:
        raise SystemExit(f"compare: evidence names sources that do not exist: {', '.join(missing)}")
    runs = []
    for a, b in pairs(rows, clusters):
        for method_id, runner in PAIR_RUNNERS.items():
            for config, result in runner(a, b):
                runs.append(_run(by_id[method_id], code_sha256, config, [(a, "a"), (b, "b")], result, (a, b)))
    for female, male, both in sex_triples(rows):
        result = methods.bias_ratio(female, both, male)
        inputs = [(both, "pooled"), (female, "subgroup"), (male, "subgroup")]
        runs.append(_run(by_id[TRIPLE_METHOD], code_sha256, {"subgroups": "sex"}, inputs, result, (female, male, both)))
    return sorted(runs, key=lambda run: run["id"])


def problems(runs, registry):
    """Rules that a set of runs or the registry breaks; empty when none."""
    found = registry_problems(registry)
    known = {method["id"] for method in registry if method.get("applies_to") != "value"}
    wired = set(PAIR_RUNNERS) | {TRIPLE_METHOD}
    found += [f"{name}: in the registry and not run by compare.py" for name in sorted(known - wired)]
    found += [f"{name}: run by compare.py and not in the registry" for name in sorted(wired - known)]
    for run in runs:
        found += [f"{run['id']}: {message}" for message in brlib.errors(run, SCHEMA)]
    ids = [run["id"] for run in runs]
    found += [f"{name}: two runs with one id" for name in sorted({i for i in ids if ids.count(i) > 1})]
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", default=None, help="folder of the canonical files (default: data/)")
    parser.add_argument("--out", default=str(OUT), help="file to write (default: build/runs.jsonl)")
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 when the file is old or a rule is broken")
    args = parser.parse_args(argv)
    registry = read_registry()
    early = registry_problems(registry)
    if early:
        print("\n".join(early), file=sys.stderr)
        return 1
    runs = compare(brlib.load("evidence", args.data), brlib.load("sources", args.data), registry,
                   brlib.sha256_file(methods.__file__))
    found = problems(runs, registry)
    out = Path(args.out)
    if args.check:
        stored = out.read_text(encoding="utf-8") if out.exists() else ""
        if stored != "".join(brlib.canonical(runs, SCHEMA)):
            found.append(f"{out}: is old; run scripts/compare.py")
    if found:
        print("\n".join(found), file=sys.stderr)
        return 1
    if not args.check:
        brlib.write_jsonl(out, runs, SCHEMA)
    counts = {}
    for run in runs:
        counts[run["status"]] = counts.get(run["status"], 0) + 1
    words = ", ".join(f"{counts[status]} {status}" for status in sorted(counts)) or "none"
    print(f"compare: {len(runs)} runs ({words})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
