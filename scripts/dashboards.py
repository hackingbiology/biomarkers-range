#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Write the dashboards under dash/ from the release only: where we are, then the detail. ``--check`` for CI.

Every count on a page is a number of coverage.json and carries its place there (`data-n`). A state is always a
word; its mark and its colour stand only beside the word. No AI is called and no clock is read. A row of a
source whose terms say `not_published` is on no page.
"""

import argparse
import html
import json
import re
import sqlite3
import sys
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "scripts" / "dash.template.html"
REPO = "https://github.com/hackingbiology/biomarkers-range"
# DECISIONS D-29: the sentence of every page
SENTENCE = "Found and checked by a program in the original document. People review the method, not each value."

PAGES = (("index.html", "Where we are"), ("coverage.html", "Coverage"), ("evidence.html", "Evidence"), ("gates.html", "Gates"),
         ("sources.html", "Sources"), ("methods.html", "Methods"), ("migration.html", "Old rows"))
REGIONS = {"WORLD": "World", "EU": "Europe", "US": "United States", "CN": "China"}
KINDS = {
    "reference_interval": "Reference interval", "decision_limit": "Decision limit", "therapeutic_target": "Goal of a guideline",
    "critical_limit": "Critical limit", "population_percentiles": "Percentiles of a survey", "context_limit": "Limit in a context",
    "analytical_range": "Range of the method", "outcome_association": "Band of lowest risk in a study", "stated_optimal": "Optimal by name",
}
DECIDED = ("reference_interval", "decision_limit", "therapeutic_target", "critical_limit")
# state -> (words, class of the mark, what it means)
STATES = {
    "signed": ("Result by a program, method signed", "signed", "Found and checked by a program, with a method that a named person signed. No person reads each value."),
    "selected": ("Result by a program, method signed", "signed",
                 "The values of one source, found and checked by a program, with a method that a named person signed. No person reads each value."),
    "multiple_contextual": ("Results by context, method signed", "signed",
                            "Several sets, each for its stated context, found and checked by a program, with a method that a named person signed."),
    "machine_candidate": ("Result by a program, method not signed yet", "candidate",
                          "A program found the numbers at their place in the original document, and every rule passes. People review the method, not each value; "
                          "this version of the method is not signed by a person yet. It is not a medical judgement."),
    "conditional_candidate": ("Result with a condition", "conditional",
                              "A program found the numbers in the original document and no rule fails, but the document leaves something unsaid: for which people, which ages, "
                              "in which material, or whether the limit itself is inside. The condition is written beside the value and nothing is filled in. The method is not signed yet."),
    "conditional": ("Result with a condition, method signed", "conditional",
                    "The same: the document leaves something unsaid, which is written beside the value. Made with a method that a named person signed. It never becomes a result without a condition."),
    "conflict": ("Sources disagree", "conflict", "Independent sources that pass every rule state different values. All are shown and none is chosen."),
    "insufficient_evidence": ("No result yet", "none", "No source passes every rule for this question. The reasons say what stopped each value."),
    "not_applicable": ("Does not apply", "plain", "This kind of value has no meaning for this measure."),
    "not_evaluated": ("Not looked at yet", "plain", "The question is listed and the program has not run on it."),
    "withdrawn": ("Withdrawn", "plain", "A result that was published and no longer holds."),
}
MARKS = {
    "signed": '<circle cx="8" cy="8" r="7" fill="currentColor"/><path d="M4.5 8.3l2.4 2.4 4.6-5" fill="none" stroke="var(--paper)" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "candidate": '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M8 1.8a6.2 6.2 0 0 1 0 12.4z" fill="currentColor"/>',
    "conflict": '<path d="M8 1l7 7-7 7-7-7z" fill="currentColor"/><path d="M5.2 6.6h5.6M5.2 9.4h5.6" stroke="var(--paper)" stroke-width="1.5" stroke-linecap="round"/>',
    "conditional": '<path d="M8 1.6l6.6 12.2H1.4z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M8 6.2v3.6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><circle cx="8" cy="11.7" r=".9" fill="currentColor"/>',
    "none": '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.6"/>',
    "plain": '<path d="M3.5 8h9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
}
SEARCH = {"found": "a source was found", "not_found": "searched, nothing found", "not_reachable": "a source is known and could not be read", "not_searched": "not searched yet"}
STATUS = {
    "imported_unverified": "Not checked yet", "machine_verified": "Found again by a program",
    "contested": "Found wrong, kept and not used", "withdrawn": "Withdrawn by its source", "superseded": "Replaced by a later revision",
}
THROUGH = {"own": "Read by us in the original", "longevity-ranges": "Taken from the project longevity-ranges", "nhanes-lab-percentiles": "Taken from the project nhanes-lab-percentiles",
           "lifefrom-ri": "Taken from LifeFrom lab-reference-ranges"}
VOICES = (("official", "Official bodies"), ("research", "Research"), ("opinion", "Experts"), ("laboratory", "Laboratories"),
          ("commercial", "Commercial lists: kept, marked, never exported"))
SOURCE_TYPES = {
    "national_standard": "National standard", "harmonised_multicentre_study": "Harmonised study of several centres", "guideline": "Guideline", "primary_study": "Single study",
    "population_survey": "Population survey", "laboratory_handbook": "Handbook of one laboratory", "compiled_dataset": "Compiled dataset", "named_person": "Named person",
    "commercial_list": "Commercial list", "method_paper": "Paper on a method",
}
RIGHTS = {"open": "Open: file and quotation may be republished", "facts_and_locator": "Numbers, place and hash only", "unknown": "Terms not read yet: numbers, place and hash only",
          "not_published": "Not published"}
IN_FORCE = {"in_force": "In force", "superseded": "Replaced by a later version", "retracted": "Retracted", "unknown": "Not known whether in force"}
GATE_WORDS = {
    "KIND": "Is it the kind of value that the question asks for?",
    "IDENTITY": "Is it the same thing measured: substance, material, unit?",
    "PROVENANCE": "Did a program find the numbers at their place in the original file?",
    "CURRENT": "Is it the version of the source in force?",
    "SCOPE": "Does the source say for which sex, age and condition, and do they fit?",
    "TRANSFER": "Does the source mean its values for this region, and for which laboratory methods?",
    "PARTITION": "Is the split by age and sex the one that the source publishes, taken whole?",
}
ANSWERS = {"pass": "Yes", "fail": "No", "unknown": "Not known", "not_applicable": "Not asked"}
FATES = {"eligible": "Pass every rule for a question", "conditional": "In an answer with a condition: the document leaves something unsaid", "stopped": "Stopped by a rule", "shown_side_by_side": "Of a kind that is shown side by side, never decided",
         "not_asked": "Of a kind that is decided, with no question asked"}
# the conditions of a conditional answer, as what the document leaves unsaid
UNSAID = {"SPECIMEN_UNKNOWN": "in which material", "SEX_NOT_REPORTED": "for which sex", "AGE_NOT_REPORTED": "for which ages",
          "AGE_BOUND_INCLUSION_UNKNOWN": "whether the first or last age is inside", "BOUND_INCLUSION_UNKNOWN": "whether the limit itself is inside",
          "TRACEABILITY_NOT_REPORTED": "to which reference method the measurements are traceable", "PARTITION_NOT_DESCRIBED": "how it splits people by age and sex"}
PURPOSES = {"diagnosis": "to name a disease", "classification": "a band of a scale, not a disease by itself", "risk": "to mark a higher risk", "goal": "a goal of treatment",
            "reference": "to say where a reference population falls", "screening": "to say whom to test further",
            "syndrome_criterion": "one of the signs of a syndrome; it is shown beside the answer and is not the answer",
            "laboratory_flag": "the laboratory marks the result; it is shown beside the answer and is not the answer",
            "referral": "to send a person to a specialist; it is shown beside the answer and is not the answer",
            "urgent_action": "a value that asks for urgent action", None: "not read yet"}
USE_NOTES = {"only_for": "Only for", "not_for": "Not for", "adjust_for": "To be adjusted for", "confirm_with": "To be confirmed with", "lasting": "Only when it lasts",
             "together_with": "Read together with", "warning": "The document warns", "remark": "Our remark"}
NOT_A_GOAL = "This is where people of that group fall. It is not a goal."
SECOND_READING = {"read": "Read a second time by an independent AI: no remark is open", "remark": "Read a second time by an independent AI: a remark is open",
                  "older_revision": "Changed since the second reading: this revision is not yet read a second time", None: "Not yet read a second time"}
AGE_AS_PRINTED = {"adults": "adults (as printed, no age in numbers)", "children": "children (as printed, no age in numbers)",
                  "older_persons": "older persons (as printed, no age in numbers)"}
SECONDARY = {"summary_of": "A summary, not the original document", "copy_of": "A copy on another site, not compared with the official file"}
AUDIT_STATUS = {"open": "Open: the document was not read again yet; the value is stopped", "confirmed_error": "Mistake confirmed: the value is stopped until it is corrected",
                "dismissed": "Settled: the document was read again and the value is right", "no_finding": "Read a second time, nothing to remark"}
RUN_STATUS = {"completed": "Completed", "not_applicable": "Does not count", "indeterminate": "No clear answer", "error": "Error"}
# a few words for the first look; the full sentence is method/reason-codes.json, copied into the release
SHORT = {
    "ORIGINAL_NOT_READ": "original not read yet", "REGION_NOT_COVERED": "no source speaks for this region", "NO_EVIDENCE_OF_KIND": "no value stored",
    "NO_EVIDENCE_FOR_MEASURE": "no value stored", "LOCAL_LABORATORY_VALUE": "only local values", "SURVEY_NOT_REFERENCE_POPULATION": "only a survey",
    "SPECIMEN_UNKNOWN": "material measured not known", "TRACEABILITY_NOT_REPORTED": "laboratory method not stated", "AGE_NOT_REPORTED": "age not reported",
    "SEX_NOT_REPORTED": "sex not reported", "BOUND_INCLUSION_UNKNOWN": "limit inside or not: unknown", "LOCATOR_TO_BE_WRITTEN": "place in the file not written yet",
    "NOT_YET_VERIFIED": "not found again by a program yet", "SOURCES_DIFFER_NO_APPROVED_METHOD": "sources state different values", "SET_NOT_WHOLE": "part of the source's set does not pass",
    "KIND_TO_BE_READ": "kind of value not read yet", "SOURCE_NOT_ACCOUNTABLE": "only commercial lists", "CONTEXT_OTHER": "holds only with a condition",
    "BOUND_DERIVED_FROM_QUOTATION": "limit worked out from a quotation", "SCANNED_PAGE_ONE_READER": "scanned page, one reader", "CURRENTNESS_UNKNOWN": "not known whether in force",
    "UNIT_NOT_COMPARABLE": "unit cannot be compared", "STRATA_OVERLAP": "age bands overlap", "AGE_BOUND_INCLUSION_UNKNOWN": "first or last age inside or not: unknown",
    "SEX_NOT_SPLIT_BY_SOURCE": "the source names its people without a sex", "SPECIMEN_NOT_STATED_BY_GUIDELINE": "the guideline does not state the material measured",
    "AGE_COVERAGE_PARTIAL": "not every age is covered", "AGE_ADULTS_AS_PRINTED": "the document says adults, with no age in numbers",
    "SECONDARY_DOCUMENT": "read in a summary, the original could not be reached", "COPY_NOT_COMPARED": "read in a copy, not compared with the official file",
    "RANGE_OF_A_LIMIT": "a range of the limit, not a band of values", "ORIGINAL_TO_BE_READ": "a summary or a copy; the original must be read",
    "AGE_GROUP_OTHER": "for children or older persons, as printed",
    "NOT_PREGNANT_AS_PRINTED": "for people who are not pregnant", "SITUATION_AS_PRINTED": "printed for one situation or group, shown with the value",
    "VALUES_BY_SITUATION": "different values by situation", "SOURCES_DIFFER_BY_STEP_OR_SIGN": "sources put the exact value on different sides", "LONGER_SCALE_GIVEN": "the longer of two scales that agree", "ORIGINAL_BEFORE_SUMMARY": "the original, before a summary that says the same",
    "SOURCES_NOT_COMPARABLE": "sources cannot be set side by side",
    "PURPOSE_TO_BE_READ": "what the limit is for was not read", "PURPOSE_NOT_GENERAL": "a flag, a sign of a syndrome or a limit for referral",
    "ONLY_FOR_A_DISEASE": "only for people with a disease", "REFERENCE_INTERVAL_NOT_A_GOAL": "where healthy people fall, not a goal",
    "SOME_COUNTRIES_OF_EUROPE": "from some countries of Europe, named with the source",
    "REPEATS_ANOTHER_DOCUMENT": "repeats the limits of the document that answers", "SIGN_WORDED_OTHERWISE": "another document of the same body words the sign otherwise",
    "CRITICAL_ONLY_IF_URGENT": "not a value that asks for urgent action",
    "SEX_OTHER": "for the other sex", "SPECIMEN_DIFFERS": "measured in another material", "SOURCE_SUPERSEDED": "a later version exists",
}
JSON_COLUMNS = {
    "measure": ("loinc", "never_convert_to", "aliases"), "source": ("countries_of_collection", "jurisdiction", "relations", "rights"),
    "evidence": ("locator", "low_ci", "high_ci", "context", "use_notes", "stage", "stated_by", "derivation", "verification", "ai_review", "reasons"),
    "cohort": ("countries", "assay"), "artifact": ("extractor",), "search": ("searched", "source_ids"),
}
FILTER_SCRIPT = ("<script>document.querySelectorAll('[data-filter]').forEach(function(box){var input=box.querySelector('input'),"
                 "rows=document.querySelectorAll('#'+box.dataset.filter+' tbody tr');box.hidden=false;input.addEventListener('input',function(){"
                 "var q=input.value.toLowerCase();rows.forEach(function(r){r.hidden=q!==''&&r.textContent.toLowerCase().indexOf(q)<0})})})</script>")

esc = html.escape


# ---- reading the release


def read_table(db, table):
    cursor = db.execute(f'SELECT * FROM "{table}"')
    names = [column[0] for column in cursor.description]
    rows = []
    for values in cursor:
        row = dict(zip(names, values))
        for key in JSON_COLUMNS.get(table, ()):
            row[key] = json.loads(row[key]) if row[key] is not None else None
        rows.append(row)
    return rows


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_release(release):
    """Everything the pages need, from the files of one release folder."""
    release = Path(release)
    db = sqlite3.connect(f"file:{release / 'reference.sqlite'}?mode=ro", uri=True)
    try:
        tables = {name: read_table(db, name) for name in ("measure", "source", "artifact", "cohort", "evidence", "search")}
    finally:
        db.close()
    hidden = {s["id"] for s in tables["source"] if s["rights"]["redistribution"] == "not_published"}
    latest = {}
    for row in tables["evidence"]:
        if row["status"] != "superseded" and row["source_id"] not in hidden and row["revision"] >= latest.get(row["id"], row)["revision"]:
            latest[row["id"]] = row
    return {
        "coverage": json.loads((release / "coverage.json").read_text(encoding="utf-8")),
        "manifest": json.loads((release / "manifest.json").read_text(encoding="utf-8")),
        "decisions": sorted(read_jsonl(release / "decisions.jsonl"), key=lambda d: d["id"]),
        "runs": sorted(read_jsonl(release / "runs.jsonl"), key=lambda r: r["id"]),
        "measures": {m["id"]: m for m in tables["measure"]},
        "sources": {s["id"]: s for s in tables["source"] if s["id"] not in hidden},
        "hidden_sources": len(hidden),
        "artifacts": [a for a in tables["artifact"] if a["source_id"] not in hidden],
        "cohorts": {c["id"]: c for c in tables["cohort"]},
        "evidence": [latest[key] for key in sorted(latest)],
    }


# ---- small pieces of a page


def lookup(coverage, path):
    value = coverage
    for key in path.split("."):
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def number(coverage, path):
    """A count of coverage.json, with its place there. A null is the word unknown, never a zero."""
    value = lookup(coverage, path)
    words = "unknown" if value is None else f"{value:,}"
    return f'<span data-n="{esc(path)}">{words}</span>'


def of(coverage, base):
    """`value of of` for a count with its denominator; one word when the count is not known here."""
    if lookup(coverage, base + ".value") is None and lookup(coverage, base + ".of") is None:
        return number(coverage, base + ".value")
    return f"{number(coverage, base + '.value')} of {number(coverage, base + '.of')}"


def mark(kind):
    return f'<svg class="mk-{kind}" viewBox="0 0 16 16" aria-hidden="true">{MARKS[kind]}</svg>'


def state(name, why=None):
    """A state: the mark, then the word. The mark never stands alone."""
    words, kind, _ = STATES[name]
    extra = f'<span class="why">{why}</span>' if why else ""
    return f'<span class="st" data-state="{name}">{mark(kind)}<span>{esc(words)}{extra}</span></span>'


def reason_words(coverage, code, short=False):
    if short and code in SHORT:
        return SHORT[code]
    return coverage["reason_words"].get(code) or code.replace("_", " ").lower()


def reasons_list(coverage, codes):
    return "; ".join(esc(reason_words(coverage, code).rstrip(".")) for code in codes)


def reasons_summary(coverage, codes):
    """The first reason as a sentence, the others in a few words each."""
    if not codes:
        return ""
    rest = ", ".join(esc(reason_words(coverage, code, short=True).rstrip(".")) for code in codes[1:])
    also = f'<span class="why">also: {rest}</span>' if rest else ""
    return f"{esc(reason_words(coverage, codes[0]))}{also}"


def caveat_words(coverage, codes, short=False):
    """What must be said beside a value, in words; empty when there is nothing to say."""
    if not codes:
        return ""
    words = "; ".join(esc(reason_words(coverage, code, short=short).rstrip(".")) for code in codes)
    return f'<span class="why caveat"><b>To know beside the value:</b> {words}</span>'


def table(head, rows, caption=None, ident=None, cls="box"):
    """A table in its own scrolling box. `rows` are lists of cells; a cell that starts with <th or <td is kept."""
    names = [strip(h) for h in head]

    def cells(row):
        # in a table that becomes cards on a narrow screen each cell carries the name of its column
        label = (lambda i: f' data-label="{esc(names[i])}"') if "cards" in cls else (lambda i: "")
        return "".join(c if c.startswith(("<th", "<td")) else f"<td{label(i)}>{c}</td>" for i, c in enumerate(row))
    top = f"<caption>{caption}</caption>" if caption else ""
    head_html = "".join(h if h.startswith("<th") else f'<th scope="col">{h}</th>' for h in head)
    body = "\n".join(f"<tr>{cells(r)}</tr>" for r in rows)
    label = (f' id="{ident}"' if ident else "") + (' class="wide"' if len(head) >= 4 and ("cards" not in cls or "stack" in cls) else "")
    return f'<div class="{cls}" tabindex="0" role="region" aria-label="{esc(strip(caption or "Table"))}"><table{label}>{top}<thead><tr>{head_html}</tr></thead>\n<tbody>\n{body}\n</tbody></table></div>'


def strip(text):
    out, inside = [], False
    for char in text:
        if char == "<":
            inside = True
        elif char == ">":
            inside = False
        elif not inside:
            out.append(char)
    return "".join(out)


def num_cell(inner):
    return f'<td class="num">{inner}</td>'


def row_head(inner):
    return f'<th scope="row">{inner}</th>'


def split_bar(coverage, base, parts, whole=None):
    """One whole split into parts: a thin bar, and beside it a legend with the word and the figure of each part."""
    whole = whole or base
    total = lookup(coverage, whole + ".of")
    shown = [(key, cls, words) for key, cls, words in parts if lookup(coverage, f"{base}.{key}")]
    segments = "".join(f'<i class="seg-{cls}" style="flex:{lookup(coverage, f"{base}.{key}")}" title="{esc(words)}: {lookup(coverage, f"{base}.{key}")} of {total}"></i>'
                       for key, cls, words in shown)
    legend = "".join(f'<li><span class="st">{mark(cls)}<span>{esc(words)}</span></span><b>{number(coverage, f"{base}.{key}")}</b></li>' for key, cls, words in shown)
    label = esc(lookup(coverage, whole + ".what"))
    return f'<div class="split" role="img" aria-label="{label}: the figures follow">{segments}</div>\n<ul class="legend">{legend}</ul>'


def reason_bar(coverage, code, path):
    """(words, path, detail) for `bars`: a few words and the full sentence, or the sentence alone."""
    full = esc(reason_words(coverage, code))
    return (esc(SHORT[code]).capitalize(), path, full) if code in SHORT else (full, path, None)


def bars(coverage, items, total):
    """Ranked bars in one hue: name, figure, bar, and a line of detail. `items` are (words, path, detail)."""
    out = []
    for words, path, detail in items:
        value = lookup(coverage, path)
        width = round(100 * value / total) if total else 0
        more = f'<span class="d">{detail}</span>' if detail else ""
        out.append(f'<li><span>{words}</span><b>{number(coverage, path)}</b><span class="t"><i style="width:{width}%"></i></span>{more}</li>')
    return f'<ul class="bars">{"".join(out)}</ul>'


def state_parts(with_signed_pair):
    if with_signed_pair:
        first = [("signed", "signed", STATES["signed"][0]), ("machine_candidate", "candidate", STATES["machine_candidate"][0]),
                 ("conditional", "conditional", STATES["conditional_candidate"][0])]
    else:
        first = [(s, STATES[s][1], STATES[s][0]) for s in ("selected", "multiple_contextual", "conditional", "machine_candidate", "conditional_candidate")]
    return first + [(s, STATES[s][1], STATES[s][0]) for s in ("conflict", "insufficient_evidence", "not_applicable", "not_evaluated", "withdrawn")]


# ---- words for a value


def outside(flag):
    """True when the source says that the limit itself is not inside. The release stores a flag as 0 or 1."""
    return flag is not None and not flag


def value_words(row):
    low, high, unit = row["low"], row["high"], esc(row["unit"])
    if "RANGE_OF_A_LIMIT" in row["reasons"]:
        # never shown as a band: the source puts one limit somewhere between the two numbers
        return (f'the limit lies between <span class="val">{esc(low)}</span> and <span class="val">{esc(high)}</span> {unit} '
                '<span class="soft">(the range in which the source puts the limit, not a band of normal values)</span>')
    if row["form"] == "two_sided":
        # DECISIONS D-39: an end that is not inside is written so: "from 3.4 to below 4.1", never "3.4 to 4.1"
        start = "above" if outside(row["low_included"]) else "from"
        end = "to below" if outside(row["high_included"]) else "to"
        unsaid = ' <span class="soft">(an end inside or not: unknown)</span>' if None in (row["low_included"], row["high_included"]) else ""
        return f'{start} <span class="val">{esc(low)}</span> {end} <span class="val">{esc(high)}</span> {unit}{unsaid}'
    if row["form"] == "point":
        return f'<span class="val">{esc(low if low is not None else high)}</span> {unit}'
    bound, included, words = (high, row["high_included"], ("below", "or below", "up to")) if row["form"] == "upper_only" else (low, row["low_included"], ("above", "or above", "from"))
    if included is None:
        return f'{words[2]} <span class="val">{esc(bound)}</span> {unit} <span class="soft">(limit inside or not: unknown)</span>'
    return f'<span class="val">{esc(bound)}</span> {unit} {words[1]}' if included else f'{words[0]} <span class="val">{esc(bound)}</span> {unit}'


def age_words(row):
    if row["age_state"] == "all":
        return "all ages"
    if row["age_state"] in AGE_AS_PRINTED:
        return AGE_AS_PRINTED[row["age_state"]]
    if row["age_state"] != "stated":
        return "age not reported" if row["age_state"] == "not_reported" else "age unknown"
    start, end, unit = row["age_from"], row["age_to"], row["age_unit"]
    if unit == "completed_years":
        # DECISIONS D-39: "12 to 14 years" in completed years holds until the 15th birthday
        until = f" (completed years: until the {ordinal(int(end) + 1)} birthday)" if end is not None and row["age_to_included"] != 0 and end.isdigit() else " (completed years)"
        unit = "years" + until
    # DECISIONS D-39: a last age that is not inside is written so: "10 to below 20 years" beside "20 to 59 years"
    to = "to below" if outside(row.get("age_to_included")) else "to"
    first = "above" if outside(row.get("age_from_included")) else "from"
    if start is not None and end is not None:
        return f"{start} {to} {end} {unit}" if first == "from" else f"above {start} {to} {end} {unit}"
    return f"{first} {start} {unit}" if start is not None else f"{'below' if to == 'to below' else 'up to'} {end} {unit}"


def ordinal(number):
    last = "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{last}"


def who_words(row, named=()):
    sex = {"female": "women", "male": "men", "all": "women and men", "not_reported": "sex not reported", "unknown": "sex unknown", "not_applicable": "sex does not apply"}[row["sex"]]
    # a group that is already named before the value is not said again after it
    return f"{sex}, {esc(age_words(row))}" + "".join(f"; {context_words(c)}" for c in row["context"] if c["words"] not in named)


def context_words(item):
    """DECISIONS D-39: the words of a context are positive, and "not" is written once: "not pregnant", never "without nonpregnant"."""
    words = esc(item["words"])
    if item["type"] == "method":
        # an analyser named in another script is shown with the name that the document prints in Latin letters
        latin = " ".join(re.findall(r"[A-Za-z][A-Za-z0-9.+-]*(?: [A-Za-z0-9.+-]+)*", item["words"]))
        return f"with the analyser {esc(latin)} ({words})" if latin and latin != item["words"] else f"with the analyser {words}"
    if item["type"] in ("pregnancy", "fasting"):
        return f"not {words}" if item["negated"] else words
    words = words.removeprefix("with ")
    return f"without {words}" if item["negated"] else f"with {words}"


def group_names(row):
    """The names of the group of an answer by situation, as the row or its notes give them."""
    def named(types):
        return [item["words"] for item in row["context"] if item["type"] in types and not item["negated"]]
    groups = named(("risk_group",)) or [note["words"] for note in row["use_notes"] if note["type"] == "only_for" and note["of"] in ("risk_group", "disease", "syndrome")]
    return groups or named(("condition", "medicine"))


def small_start(words):
    """"People at low risk" after "For": a capital stays only on a name written in capitals."""
    return words[:1].lower() + words[1:] if words[1:2].islower() else words


def group_words(row):
    """For an answer by situation the group is named first: "For people with diabetes: ..." (DECISIONS D-33, D-36)."""
    # the name of the group is what the row itself attaches; a note that only says "the group of the row" is not a name
    groups = group_names(row)
    return f'<b>For {esc("; ".join(small_start(words.rstrip(".")) for words in groups))}:</b> ' if groups else ""


LISTED = (("REPEATS_ANOTHER_DOCUMENT", "repeats the limits of the document that answers"), ("SOURCES_DIFFER_BY_STEP_OR_SIGN", "puts the exact value on another side, or shares only some cut points"),
          ("SOURCES_DIFFER_NO_APPROVED_METHOD", "states other values"), ("SOURCES_AGREE", "says the same"),
          ("SOURCES_NOT_COMPARABLE", "cannot be set side by side with it: other people, another situation or another unit"),
          ("CURRENTNESS_UNKNOWN", "not known whether it is in force"))


def beside_words(release, decision, by_id):
    """Every other source that could answer is listed beside the answer, with its values and why it is not the answer."""
    by_source = {}
    for candidate in decision["candidates"]:
        if candidate["disposition"] == "alternative" and candidate["evidence_id"] in by_id:
            by_source.setdefault(by_id[candidate["evidence_id"]]["source_id"], []).append(candidate)
    out = []
    for source_id in sorted(by_source):
        why = next((words for code, words in LISTED if any(code in c["reasons"] for c in by_source[source_id])), "also could answer")
        rows = [by_id[c["evidence_id"]] for c in by_source[source_id]]
        # a conflict shows each side as an answer would be shown, with its notes; a listed source shows its values
        values = values_words(rows) if decision["state"] == "conflict" else "; ".join(f'{group_words(row)}{value_words(row)}{stage_words(row)}' for row in in_order(rows))
        head = "One of the sources that disagree" if decision["state"] == "conflict" else "Listed beside it"
        out.append(f'<div class="beside"><span class="why"><b>{head}:</b> {esc(release["sources"][source_id]["title"])}: {esc(why)}</span>{values}</div>')
    return "".join(out)


def purpose_words(row):
    return f'<span class="why"><b>What the document uses it for:</b> {esc(PURPOSES[row["purpose"]])}</span>'


def note_key(note):
    return (note["type"], note["words"])


def notes_words(row, said=()):
    """The conditions printed around the number (DECISIONS D-36), each with its type in words; `said` are written elsewhere."""
    return "".join(f'<span class="why note"><b>{esc(USE_NOTES[note["type"]])}:</b> {esc(note["words"])}</span>' for note in row["use_notes"] if note_key(note) not in said)


def shared_notes(rows):
    """The notes that every one of several values carries: they are written once, under the values."""
    if len(rows) < 2:
        return []
    return [note for note in rows[0]["use_notes"] if all(note_key(note) in {note_key(n) for n in row["use_notes"]} for row in rows[1:])]


AGE_IN_YEARS = {"years": D(1), "completed_years": D(1), "months": D(1) / 12, "weeks": D(7) / D("365.25"), "days": D(1) / D("365.25")}


def in_order(rows):
    """Adults first, then the other ages from the youngest; inside one group of people the steps from the lowest."""
    def key(row):
        start = D(row["age_from"]) * AGE_IN_YEARS[row["age_unit"]] if row["age_state"] == "stated" and row["age_from"] is not None else None
        end = D(row["age_to"]) * AGE_IN_YEARS[row["age_unit"]] if row["age_state"] == "stated" and row["age_to"] is not None else None
        # 15 to 65 years are adults; 12 to 14, or 10 to below 20, are not
        young = row["age_state"] == "children" or (end is not None and end <= 21 and (start is None or start < 18))
        older = row["age_state"] == "older_persons"
        bound = row["low"] if row["low"] is not None else row["high"]
        return (2 if young else 1 if older else 0, start or D(0), row["sex"], who_words(row), row["unit"],
                row["stage"]["order"] if row["stage"] else 0, row["low"] is not None, D(bound) if bound is not None else D(0), row["id"])
    return sorted(rows, key=key)


def values_words(rows, under=""):
    """Several values of one source: in order, each with its own notes, and the notes of all of them once.

    `under` is written directly under the numbers, before any note.
    """
    rows = in_order(rows)
    shared = shared_notes(rows)
    said = {note_key(note) for note in shared}
    # one group for all the values: it is named once, above them, and not again in each line or among the notes
    groups = {group_words(row) for row in rows}
    head = groups.pop() if len(rows) > 1 and len(groups) == 1 else ""
    names = group_names(rows[0]) if head else []
    shared = [note for note in shared if not (head and note["words"] in names)]
    out = f'<div class="group">{head}</div>' if head else ""
    # a note of several values, not of all: once, with the steps it belongs to
    some, seen = [], set(said)
    for row in rows:
        for note in row["use_notes"]:
            holders = [r for r in rows if note_key(note) in {note_key(n) for n in r["use_notes"]}]
            if note_key(note) not in seen and len(holders) > 1:
                seen.add(note_key(note))
                steps = list(dict.fromkeys(r["stage"]["name"] for r in holders if r["stage"]))
                label = "For the steps " + ", ".join(steps) if steps and all(r["stage"] for r in holders) else "For several of these values"
                some.append(f'<div class="shared"><span class="why"><b>{esc(label)}:</b></span>{notes_words({"use_notes": [note]})}</div>')
    out += "".join(f'<div>{"" if head else group_words(row)}{value_words(row)} <span class="soft">{who_words(row, names if head else group_names(row))}{stage_words(row)}</span>{notes_words(row, seen)}</div>' for row in rows)
    return out + under + "".join(some) + (f'<div class="shared"><span class="why"><b>For all of these values:</b></span>{notes_words({"use_notes": shared})}</div>' if shared else "")


BESIDE_A_REFERENCE = {"goal": "A goal of treatment", "laboratory_flag": "A flag of the laboratory"}


def beside_a_reference(release, decision, decisions, by_id):
    """Beside a reference interval that is not a goal: the flags and goals of the same region with their purpose, also when they do not answer."""
    region, found = decision["scope"]["region"], {}
    for other in decisions:
        if other["scope"]["region"] == region and other["scope"]["kind"] in ("decision_limit", "therapeutic_target"):
            for candidate in other["candidates"]:
                row = by_id.get(candidate["evidence_id"])
                if row and row["status"] == "machine_verified" and row["purpose"] in BESIDE_A_REFERENCE and candidate["gates"]["KIND"] == "pass" \
                        and not {"REGION_NOT_COVERED", "SOURCE_SUPERSEDED"} & set(candidate["reasons"]):
                    found[row["id"]] = row
    lines = "".join(f'<div>{group_words(row)}{value_words(row)} <span class="soft">{who_words(row)}{stage_words(row)}</span>'
                    f'<span class="why"><b>{esc(BESIDE_A_REFERENCE[row["purpose"]])}</b>, not an answer to this question · {esc(release["sources"][row["source_id"]]["title"])}</span></div>'
                    for row in in_order(found.values()))
    return f'<div class="beside"><span class="why"><b>Flags and goals stated for {esc(REGIONS[region])}, to read beside it:</b></span>{lines}</div>' if lines else \
        f'<div class="beside"><span class="why">No flag and no goal of a source for {esc(REGIONS[region])} is stored to read beside it.</span></div>'


def second_reading_words(release, row):
    if row["status"] != "machine_verified":
        return ""
    return f'<span class="why">{esc(SECOND_READING[release["coverage"]["audits"]["rows"].get(row["id"])])}</span>'


def stage_words(row):
    return f'; step: {esc(row["stage"]["name"])}' if row["stage"] else ""


def place_words(row):
    locator = row["locator"]
    if not locator:
        return "place in the file not written yet"
    parts = [f"page {locator['page']}" if locator["page"] is not None else None, locator["table"], f"row: {locator['row']}" if locator["row"] else None,
             f"column: {locator['column']}" if locator["column"] else None]
    return esc(", ".join(p for p in parts if p) or locator["type"].replace("_", " "))


def source_words(release, source_id):
    source = release["sources"][source_id]
    places = ", ".join(source["jurisdiction"] or source["countries_of_collection"]) or {"OTHER": "another country"}.get(source["issuer_region"], REGIONS.get(source["issuer_region"], ""))
    kind = "".join(f' <span class="tag">{esc(SECONDARY[r["type"]])}</span>' for r in source["relations"] if r["type"] in SECONDARY)
    kind += f' <span class="tag">{esc(IN_FORCE[source["status"]])}</span>' if source["status"] in ("superseded", "retracted") else ""
    return f'<a href="{esc(source["url"])}">{esc(source["title"])}</a>{kind}<span class="why">{esc("issuer not reported" if source["issuer"] == "not_reported" else source["issuer"])} · {esc(SOURCE_TYPES[source["type"]])} · {esc(places)}</span>'


# ---- the pages


def method_words(cov):
    """O10 in words: is this version of the method signed, by whom, which version."""
    method = cov["method"]
    version = esc(str(method["rules_version"]))
    if method["signed"]:
        return f'The method (rules {version}) is signed by {esc(method["reviewer"])}, {esc(method["role"])}, on {esc(method["day"])}.'
    if method["state"] == "outdated":
        return f"A person signed an earlier version of the method; this version (rules {version}) is not signed yet."
    if method["state"] == "rejected":
        return f"A named person read this version of the method (rules {version}) and rejected it."
    return f"This version of the method (rules {version}) is not signed by a person yet."


def overview_cell(cov, line):
    """One cell of the first look: the state, then the kinds of value with a result, then the condition or the reason in a few words."""
    name = "conditional_candidate" if line["state"] == "conditional" and not cov["method"]["signed"] else line["state"]
    if line["reason"]:
        return state(name, esc(reason_words(cov, line["reason"], short=True)))
    kinds = []
    for kind, found in line["kinds"].items():
        words = KINDS[kind].lower()
        kinds.append(words + {"conditional": " (with a condition)", "conflict": " (sources disagree)"}.get(found[0] if len(found) == 1 else "", ""))
    why = esc(", ".join(kinds))
    if line["conditions"]:
        why += "; the document does not say: " + esc(", ".join(UNSAID.get(code, reason_words(cov, code, short=True)) for code in line["conditions"] if code in UNSAID))
    return state(name, why)


def page_index(release):
    cov = release["coverage"]
    head = cov["headline"]
    names = {m["id"]: m for m in cov["markers"]}
    grid = []
    for i, line in enumerate(cov["overview"]):
        if i % len(REGIONS) == 0:
            members = names[line["marker_id"]]["measure_ids"]
            links = " · ".join(f'<a href="marker-{esc(m)}.html">{esc(release["measures"][m]["name"])}</a>' for m in members)
            grid.append([row_head(links)])
        grid[-1].append(f'<td data-label="{esc(REGIONS[line["region"]])}">{overview_cell(cov, line)}</td>')
    reasons = head["pairs_by_reason"]["reasons"]
    reason_bars = bars(cov, [reason_bar(cov, code, f"headline.pairs_by_reason.reasons.{code}") for code in reasons],
                       head["pairs_by_reason"]["of"])
    legend = "".join(f'<div><dt>{state(name)}</dt><dd>{esc(STATES[name][2])}</dd></div>' for name in ("machine_candidate", "conditional_candidate", "selected", "conflict", "insufficient_evidence", "not_applicable"))
    outcomes = []
    for key, item in cov["outcomes"].items():
        by = f'<span class="why">computed by {esc(item["computed_by"])}; not known to this page</span>' if "computed_by" in item else ""
        if key == "O10":
            by = f'<span class="why">{method_words(cov)}</span>'
        outcomes.append([row_head(key), f'{esc(item["what"].capitalize())}{by}', num_cell(of(cov, f"outcomes.{key}"))])
    return "Where we are", "The markers of the first set in four regions: which have a result, which do not, and why.", f"""
