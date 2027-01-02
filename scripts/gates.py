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
gives points. A remark of the second reading (data/audits/) can stop a row in
PROVENANCE and can never make one pass.

`ctx` is a dictionary with the keys `measures`, `sources`, `artifacts`,
`cohorts` (each a dictionary by id). It may also hold `audits` (the remarks of
the second reading, by evidence id and revision), `evidence` (current rows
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
VERIFIED = ("machine_verified",)
# reasons that a row carries itself and that PROVENANCE repeats
PROVENANCE_ROW_REASONS = ("LOCATOR_TO_BE_WRITTEN", "SCANNED_PAGE_ONE_READER", "BOUND_DERIVED_FROM_QUOTATION")
# LOINC system, as a measure gives it, to the words that a cohort uses
SPECIMEN_WORDS = {"ser": "serum", "plas": "plasma", "bld": "whole blood", "urine": "urine"}
DAYS = {"years": D("365.25"), "completed_years": D("365.25"), "months": D("30.4375"), "weeks": D("7"), "days": D("1")}
_SEVERITY = {"fail": 0, "unknown": 1, "pass": 2}
GUIDELINE_KINDS = ("decision_limit", "therapeutic_target")
# DECISIONS D-30: an age that the document prints as a word, without a number
AGE_WORDS = ("adults", "children", "older_persons")
# DECISIONS D-36: purposes that never answer a general question; they are shown beside it
BESIDE_PURPOSES = ("syndrome_criterion", "laboratory_flag", "referral")
# DECISIONS D-33: what makes several situations of one answer, and what a goal is stated for
SITUATION_TYPES = ("fasting", "method")
GROUP_TYPES = ("risk_group", "condition", "medicine", "supplement", "state")
# DECISIONS D-32: gates whose unknown makes an answer conditional; a fail, or an unknown of another gate, stops it
CONDITION_GATES = ("IDENTITY", "SCOPE", "TRANSFER", "PARTITION")
# DECISIONS D-31: a summary, or a copy on another site, and the caveat it carries when it answers
SECONDARY = {"summary_of": "SECONDARY_DOCUMENT", "copy_of": "COPY_NOT_COMPARED"}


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
    """The tables of scripts/units.py, read as text.

    The file is not imported: it can fetch from the network, and a build
    module must not load a network module.
    """
    path = Path(path) if path else ROOT / "scripts" / "units.py"
    found = {"SAME_UNIT": [], "SECOND_SCALE": {}}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("COMMON", "SCALE", "WORDS", "SAME_UNIT", "SECOND_SCALE"):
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


def _spelling(unit):
    """A unit without the differences that are only spelling: spaces, the case of letters, the two micro signs."""
    return unit.replace(" ", "").replace("μ", "µ").lower()


def same_unit(first, second, measure, table):
    """True when the two names write the same unit for this measure: equal, or listed together in units.py (DECISIONS D-34)."""
    if _spelling(first) == _spelling(second):
        return True
    for entry in (table or {}).get("SAME_UNIT", []):
        holds = entry["for"].get("measure") == measure["id"] or entry["for"].get("property") == measure.get("property")
        names = {_spelling(name) for name in entry["names"]}
        if holds and _spelling(first) in names and _spelling(second) in names:
            return True
    return False


def convert(value, unit, target, measure, ctx):
    """The value in another unit as a Decimal, or None when no stored factor leads there.

    Three ways only: another name of the same unit; a power of ten between two masses or two amounts; grams and
    moles with the molar mass stored for the substance of the measure. Nothing is rounded here.
    """
    table = ctx.get("units")
    if same_unit(unit, target, measure, table):
        return D(value)
    if not table:
        return None
    have, want = _unit_parts(unit, table), _unit_parts(target, table)
    if not have or not want:
        return None
    number = D(value) * D(10) ** (have[0] - want[0])
    if have[1] == want[1]:
        return number
    substance = table["COMMON"].get(measure["id"], (None, None))[1]
    mass = ctx.get("masses", {}).get(substance)
    if not mass:
        return None
    return number * D(mass["molar_mass"]) if have[1] == "mol" else number / D(mass["molar_mass"])


def unit_known(unit, measure, ctx):
    """True when the unit can be compared with the unit of the measure, or is its second scale."""
    table = ctx.get("units") or {}
    if unit == measure.get("ucum") or table.get("SECOND_SCALE", {}).get(measure["id"], {}).get("unit") == unit:
        return True
    return convert("1", unit, measure["unit"], measure, ctx) is not None


def _specimen_word(part, words):
    """The known word that a stated specimen ends with ("EDTA whole blood" is whole blood); else the text itself."""
    text = part.strip().lower()
    return next((word for word in sorted(words, key=len, reverse=True) if text.endswith(word)), text)


def _specimen(measure, cohort, ctx):
    if cohort is None or measure["specimen"] == "unknown" or cohort["specimen"] == "not_reported":
        return [("unknown", "SPECIMEN_UNKNOWN")]
    words = set(SPECIMEN_WORDS.values())
    names = ctx.get("specimen_names", {}).get(measure["id"], {})
    cohort = {**cohort, "specimen": names.get(cohort["specimen"].strip().lower(), cohort["specimen"])}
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
    if evidence["purpose"] is None and evidence["status"] in VERIFIED:
        # DECISIONS D-36: the number was found, and nobody read what the document uses it for
        return _answer([("unknown", "PURPOSE_TO_BE_READ")])
    if "RANGE_OF_A_LIMIT" in evidence["reasons"]:
        # the two numbers are the range in which the source puts one limit, not a band of values: no kind here holds that shape
        return _answer([("unknown", "RANGE_OF_A_LIMIT")])
    if evidence["kind"] != scope["kind"]:
        return _answer([("fail", "KIND_OTHER")])
    if evidence["kind"] == "critical_limit" and evidence["purpose"] != "urgent_action":
        # DECISIONS D-39: a critical limit is only one that asks for urgent action
        return _answer([("fail", "CRITICAL_ONLY_IF_URGENT")])
    return _answer([])


def gate_identity(evidence, ctx):
    measure = ctx["measures"][evidence["measure_id"]]
    found = []
    if not unit_known(evidence["unit"], measure, ctx):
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
    if not specimen_not_stated_by_guideline(evidence, ctx):
        found += _specimen(measure, ctx["cohorts"].get(evidence["cohort_id"]), ctx)
    return _answer(found)


def specimen_not_stated_by_guideline(evidence, ctx):
    """DECISIONS D-27: a limit of a guideline names the test, not the tube. True when that is the case of this row.

    The measure must name its specimen and must not be one for which the limit differs between materials
    (`specimen_must_be_stated` of the rules: glucose). A reference interval is never read this way.
    """
    measure = ctx["measures"][evidence["measure_id"]]
    cohort = ctx["cohorts"].get(evidence["cohort_id"])
    return (evidence["kind"] in GUIDELINE_KINDS and ctx["sources"][evidence["source_id"]]["type"] == "guideline"
            and (cohort is None or cohort["specimen"] == "not_reported") and measure["specimen"] != "unknown"
            and measure["id"] not in ctx.get("specimen_must_be_stated", ()))


def caveats(evidence, ctx):
    """What a decision that uses this row must say beside it. A caveat does not stop a row."""
    found = []
    if evidence["sex"] == "all" and "SEX_NOT_SPLIT_BY_SOURCE" in evidence["reasons"] and evidence["kind"] != "reference_interval":
        found.append("SEX_NOT_SPLIT_BY_SOURCE")
    if specimen_not_stated_by_guideline(evidence, ctx):
        found.append("SPECIMEN_NOT_STATED_BY_GUIDELINE")
    if evidence["age"]["state"] == "adults":
        found.append("AGE_ADULTS_AS_PRINTED")
    if any(item["negated"] and item["type"] == "pregnancy" for item in evidence["context"]):
        found.append("NOT_PREGNANT_AS_PRINTED")
    if secondary(evidence, ctx)[0]:
        found.append(secondary(evidence, ctx)[0])
    if evidence["kind"] == "reference_interval" and evidence["measure_id"] in ctx.get("not_a_goal", ()):
        found.append("REFERENCE_INTERVAL_NOT_A_GOAL")
    source = ctx["sources"][evidence["source_id"]]
    if "EU" not in (source["jurisdiction"] or [source["issuer_region"]]) and covers("EU", source["jurisdiction"], ctx.get("europe", ())):
        found.append("SOME_COUNTRIES_OF_EUROPE")
    return found


def secondary(evidence, ctx):
    """DECISIONS D-31: (caveat of a summary or a copy, or None; True when its original was reached and must be read instead).

    The original is reached when the data hold a file of it. A relation that names the source itself means that the
    original has no record here.
    """
    source = ctx["sources"][evidence["source_id"]]
    for relation in source["relations"]:
        if relation["type"] in SECONDARY:
            reached = relation["target"] != source["id"] and any(a["source_id"] == relation["target"] for a in ctx["artifacts"].values())
            return SECONDARY[relation["type"]], reached
    return None, False


def audit_finding(audit):
    """What a remark of the second reading does to its row. It can only stop: nothing here gives a pass.

    An open remark stops the row until the document is read again. A confirmed error stops it until a new
    revision. A dismissed remark lets the row be, when it names the place that was read again and says why.
    """
    if audit["status"] == "confirmed_error":
        return [("fail", "AUDIT_ERROR_CONFIRMED")]
    if audit["status"] == "open" or (audit["status"] == "dismissed" and not (audit["place"] and audit["reason"])):
        return [("unknown", "AUDIT_REMARK_OPEN")]
    return []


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
    if secondary(evidence, ctx)[1]:
        found.append(("unknown", "ORIGINAL_TO_BE_READ"))
    for audit in ctx.get("audits", {}).get((evidence["id"], evidence["revision"]), ()):
        found += audit_finding(audit)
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
    elif evidence["sex"] != "all" or (evidence["kind"] == "reference_interval" and "SEX_NOT_SPLIT_BY_SOURCE" in evidence["reasons"]):
        # DECISIONS D-26: "adults" means women and men, except for a reference interval, whose people must be stated
        found.append(("unknown", "SEX_NOT_REPORTED"))
    age = evidence["age"]
    if age["state"] in ("children", "older_persons"):
        # DECISIONS D-30: only "adults" answers the general question; the other words are a group of their own
        found.append(("fail", "AGE_GROUP_OTHER"))
    elif age["state"] not in ("stated", "all", "adults"):
        found.append(("unknown", "AGE_NOT_REPORTED"))
    elif (age["from"] is not None and age["from_included"] is None) or (age["to"] is not None and age["to_included"] is None):
        found.append(("unknown", "AGE_BOUND_INCLUSION_UNKNOWN"))
    unknown_bound = (evidence["low"] is not None and evidence["low_included"] is None) or (evidence["high"] is not None and evidence["high_included"] is None)
    if unknown_bound or "BOUND_INCLUSION_UNKNOWN" in evidence["reasons"]:
        found.append(("unknown", "BOUND_INCLUSION_UNKNOWN"))
    if not context_fits(evidence, scope):
        found.append(("fail", "CONTEXT_OTHER"))
    if scope["context"] == "general":
        # DECISIONS D-36: a sign of a syndrome, a flag of the laboratory and a limit for referral never answer the general question
        if evidence["purpose"] in BESIDE_PURPOSES:
            found.append(("fail", "PURPOSE_NOT_GENERAL"))
        # a goal is always for somebody (DECISIONS D-33): its disease or group makes it an answer by situation, not another question
        if scope["kind"] != "therapeutic_target" and any(note["type"] == "only_for" and note["of"] in ("disease", "syndrome") for note in evidence["use_notes"]):
            found.append(("fail", "ONLY_FOR_A_DISEASE"))
    return _answer(found)


def context_fits(evidence, scope):
    """DECISIONS D-33: does what the source attaches to the value belong to the question?

    For the general question: "not pregnant" is part of it; fasting or not, and the analyser, are situations of one
    answer; and a goal exists for somebody, so the group, disease or medicine of a therapeutic target is part of it.
    Any other condition makes the value one for another question.
    """
    if scope["context"] != "general":
        return any(item["code"] == scope["context"] and not item["negated"] for item in evidence["context"])
    for item in evidence["context"]:
        if item["negated"]:
            # not pregnant is part of the general question; not fasting is a situation of it
            if item["type"] not in ("pregnancy", "fasting"):
                return False
        elif item["type"] not in SITUATION_TYPES and not (scope["kind"] == "therapeutic_target" and item["type"] in GROUP_TYPES):
            return False
    return True


def situation(evidence, ctx):
    """In which situation the source prints the value: what it attaches to it, and the material measured."""
    cohort = ctx["cohorts"].get(evidence["cohort_id"])
    attached = [(item["type"], item["code"], item["negated"]) for item in evidence["context"] if not (item["negated"] and item["type"] == "pregnancy")]
    # DECISIONS D-36: a value that holds only for a risk group is an answer by situation; so is a goal for a disease (D-33)
    attached += [("only_for", _spelling(note["words"]), False) for note in evidence["use_notes"]
                 if note["type"] == "only_for" and note["of"] in ("risk_group", "disease", "syndrome")]
    return (tuple(sorted(attached)), _spelling(cohort["specimen"]) if cohort else None)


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
        # all ages; a printed word has no numbers, so it is compared as if it could hold any age
        return (None, True, None, True)
    start, end = years(age["from"], age["unit"]), years(age["to"], age["unit"])
    if age["unit"] == "completed_years" and end is not None and age["to_included"] is not False:
        # DECISIONS D-39: "12 to 14" in completed years holds until the 15th birthday
        return (start, age["from_included"] is not False, end + 1, False)
    return (start, age["from_included"] is not False, end, age["to_included"] is not False)


def _wholly_before(end, end_included, start, start_included):
    if end is None or start is None:
        return False
    return end < start or (end == start and not (end_included and start_included))


def bands_overlap(a, b):
    return not _wholly_before(a[2], a[3], b[0], b[1]) and not _wholly_before(b[2], b[3], a[0], a[1])


def _statement(evidence, ctx):
    """Rows that differ here are different statements, not two bands for one person."""
    stage = evidence["stage"]
    return (evidence["unit"], (stage["name"], stage["order"]) if stage else None, evidence["endpoint"], situation(evidence, ctx))


def sexes_meet(first, second):
    """False only when one row is for women and the other for men."""
    return {first["sex"], second["sex"]} != {"female", "male"}


def partition(rows_of_one_source, scope, ctx):
    """PARTITION for the set of one source in a scope: (answer, reasons)."""
    rows = sorted(rows_of_one_source, key=lambda row: row["id"])
    found = []
    if len({row["source_id"] for row in rows}) > 1:
        found.append(("fail", "STRATA_FROM_SEVERAL_SOURCES"))
    for i, first in enumerate(rows):
        for second in rows[i + 1:]:
            if _statement(first, ctx) == _statement(second, ctx) and sexes_meet(first, second) and bands_overlap(band(first), band(second)):
                found.append(("fail", "STRATA_OVERLAP"))
    if any(row["derivation"]["type"] not in ("source_assertion", "unit_conversion") for row in rows):
        found.append(("unknown", "PARTITION_NOT_DESCRIBED"))
    return _answer(found)


def context(data=None):
    """The dictionaries that the gates read, from the data folder, and two lists of the rules."""
    countries = ROOT / "method" / "search" / "countries.json"
    rules = Path(data).resolve().parent / "method" / "rules-v2.json" if data else ROOT / "method" / "rules-v2.json"
    rules = rules if rules.exists() else ROOT / "method" / "rules-v2.json"
    audits = {}
    for audit in load("audits", data):
        audits.setdefault((audit["evidence_id"], audit["revision"]), []).append(audit)
    return {
        "measures": index(load("measures", data)),
        "sources": index(load("sources", data)),
        "artifacts": index(load("artifacts", data)),
        "cohorts": index(load("cohorts", data)),
        "evidence": index(current(load("evidence", data))),
        "audits": audits,
        "units": units_table(),
        "masses": json.loads((ROOT / "measures" / "molar-masses.json").read_text(encoding="utf-8")),
        "europe": tuple(sorted(json.loads(countries.read_text(encoding="utf-8")))),
        "specimen_must_be_stated": tuple(json.loads(rules.read_text(encoding="utf-8")).get("specimen_must_be_stated", ())),
        "specimen_names": json.loads(rules.read_text(encoding="utf-8")).get("specimen_names", {}),
        "not_a_goal": tuple(json.loads(rules.read_text(encoding="utf-8")).get("reference_interval_is_not_a_goal", ())),
    }
