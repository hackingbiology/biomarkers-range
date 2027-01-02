#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The gates of method/rules-v2.json, answered from fields of the data.

A gate is a question with four answers: pass, fail, unknown, not_applicable.
`evaluate` answers KIND, IDENTITY, PROVENANCE, CURRENT, SCOPE and TRANSFER for
one evidence row in one scope. `partition` answers PARTITION for the rows of
one source. No gate reads `ai_review` or `population_descriptors`, and no gate
gives points.

`ctx` is a dictionary with the keys `measures`, `sources`, `artifacts`,
`cohorts` (each a dictionary by id). It may also hold `evidence` (current rows
by id, to find the parent of a converted row), `units` (the table of
`scripts/units.py`) and `europe` (the country codes that count for the region
EU). `context()` builds all of them.
"""

import ast
import json
import re
from pathlib import Path

from brlib import ROOT, D, current, index, load

ROW_GATES = ("KIND", "IDENTITY", "PROVENANCE", "CURRENT", "SCOPE", "TRANSFER")
GATES = ROW_GATES + ("PARTITION",)
# the gates that a set must pass to be eligible (decision table of the rules)
MUST_PASS = ("KIND", "IDENTITY", "PROVENANCE", "SCOPE", "TRANSFER", "PARTITION")
KIND_SHORT = {
    "reference_interval": "ri",
    "decision_limit": "dl",
    "therapeutic_target": "tt",
    "critical_limit": "cl",
}
REGIONS = ("WORLD", "EU", "US", "CN")
TRANSFER_TYPES = ("national_standard", "harmonised_multicentre_study", "guideline")
VERIFIED = ("machine_verified", "human_reviewed")
# reasons that a row carries itself and that PROVENANCE repeats
PROVENANCE_ROW_REASONS = ("LOCATOR_TO_BE_WRITTEN", "SCANNED_PAGE_ONE_READER", "BOUND_DERIVED_FROM_QUOTATION")
# LOINC system, as a measure gives it, to the words that a cohort uses
SPECIMEN_WORDS = {"ser": "serum", "plas": "plasma", "bld": "whole blood", "urine": "urine"}
DAYS = {"years": D("365.25"), "months": D("30.4375"), "weeks": D("7"), "days": D("1")}
_SEVERITY = {"fail": 0, "unknown": 1, "pass": 2}


def _answer(found):
    """The answer of a gate from its findings: a fail wins over an unknown."""
    answer = "pass"
    reasons = []
    for result, code in found:
        if _SEVERITY[result] < _SEVERITY[answer]:
            answer = result
        if code not in reasons:
            reasons.append(code)
    return answer, reasons


def units_table(path=None):
    """The tables COMMON, SCALE and WORDS of scripts/units.py, read as text.

    The file is not imported: it can fetch from the network, and a build
    module must not load a network module.
    """
    path = Path(path) if path else ROOT / "scripts" / "units.py"
    found = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("COMMON", "SCALE", "WORDS"):
                found[node.targets[0].id] = ast.literal_eval(node.value)
    return found


def _unit_parts(unit, table):
    """Power of ten to the litre, and g or mol; None when it is no plain concentration."""
    text = unit.lower()
    for word, short in table["WORDS"]:
        text = text.replace(word, short)
    found = re.fullmatch(r"([munp]?)(g|mol)/([dm]?)l", text.strip().replace(" ", ""))
    if not found:
        return None
    return (table["SCALE"][found[1]] - {"": 0, "d": -1, "m": -3}[found[3]], found[2])


def unit_known(unit, measure, table):
    """True when the unit is the unit of the measure, or units.py can convert it."""
    if unit in (measure["unit"], measure.get("ucum")):
        return True
    if not table or measure["id"] not in table["COMMON"]:
        return False
    target, substance = table["COMMON"][measure["id"]]
    have, want = _unit_parts(unit, table), _unit_parts(target, table)
    if not have or not want:
        return False
    return have[1] == want[1] or substance is not None


def _specimen_word(part, words):
    """The known word that a stated specimen ends with ("EDTA whole blood" is whole blood); else the text itself."""
    text = part.strip().lower()
    return next((word for word in sorted(words, key=len, reverse=True) if text.endswith(word)), text)


def _specimen(measure, cohort):
    if cohort is None or measure["specimen"] == "unknown" or cohort["specimen"] == "not_reported":
        return [("unknown", "SPECIMEN_UNKNOWN")]
    words = set(SPECIMEN_WORDS.values())
    parts = [part.strip().lower() for part in measure["specimen"].split("/")]
    allowed = {part if part in words else SPECIMEN_WORDS.get(part) for part in parts}
    stated = {_specimen_word(part, words) for part in re.split(r"/|,| or | and ", re.sub(r"\(.*?\)", "", cohort["specimen"]))}
    if cohort["specimen"].strip().lower() == measure["specimen"].strip().lower() or (None not in allowed and stated <= allowed):
        return []
    if None in allowed or not stated <= words or stated & allowed:
        # a code or a word we do not know, or several materials of which only some fit
        return [("unknown", "SPECIMEN_UNKNOWN")]
    return [("fail", "SPECIMEN_DIFFERS")]


def gate_kind(evidence, scope):
    if "KIND_TO_BE_READ" in evidence["reasons"] or not evidence["kind_source_label"].strip():
        return _answer([("unknown", "KIND_TO_BE_READ")])
    if evidence["kind"] != scope["kind"]:
        return _answer([("fail", "KIND_OTHER")])
    return _answer([])


def gate_identity(evidence, ctx):
    measure = ctx["measures"][evidence["measure_id"]]
    found = []
    if not unit_known(evidence["unit"], measure, ctx.get("units")):
        found.append(("fail", "UNIT_NOT_COMPARABLE"))
    derivation = evidence["derivation"]
    if derivation["type"] == "unit_conversion" and not (derivation["factor"] and derivation["factor_source"]):
        found.append(("fail", "UNIT_NOT_COMPARABLE"))
    for parent_id in derivation["parents"]:
        parent = ctx.get("evidence", {}).get(parent_id)
        if parent is None:
            found.append(("fail", "UNIT_NOT_COMPARABLE"))
        elif parent["measure_id"] in measure["never_convert_to"]:
            found.append(("fail", "FORBIDDEN_CONVERSION"))
    found += _specimen(measure, ctx["cohorts"].get(evidence["cohort_id"]))
    return _answer(found)


def gate_provenance(evidence, ctx):
    source = ctx["sources"][evidence["source_id"]]
    artifact = ctx["artifacts"].get(evidence["artifact_id"])
    locator, verification, status = evidence["locator"], evidence["verification"], evidence["status"]
    found = []
    if source["type"] == "commercial_list":
        found.append(("fail", "SOURCE_NOT_ACCOUNTABLE"))
    if status == "contested":
        found.append(("fail", "EVIDENCE_CONTESTED"))
    elif status == "withdrawn":
        found.append(("fail", "EVIDENCE_WITHDRAWN"))
    elif status in VERIFIED:
        if locator is None or verification is None:
            found.append(("fail", "NUMBER_NOT_AT_LOCATOR"))
        elif artifact is None or verification["artifact_sha256"] != artifact["sha256"]:
            found.append(("fail", "ARTIFACT_CHANGED"))
    else:
        own = [code for code in PROVENANCE_ROW_REASONS if code in evidence["reasons"]]
        if evidence["through"] != "own" and artifact is None:
            own.append("ORIGINAL_NOT_READ")
        elif locator is None and "LOCATOR_TO_BE_WRITTEN" not in own:
            own.append("LOCATOR_TO_BE_WRITTEN")
        found += [("unknown", code) for code in own or ["NOT_YET_VERIFIED"]]
    if locator and locator["type"] == "scanned_page" and not (verification and verification["method"] == "two_readers"):
        found.append(("unknown", "SCANNED_PAGE_ONE_READER"))
    if evidence["derivation"]["type"] == "read_from_quotation":
        found.append(("unknown", "BOUND_DERIVED_FROM_QUOTATION"))
    return _answer(found)


def gate_current(evidence, ctx):
    status = ctx["sources"][evidence["source_id"]]["status"]
    if status == "in_force":
        return _answer([])
    return _answer([{"superseded": ("fail", "SOURCE_SUPERSEDED"), "retracted": ("fail", "SOURCE_RETRACTED")}.get(status, ("unknown", "CURRENTNESS_UNKNOWN"))])


def gate_scope(evidence, scope):
    found = []
    if evidence["sex"] in ("female", "male"):
        if evidence["sex"] != scope["sex"]:
            found.append(("fail", "SEX_OTHER"))
    elif evidence["sex"] != "all":
        found.append(("unknown", "SEX_NOT_REPORTED"))
    age = evidence["age"]
    if age["state"] not in ("stated", "all"):
        found.append(("unknown", "AGE_NOT_REPORTED"))
    elif (age["from"] is not None and age["from_included"] is None) or (age["to"] is not None and age["to_included"] is None):
        found.append(("unknown", "AGE_BOUND_INCLUSION_UNKNOWN"))
    unknown_bound = (evidence["low"] is not None and evidence["low_included"] is None) or (evidence["high"] is not None and evidence["high_included"] is None)
    if unknown_bound or "BOUND_INCLUSION_UNKNOWN" in evidence["reasons"]:
        found.append(("unknown", "BOUND_INCLUSION_UNKNOWN"))
    if scope["context"] == "general":
        if evidence["context"]:
            found.append(("fail", "CONTEXT_OTHER"))
    elif not any(item["code"] == scope["context"] and not item["negated"] for item in evidence["context"]):
        found.append(("fail", "CONTEXT_OTHER"))
    return _answer(found)


def covers(region, codes, europe):
    """True when the list of places holds the region. Two or more European countries count for EU; one does not."""
    if region in codes:
        return True
    return region == "EU" and len({code for code in codes if code in europe}) >= 2


def gate_transfer(evidence, scope, ctx):
    source = ctx["sources"][evidence["source_id"]]
    found = []
    if source["type"] == "population_survey":
        found.append(("fail", "SURVEY_NOT_REFERENCE_POPULATION"))
    elif source["type"] not in TRANSFER_TYPES:
        found.append(("fail", "LOCAL_LABORATORY_VALUE"))
    places = source["jurisdiction"] or [source["issuer_region"]]
    if not covers(scope["region"], places, ctx.get("europe", ())):
        found.append(("fail", "REGION_NOT_COVERED"))
    if scope["kind"] == "reference_interval" and "TRANSFER_STATED_BY_SOURCE" not in evidence["reasons"]:
        cohort = ctx["cohorts"].get(evidence["cohort_id"])
        if cohort is None or not cohort["assay"]["traceable_to"]:
            found.append(("unknown", "TRACEABILITY_NOT_REPORTED"))
    return _answer(found)


def evaluate(evidence, scope, ctx):
    """The answers of the six row gates, and the reason codes in the order of the gates."""
    gates = {}
    reasons = []
    answers = {
        "KIND": gate_kind(evidence, scope),
        "IDENTITY": gate_identity(evidence, ctx),
        "PROVENANCE": gate_provenance(evidence, ctx),
        "CURRENT": gate_current(evidence, ctx),
        "SCOPE": gate_scope(evidence, scope),
    }
    # a row of another kind is not asked whether it transfers to the scope
    answers["TRANSFER"] = gate_transfer(evidence, scope, ctx) if answers["KIND"][0] == "pass" else ("not_applicable", [])
    for gate in ROW_GATES:
        gates[gate] = answers[gate][0]
        reasons += [code for code in answers[gate][1] if code not in reasons]
    return gates, reasons


def years(value, unit):
    """An age as a decimal number of years; None stays None."""
    if value is None:
        return None
    return D(value) if unit == "years" else D(value) * DAYS[unit] / DAYS["years"]


def band(evidence):
    """(from, from included, to, to included) in years. None means no limit on that side."""
    age = evidence["age"]
    if age["state"] != "stated":
        return (None, True, None, True)
    return (years(age["from"], age["unit"]), age["from_included"] is not False, years(age["to"], age["unit"]), age["to_included"] is not False)


def _wholly_before(end, end_included, start, start_included):
    if end is None or start is None:
        return False
    return end < start or (end == start and not (end_included and start_included))


def bands_overlap(a, b):
    return not _wholly_before(a[2], a[3], b[0], b[1]) and not _wholly_before(b[2], b[3], a[0], a[1])


def _statement(evidence):
    """Rows that differ here are different statements, not two bands for one person."""
    stage = evidence["stage"]
    return (evidence["unit"], (stage["name"], stage["order"]) if stage else None, evidence["endpoint"])


def partition(rows_of_one_source, scope, ctx):
    """PARTITION for the set of one source in a scope: (answer, reasons)."""
    rows = sorted(rows_of_one_source, key=lambda row: row["id"])
    found = []
    if len({row["source_id"] for row in rows}) > 1:
        found.append(("fail", "STRATA_FROM_SEVERAL_SOURCES"))
    for i, first in enumerate(rows):
        for second in rows[i + 1:]:
            if _statement(first) == _statement(second) and bands_overlap(band(first), band(second)):
                found.append(("fail", "STRATA_OVERLAP"))
    if any(row["derivation"]["type"] not in ("source_assertion", "unit_conversion") for row in rows):
        found.append(("unknown", "PARTITION_NOT_DESCRIBED"))
    return _answer(found)


def context(data=None):
    """The dictionaries that the gates read, from the data folder."""
    countries = ROOT / "method" / "search" / "countries.json"
    return {
        "measures": index(load("measures", data)),
        "sources": index(load("sources", data)),
        "artifacts": index(load("artifacts", data)),
        "cohorts": index(load("cohorts", data)),
        "evidence": index(current(load("evidence", data))),
        "units": units_table(),
        "europe": tuple(sorted(json.loads(countries.read_text(encoding="utf-8")))),
    }