<section>
<p class="lead">{of(cov, "headline.markers_with_result")} markers have a result in at least one region.</p>
<p>A result means: for at least one kind of value, the rules name the values of one source. {esc(SENTENCE)} {method_words(cov)}</p>
<div class="tiles">
<div class="tile"><span class="v">{number(cov, "headline.pairs_with_result.value")} <small>of {number(cov, "headline.pairs_with_result.of")}</small></span><span class="l">pairs of marker and region with a result</span></div>
<div class="tile"><span class="v">{"Signed" if cov["method"]["signed"] else "Not signed"}</span><span class="l">the method: a named person signs one version of it, not each value</span></div>
<div class="tile"><span class="v">{number(cov, "evidence.verified")} <small>of {number(cov, "evidence.of")}</small></span><span class="l">stored values that a program found again in the original</span></div>
<div class="tile"><span class="v">{number(cov, "audits.rows_read")} <small>of {number(cov, "audits.of")}</small></span><span class="l">of those values read a second time by an independent AI</span></div>
<div class="tile"><span class="v">{number(cov, "outcomes.O2.value")} <small>of {number(cov, "outcomes.O2.of")}</small></span><span class="l">questions with a stated answer, also when the answer is "no result yet"</span></div>
</div>
<p id="second-reading"><b>Read twice or not:</b> of the {number(cov, "audits.of")} values that a program found again, {number(cov, "audits.rows_read")} were read a second time by an independent AI in their present text, {number(cov, "audits.rows_changed_since")} changed after their second reading and wait for a new one, and {number(cov, "audits.rows_never_read")} were never read a second time. A value that no program found again is not read a second time.</p>
</section>
<section>
<h2>The markers in the four regions</h2>
<p class="soft">For each marker and region: the most advanced state among its questions, and below it the kinds of value with a result or the main reason why there is none. The name of a marker opens its page.</p>
{table(["Marker"] + list(REGIONS.values()), grid, "First set: marker by region", cls="box cards")}
{split_bar(cov, "headline.pairs_by_state", state_parts(True))}
</section>
<section>
<h2>Why there is no result</h2>
<p class="soft">The main reason for each pair of marker and region without a result: {number(cov, "headline.pairs_by_reason.of")} pairs. Which rule stops how many values is on the page <a href="gates.html">Gates</a>.</p>
{reason_bars}
</section>
<section>
<h2>The questions behind</h2>
<p class="soft">A question is one marker, one kind of value, one region and one sex: {number(cov, "scopes.of")} questions for the first set. Each has one state. The detail is on the page <a href="coverage.html">Coverage</a>.</p>
{split_bar(cov, "scopes.by_state", state_parts(False), "scopes")}
</section>
<section>
<h2>How to read the states</h2>
<dl class="read">{legend}</dl>
</section>
<section>
<h2>Outcomes</h2>
<p class="soft">Numbers that a program computes from the data. None is a target with a date.</p>
{table(["#", "What is counted", '<th scope="col" class="num">Value</th>'], outcomes, "Outcomes O1 to O11", cls=VALUES)}
</section>"""


def cell_block(cov, index, label):
    c = cov["cells"][index]
    why = esc(reason_words(cov, next((r for r in c["reasons"] if r != "METHOD_NOT_SIGNED"), c["reasons"][0]), short=True)) if c["reasons"] else None
    ages = "; ages " + ", ".join(f'{a["from"]} to {a["to"]}' if a["to"] is not None else f'from {a["from"]}' for a in c["ages_covered"]) if c["ages_covered"] else ""
    return (f'<div>{esc(label)}{state(c["state"], why)}<span class="why">values of this kind: {number(cov, f"cells.{index}.rows")}; '
            f'found again by a program: {number(cov, f"cells.{index}.rows_verified")}{esc(ages)}; {esc(SEARCH[c["search"]])}</span>{caveat_words(cov, c["caveats"], short=True)}</div>')


def coverage_measure(release, measure_id, where):
    cov = release["coverage"]
    measure = release["measures"].get(measure_id)
    if measure is None or not any(key[0] == measure_id for key in where):
        name = measure["name"] if measure else measure_id
        return f'<h3 id="{esc(measure_id)}">{esc(name)}</h3>\n<p>{state("not_evaluated")}</p>\n<p class="soft">This measure belongs to the panel and is not in the first set yet: no question is asked, and no value is shown here.</p>'
    rows = []
    for kind in DECIDED:
        cells = [row_head(esc(KINDS[kind]))]
        for region in REGIONS:
            female, male = where[(measure_id, kind, region, "female")], where[(measure_id, kind, region, "male")]
            same = all(cov["cells"][female][k] == cov["cells"][male][k] for k in ("state", "reasons", "rows", "rows_verified", "ages_covered", "caveats"))
            cells.append(cell_block(cov, female, "") if same else cell_block(cov, female, "Women: ") + cell_block(cov, male, "Men: "))
        rows.append(cells)
    title = f'<h3 id="{esc(measure_id)}"><a href="marker-{esc(measure_id)}.html">{esc(measure["name"])}</a> <span class="soft small">{esc(measure["unit"])}</span></h3>'
    return title + "\n" + table(["Kind of value"] + list(REGIONS.values()), rows, f"{esc(measure['name'])}: kind of value by region; women and men together when they are the same")


def page_coverage(release):
    cov = release["coverage"]
    where = {(c["measure_id"], c["kind"], c["region"], c["sex"]): i for i, c in enumerate(cov["cells"])}
    first = sorted({key[0] for key in where}, key=lambda m: release["measures"][m]["name"].lower())
    parts, done = [], set()
    for key in sorted(cov["panels"]):
        panel = cov["panels"][key]
        parts.append(f'<section data-panel="{esc(key)}">\n<h2>{esc(panel["name"])}</h2>\n<p class="soft">These measures are always shown together, also when one has no value.</p>')
        parts += [coverage_measure(release, m, where) for m in panel["always"]]
        parts.append("</section>")
        done |= set(panel["always"])
    rest = [m for m in first if m not in done]
    if rest:
        parts.append("<section>\n<h2>Other markers</h2>" if done else "<section>\n<h2>Markers</h2>")
        parts += [coverage_measure(release, m, where) for m in rest]
        parts.append("</section>")
    jump = "".join(f'<li><a href="#{esc(m)}">{esc(release["measures"][m]["name"])}</a></li>' for m in first)
    return "Coverage", "First set: each marker by region and kind of value, with the state of each question.", f"""
<section>
<p>Each marker of the first set, by kind of value and region: {number(cov, "scopes.of")} questions. The words under a state say the main reason, how many stored values are of that kind, and whether a search was made.</p>
{split_bar(cov, "scopes.by_state", state_parts(False), "scopes")}
<ul class="chips">{jump}</ul>
</section>
""" + "\n".join(parts)


def evidence_row(release, row, with_measure=False):
    reasons = f'<span class="why">{reasons_list(release["coverage"], row["reasons"])}</span>' if row["reasons"] else ""
    quote = f'<span class="why">“{esc(row["quote"])}”</span>' if row["quote"] else ""
    label = "" if row["kind_source_label"] in ("not_stated", "") else f'<span class="why">the source calls it: {esc(row["kind_source_label"])}</span>'
    cells = [f'{value_words(row)}{quote}{notes_words(row)}', f'{esc(KINDS[row["kind"]])}{label}{purpose_words(row)}', who_words(row), source_words(release, row["source_id"]),
             f'{esc(STATUS[row["status"]])}<span class="why">{esc(THROUGH[row["through"]])}; {place_words(row)}</span>{second_reading_words(release, row)}{reasons}']
    if with_measure:
        cells.insert(0, row_head(f'<a href="marker-{esc(row["measure_id"])}.html">{esc(release["measures"][row["measure_id"]]["name"])}</a>'))
    return cells


EVIDENCE_HEAD = ["Value", "Kind", "For whom", "Who says it", "State of the row"]


VALUES = "box cards stack"


def more(summary, inner):
    return f'<details class="more"><summary>{esc(summary)}</summary><div>{inner}</div></details>'


def answer_card(release, decision, ids, whom, by_id, decisions):
    """One answer: question, state, values with their warning and notes, source; the reasons and ids are folded away."""
    cov, scope = release["coverage"], decision["scope"]
    picked = [by_id[i] for i in decision["selected_evidence_ids"] if i in by_id]
    warned = bool(picked) and "REFERENCE_INTERVAL_NOT_A_GOAL" in decision["caveats"]
    values = values_words(picked, f'<span class="plain">{esc(NOT_A_GOAL)}</span>' if warned else "")
    sources = "".join(f'<p class="src"><b>Source:</b> <a href="{esc(release["sources"][s]["url"])}">{esc(release["sources"][s]["title"])}</a></p>'
                      for s in decision["selected_source_ids"] if s in release["sources"])
    beside = (beside_a_reference(release, decision, decisions, by_id) if warned else "") + beside_words(release, decision, by_id)
    why = f'<p>{reasons_summary(cov, decision["reasons"])}</p>{caveat_words(cov, decision["caveats"])}' + "".join(f'<span class="why id">{esc(i)}</span>' for i in ids)
    return (f'<article class="answer" data-state="{esc(decision["state"])}"><header><h3>{esc(KINDS[scope["kind"]])}<span class="why">{esc(REGIONS[scope["region"]])}, {whom}</span></h3>{state(decision["state"])}</header><div class="body">'
            f'<div class="values">{values or '<span class="soft">Nothing is chosen: the sources are shown side by side.</span>'}</div>{sources}{beside}'
            f'{caveat_words(cov, decision["caveats"], short=True)}{more("Why this answer", why)}</div></article>')


def no_result_list(release, lines):
    """The questions without a result, gathered: one short list by region with the reason; the rest is folded away."""
    cov = release["coverage"]
    if not lines:
        return ""
    parts, full = [], []
    for region in REGIONS:
        mine = [line for line in lines if line[0]["scope"]["region"] == region]
        if mine:
            items = "".join(f'<dd><b>{esc(KINDS[d["scope"]["kind"]])}</b>{"" if whom == "women and men" else ", " + whom}: '
                            f'{esc(reason_words(cov, d["reasons"][0], short=True).rstrip(".")) if d["reasons"] else esc(STATES[d["state"]][0])}</dd>' for d, ids, whom in mine)
            parts.append(f"<div><dt>{esc(REGIONS[region])}</dt>{items}</div>")
            full += [f'<p><b>{esc(KINDS[d["scope"]["kind"]])}, {esc(REGIONS[region])}, {whom}.</b> {reasons_summary(cov, d["reasons"])}' + "".join(f'<span class="why id">{esc(i)}</span>' for i in ids) + "</p>"
                     for d, ids, whom in mine]
    return f'<h3>No result yet</h3>\n<dl class="none">{"".join(parts)}</dl>\n{more("Why, for each question", "".join(full))}'


def page_marker(release, measure_id):
    cov = release["coverage"]
    measure = release["measures"][measure_id]
    rows = [r for r in release["evidence"] if r["measure_id"] == measure_id]
    decisions = [d for d in release["decisions"] if d["scope"]["measure_id"] == measure_id]
    by_id = {r["id"]: r for r in rows}
    answers, without = [], []
    pairs = {}
    for d in decisions:
        pairs.setdefault((d["scope"]["kind"], d["scope"]["region"]), []).append(d)
    for kind in DECIDED:
        for region in REGIONS:
            group = pairs.get((kind, region), [])
            same = len(group) == 2 and all(group[0][k] == group[1][k] for k in ("state", "reasons", "caveats", "selected_evidence_ids"))
            for d in group[:1] if same else group:
                whom = "women and men" if same else "women" if d["scope"]["sex"] == "female" else "men"
                ids = [x["id"] for x in (group if same else [d])]
                if d["selected_evidence_ids"] or d["state"] == "conflict":
                    answers.append(answer_card(release, d, ids, whom, by_id, decisions))
                else:
                    without.append((d, ids, whom))
    voices = []
    for voice, words in VOICES:
        mine = [r for r in rows if release["sources"][r["source_id"]]["voice"] == voice and not r["stage"] and r["kind"] != "stated_optimal"]
        if mine:
            voices.append(f"<h3>{esc(words)}</h3>\n" + table(EVIDENCE_HEAD, [evidence_row(release, r) for r in mine], f"{esc(measure['name'])}: values stated by {esc(words.lower())}", cls=VALUES))
    steps = [r for source_id in sorted({r["source_id"] for r in rows if r["stage"]}) for r in in_order([x for x in rows if x["stage"] and x["source_id"] == source_id])]
    step_rows = [[row_head(f'{r["stage"]["order"]}. {esc(r["stage"]["name"])}<span class="why">{esc(r["stage"]["stage_kind"].replace("_", " "))}</span>')] + evidence_row(release, r) for r in steps]
    optimal = [r for r in rows if r["kind"] == "stated_optimal"]
    optimal_rows = [[row_head(f'{esc(r["stated_by"]["name"])}<span class="why">{esc(r["stated_by"]["role"])}</span>' if r["stated_by"] else "name not stored")] + evidence_row(release, r) for r in optimal]
    runs = [run for run in release["runs"] if any(i["evidence_id"] in by_id for i in run["inputs"])]
    body = f"""
<section>
<p>{esc(measure["name"])}. Each value is shown in the unit that its source prints; nothing is converted. Every value that is stored, side by side, with who says it and for whom; then what the rules give for each question. Nothing is averaged and nothing is hidden.</p>
<p class="soft small">Measure <span class="id">{esc(measure_id)}</span> · <a href="coverage.html#{esc(measure_id)}">its line on the page Coverage</a></p>
</section>
<section>
<h2>What the rules give</h2>
<p class="soft">First the questions with an answer: a result, a result with a condition, or sources that disagree. Then the questions without a result, by region, with the main reason. Women and men are together when the answer is the same.</p>
{chr(10).join(answers) if answers else '<p class="soft">No question of this measure has an answer yet.</p>'}
{no_result_list(release, without)}
</section>
<section>
<h2>Every value, by who says it</h2>
<p class="soft">The order is official bodies, research, experts, laboratories: an order of voices, not a verdict.</p>
{chr(10).join(voices) if voices else '<p class="soft">No value is stored for this measure.</p>'}
</section>
<section>
<h2>Steps between normal and disease</h2>
{table(["Step"] + EVIDENCE_HEAD, step_rows, f"{esc(measure['name'])}: steps, by source", cls=VALUES) if step_rows else '<p class="soft">No step of a scale is stored for this measure.</p>'}
</section>
<section>
<h2>Optimal values, by name</h2>
<p class="soft">What a named person or body holds to be best. No choice is made among them.</p>
{table(["Who"] + EVIDENCE_HEAD, optimal_rows, f"{esc(measure['name'])}: optimal values by name", cls=VALUES) if optimal_rows else '<p class="soft">No optimal value by name is stored for this measure.</p>'}
</section>
<section>
<h2>Runs of published methods</h2>
<p class="soft">Comparisons of two sources by a published method. They are shown and decide nothing.</p>
{runs_table(release, runs, f"{esc(measure['name'])}: runs") if runs else '<p class="soft">No run is stored for this measure.</p>'}
</section>"""
    return measure["name"], f"{measure['name']}: every stored value side by side, and what the rules give for each question.", body


def runs_table(release, runs, caption):
    def side(part):
        if not part:
            return '<span class="soft">no figure</span>'
        value = esc(part["value"]) if part["value"] is not None else "no figure"
        limit = f' against {esc(part["threshold"])}' if part["threshold"] is not None else ""
        return f'{esc(part["statistic"])}: <span class="val">{value}</span>{limit}<span class="why">{esc(part["verdict"].replace("_", " "))}</span>'
    rows = [[row_head(f'{esc(run["method_id"])}<span class="why id">{esc(run["id"])}</span>'), esc(RUN_STATUS[run["status"]]) + (f'<span class="why">{reasons_list(release["coverage"], run["reasons"])}</span>' if run["reasons"] else ""),
             side(run["lower"]), side(run["upper"])] for run in runs]
    return table(["Method", "Status", "Lower limit", "Upper limit"], rows, caption, cls=VALUES)


def counts_table(cov, base, words, caption, head="What"):
    rows = [[row_head(esc(words.get(key, key))), num_cell(number(cov, f"{base}.{key}"))] for key in lookup(cov, base)]
    return table([head, '<th scope="col" class="num">Values</th>'], rows, caption)


def page_evidence(release):
    cov = release["coverage"]
    def split(base, words, caption):
        rows = [[row_head(esc(words.get(key, key))), num_cell(number(cov, f"{base}.{key}.rows")), num_cell(number(cov, f"{base}.{key}.verified"))] for key in lookup(cov, base)]
        return table(["What", '<th scope="col" class="num">Values</th>', '<th scope="col" class="num">Found again by a program</th>'], rows, caption)
    status_bars = bars(cov, [(esc(STATUS[key]), f"evidence.by_status.{key}", None) for key in cov["evidence"]["by_status"]], cov["evidence"]["of"])
    first = [r for r in release["evidence"] if release["measures"][r["measure_id"]]["first_set"]]
    return "Evidence", "Every stored value: how many, of which kind, from where, and how many a program found again in the original.", f"""
<section>
<p class="lead">{number(cov, "evidence.verified")} of {number(cov, "evidence.of")} stored values were found again by a program in the original file.</p>
<p>A stored value is one claim of one source, for one group of people. {number(cov, "evidence.first_set")} of them are for the first set. They come from {number(cov, "evidence.clusters")} independent groups of sources: sources that copy each other count once.</p>
</section>
<section>
<h2>By state</h2>
{status_bars}
</section>
<section>
<h2>The second reading</h2>
<p>Nobody reads each value. So a second, independent AI reads the values that the program found, and looks for mistakes of kind, people, unit and sign. Its remark can only stop a value, never admit one: a remark is settled by reading the document again.</p>
<p>{number(cov, "audits.rows_read")} of {number(cov, "audits.of")} values found again by a program were read a second time. {number(cov, "audits.rows_stopped")} are stopped by a remark. {number(cov, "audits.rows_changed_since")} were changed since their second reading: the new revision is not yet read a second time, and says so on its line.</p>
{counts_table(cov, "audits.remarks", AUDIT_STATUS, "Remarks of the second reading, by how they stand", "Remark")}
</section>
<section>
<h2>By kind of value</h2>
{split("evidence.by_kind", KINDS, "Stored values by kind")}
</section>
<section>
<h2>By origin</h2>
{split("evidence.by_through", THROUGH, "Stored values by origin")}
</section>
<section>
<h2>By who speaks</h2>
{counts_table(cov, "evidence.by_voice", dict(VOICES), "Stored values by voice", "Voice")}
</section>
<section>
<h2>The values of the first set</h2>
<div class="filter" data-filter="rows" hidden><label for="q">Show only the lines that hold these words</label><input id="q" type="search" autocomplete="off"></div>
{table(["Marker"] + EVIDENCE_HEAD, [evidence_row(release, r, True) for r in first], "Every stored value of the first set", "rows", VALUES)}
</section>"""


def page_gates(release):
    cov = release["coverage"]
    stops = cov["stops"]
    gate_bars = bars(cov, [(f"{esc(gate)}", f"stops.first_gate.{gate}", esc(GATE_WORDS[gate])) for gate in sorted(stops["first_gate"], key=lambda g: (-stops["first_gate"][g], list(GATE_WORDS).index(g)))],
                     stops["by_fate"]["stopped"])
    reason_bars = bars(cov, [reason_bar(cov, code, f"stops.by_reason.{code}") for code in stops["by_reason"]],
                       stops["by_fate"]["stopped"])
    answers = [[row_head(f'{esc(gate)}<span class="why">{esc(GATE_WORDS[gate])}</span>')] + [num_cell(number(cov, f"gates.{gate}.{a}")) for a in ANSWERS] + [num_cell(number(cov, f"gates.{gate}.of"))]
               for gate in GATE_WORDS]
    return "Gates", "Which rule stops how many values.", f"""
<section>
<p class="lead">{number(cov, "stops.by_fate.stopped")} of {number(cov, "stops.of")} stored values of the first set are stopped by a rule. {number(cov, "stops.by_fate.eligible")} pass every rule for a question, and {number(cov, "stops.by_fate.conditional")} are in an answer with a condition.</p>
<p>A gate is a question that a program answers from the data: yes, no, not known, or not asked. A value counts for a result only when every gate says yes. Each value is counted once here, in the question of its own kind that it fits best.</p>
{counts_table(cov, "stops.by_fate", FATES, "Stored values of the first set, by what happens to them", "What happens")}
</section>
<section>
<h2>The first gate that stops a value</h2>
<p class="soft">Of the {number(cov, "stops.by_fate.stopped")} stopped values. The gates are asked in the order of the rules; a value stopped by one gate may be stopped by a later one too.</p>
{gate_bars}
</section>
<section>
<h2>The reasons</h2>
<p class="soft">How many of the {number(cov, "stops.by_fate.stopped")} stopped values carry each reason. A value can carry several.</p>
{reason_bars}
</section>
<section>
<h2>Every answer of every gate</h2>
<p class="soft">Here a value is counted once for each question of its marker: {number(cov, "gates.KIND.of")} answers for each gate. Most "no" of the first gate only say that a value is of another kind than the question.</p>
{table(["Gate"] + [f'<th scope="col" class="num">{esc(words)}</th>' for words in ANSWERS.values()] + ['<th scope="col" class="num">All</th>'], answers, "Answers of each gate")}
</section>"""


def page_sources(release):
    cov = release["coverage"]
    by_source = {}
    for artifact in release["artifacts"]:
        by_source.setdefault(artifact["source_id"], []).append(artifact)
    rows = []
    for i, line in enumerate(cov["sources"]):
        source = release["sources"].get(line["id"])
        if source is None:
            continue
        files = "".join(f'<span class="why id">{esc(a["sha256"][:12])} · {esc(a["retrieved_on"])}</span>' for a in by_source.get(line["id"], []))
        reached = "File fetched" if line["artifacts"] else "No file fetched yet"
        rows.append([row_head(source_words(release, line["id"])), esc(IN_FORCE[line["status"]]), f'{esc(RIGHTS[line["redistribution"]])}<span class="why">{esc(source["rights"]["licence"])}</span>',
                     f'{reached}{files}', num_cell(number(cov, f"sources.{i}.artifacts")), num_cell(number(cov, f"sources.{i}.rows"))])
    hidden = f'<p class="soft">{release["hidden_sources"]} more are not shown, because their terms do not allow publication.</p>' if release["hidden_sources"] else ""
    return "Sources", "Every source: who issues it, whether it is in force, what its terms allow, and whether its file was fetched.", f"""
<section>
<p>{len(rows)} sources. For each: whether it is the version in force, what its terms allow us to publish, whether we hold its file (the first 12 characters of the hash and the day it was taken), and how many stored values come from it.</p>
{hidden}
<div class="filter" data-filter="sources" hidden><label for="q">Show only the lines that hold these words</label><input id="q" type="search" autocomplete="off"></div>
{table(["Source", "In force", "Terms", "File", '<th scope="col" class="num">Files</th>', '<th scope="col" class="num">Values</th>'], rows, "Sources", "sources")}
</section>"""


def page_methods(release):
    cov = release["coverage"]
    return "Methods", "Runs of published methods that compare two sources. They are shown and decide nothing.", f"""
<section>
<p class="lead">{number(cov, "methods.of")} runs of published methods are stored. None decides.</p>
<p>A run compares the intervals of two sources with a method that a paper describes, lower and upper limit apart. No method is approved, because no test on data of real people exists yet. So two sources that differ stay a conflict.</p>
<p>A run that "does not count" may still show a figure. This happens when the formula could be computed and an assumption of the method (for example the shape of the distribution) was not verified for these data: the figure is there to be read, and it is not a finding. When the sources do not give what the method needs, there is no figure at all.</p>
{counts_table(cov, "methods.by_status", RUN_STATUS, "Runs by status", "Status")}
</section>
<section>
<h2>The runs</h2>
{runs_table(release, release["runs"], "Every stored run") if release["runs"] else '<p class="soft">No run is stored in this release.</p>'}
</section>"""


def page_migration(release):
    cov = release["coverage"]
    origins = []
    for through, counts in cov["migration"]["by_through"].items():
        for status in counts:
            origins.append([row_head(esc(THROUGH.get(through, through))), esc(STATUS[status]), num_cell(number(cov, f"migration.by_through.{through}.{status}"))])
    return "Old rows", "What became of the rows of the first catalog and of the imports.", f"""
<section>
<p class="lead">{number(cov, "migration.of")} stored values come from the first catalog or from an import.</p>
<p>Each keeps the id of its old row. A row taken from another project counts for nothing in a result until its original is fetched and a program finds the numbers there. Old rows that did not become a stored value are listed, each with its reason, in the <a href="{REPO}/blob/main/docs/migration-report.md">migration report</a>; this page does not count them.</p>
{counts_table(cov, "migration.by_fate", STATUS, "Old rows by their state today", "State")}
</section>
<section>
<h2>By origin</h2>
{table(["Origin", "State", '<th scope="col" class="num">Values</th>'], origins, "Old rows by origin and state")}
</section>"""


def render(release, name, title, description, body):
    cov, manifest = release["coverage"], release["manifest"]
    current = name if name in dict(PAGES) else "coverage.html"
    pages = "".join(f'<li><a href="{file}"{" aria-current=" + chr(34) + "page" + chr(34) if file == name else ""}>{esc(words)}</a></li>' for file, words in PAGES)
    if current != name:
        pages = pages.replace('<a href="coverage.html">', '<a href="coverage.html">', 1)
    signed = f"{esc(SENTENCE)} {method_words(cov)}"
    version = f'Release {esc(str(manifest["release"]))} · rules {esc(str(manifest["rules_version"]))} · schema {esc(str(manifest["schema_version"]))}'
    page = TEMPLATE.read_text(encoding="utf-8")
    for key, value in (("title", esc(title)), ("description", esc(description)), ("pages", pages), ("signed", signed), ("release", version),
                       ("script", FILTER_SCRIPT if "data-filter" in body else ""), ("body", body.strip())):
        page = page.replace("{{" + key + "}}", value)
    return page


def pages(release):
    """File name -> text of every page."""
    found = {}
    makers = {"index.html": page_index, "coverage.html": page_coverage, "evidence.html": page_evidence, "gates.html": page_gates,
              "sources.html": page_sources, "methods.html": page_methods, "migration.html": page_migration}
    for name, make in makers.items():
        found[name] = render(release, name, *make(release))
    for measure_id in sorted({c["measure_id"] for c in release["coverage"]["cells"]}):
        name = f"marker-{measure_id}.html"
        found[name] = render(release, name, *page_marker(release, measure_id))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", default=str(ROOT / "build" / "release"))
    parser.add_argument("--out", default=str(ROOT / "dash"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    out = Path(args.out)
    found = pages(read_release(args.release))
    old = {path.name for path in out.glob("*.html")} if out.is_dir() else set()
    if args.check:
        stale = sorted(name for name, page in found.items() if name not in old or (out / name).read_text(encoding="utf-8") != page) + sorted(old - set(found))
        for name in stale:
            print(f"dashboards: {out / name} is not up to date")
        print("dashboards: up to date" if not stale else "dashboards: run scripts/dashboards.py")
        return 1 if stale else 0
    out.mkdir(parents=True, exist_ok=True)
    for name in sorted(old - set(found)):
        (out / name).unlink()
    for name, page in found.items():
        (out / name).write_text(page, encoding="utf-8")
    print(f"dashboards: {len(found)} pages in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
