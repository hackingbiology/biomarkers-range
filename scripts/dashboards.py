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
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "scripts" / "dash.template.html"
REPO = "https://github.com/hackingbiology/biomarkers-range"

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
    "signed": ("Signed by a person", "signed", "A named person read exactly this content and signed it."),
    "selected": ("Signed by a person", "signed", "The values of one source, and a named person signed exactly this content."),
    "multiple_contextual": ("Signed by a person, several sets", "signed", "Several sets, each for its stated context, signed by a named person."),
    "machine_candidate": ("Checked by a program, nobody signed it", "candidate",
                          "A program found the numbers at their place in the original file, and every rule that a program can check passes. No person has read it. It is not a medical judgement."),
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
    "none": '<circle cx="8" cy="8" r="6.2" fill="none" stroke="currentColor" stroke-width="1.6"/>',
    "plain": '<path d="M3.5 8h9" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
}
SEARCH = {"found": "a source was found", "not_found": "searched, nothing found", "not_reachable": "a source is known and could not be read", "not_searched": "not searched yet"}
STATUS = {
    "imported_unverified": "Not checked yet", "machine_verified": "Found again by a program", "human_reviewed": "Read and confirmed by a person",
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
FATES = {"eligible": "Pass every rule for a question", "stopped": "Stopped by a rule", "shown_side_by_side": "Of a kind that is shown side by side, never decided",
         "not_asked": "Of a kind that is decided, with no question asked"}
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
    "SEX_OTHER": "for the other sex", "SPECIMEN_DIFFERS": "measured in another material", "SOURCE_SUPERSEDED": "a later version exists",
}
JSON_COLUMNS = {
    "measure": ("loinc", "never_convert_to", "aliases"), "source": ("countries_of_collection", "jurisdiction", "relations", "rights"),
    "evidence": ("locator", "low_ci", "high_ci", "context", "stage", "stated_by", "derivation", "verification", "ai_review", "human_review", "reasons"),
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


def table(head, rows, caption=None, ident=None, cls="box"):
    """A table in its own scrolling box. `rows` are lists of cells; a cell that starts with <th or <td is kept."""
    def cells(row):
        return "".join(c if c.startswith(("<th", "<td")) else f"<td>{c}</td>" for c in row)
    top = f"<caption>{caption}</caption>" if caption else ""
    head_html = "".join(h if h.startswith("<th") else f'<th scope="col">{h}</th>' for h in head)
    body = "\n".join(f"<tr>{cells(r)}</tr>" for r in rows)
    label = (f' id="{ident}"' if ident else "") + (' class="wide"' if len(head) >= 4 and "cards" not in cls else "")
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
    first = [("signed", "signed", STATES["signed"][0])] if with_signed_pair else [(s, "signed", STATES[s][0]) for s in ("selected", "multiple_contextual")]
    return first + [(s, STATES[s][1], STATES[s][0]) for s in ("machine_candidate", "conflict", "insufficient_evidence", "not_applicable", "not_evaluated", "withdrawn")]


# ---- words for a value


def value_words(row):
    low, high, unit = row["low"], row["high"], esc(row["unit"])
    if row["form"] == "two_sided":
        return f'<span class="val">{esc(low)} to {esc(high)}</span> {unit}'
    if row["form"] == "point":
        return f'<span class="val">{esc(low if low is not None else high)}</span> {unit}'
    bound, included, words = (high, row["high_included"], ("below", "or below", "up to")) if row["form"] == "upper_only" else (low, row["low_included"], ("above", "or above", "from"))
    if included is None:
        return f'{words[2]} <span class="val">{esc(bound)}</span> {unit} <span class="soft">(limit inside or not: unknown)</span>'
    return f'<span class="val">{esc(bound)}</span> {unit} {words[1]}' if included else f'{words[0]} <span class="val">{esc(bound)}</span> {unit}'


def age_words(row):
    if row["age_state"] == "all":
        return "all ages"
    if row["age_state"] != "stated":
        return "age not reported" if row["age_state"] == "not_reported" else "age unknown"
    start, end, unit = row["age_from"], row["age_to"], row["age_unit"]
    if start is not None and end is not None:
        return f"{start} to {end} {unit}"
    return f"from {start} {unit}" if start is not None else f"up to {end} {unit}"


def who_words(row):
    sex = {"female": "women", "male": "men", "all": "women and men", "not_reported": "sex not reported", "unknown": "sex unknown", "not_applicable": "sex does not apply"}[row["sex"]]
    context = "".join(f'; {"without" if c["negated"] else "with"} {esc(c["words"])}' for c in row["context"])
    return f"{sex}, {esc(age_words(row))}{context}"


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
    return f'<a href="{esc(source["url"])}">{esc(source["title"])}</a><span class="why">{esc("issuer not reported" if source["issuer"] == "not_reported" else source["issuer"])} · {esc(SOURCE_TYPES[source["type"]])} · {esc(places)}</span>'


# ---- the pages


def page_index(release):
    cov = release["coverage"]
    head = cov["headline"]
    signed = lookup(cov, "signed.decisions.value")
    signed_words = "Nobody has signed any of them yet." if signed == 0 else f"A person has signed {number(cov, 'signed.decisions.value')} of the decisions."
    names = {m["id"]: m for m in cov["markers"]}
    grid = []
    for i, line in enumerate(cov["overview"]):
        if i % len(REGIONS) == 0:
            members = names[line["marker_id"]]["measure_ids"]
            links = " · ".join(f'<a href="marker-{esc(m)}.html">{esc(release["measures"][m]["name"])}</a>' for m in members)
            grid.append([row_head(links)])
        why = esc(reason_words(cov, line["reason"], short=True)) if line["reason"] else esc(", ".join(KINDS[k].lower() for k in line["kinds_with_result"]))
        grid[-1].append(f'<td data-label="{esc(REGIONS[line["region"]])}">{state(line["state"], why)}</td>')
    reasons = head["pairs_by_reason"]["reasons"]
    reason_bars = bars(cov, [reason_bar(cov, code, f"headline.pairs_by_reason.reasons.{code}") for code in reasons],
                       head["pairs_by_reason"]["of"])
    legend = "".join(f'<div><dt>{state(name)}</dt><dd>{esc(STATES[name][2])}</dd></div>' for name in ("machine_candidate", "selected", "conflict", "insufficient_evidence", "not_applicable"))
    outcomes = []
    for key, item in cov["outcomes"].items():
        by = f'<span class="why">computed by {esc(item["computed_by"])}; not known to this page</span>' if "computed_by" in item else ""
        outcomes.append([row_head(key), f'{esc(item["what"].capitalize())}{by}', num_cell(of(cov, f"outcomes.{key}"))])
    return "Where we are", "The markers of the first set in four regions: which have a result, which do not, and why.", f"""
<section>
<p class="lead">{of(cov, "headline.markers_with_result")} markers have a result in at least one region. {signed_words}</p>
<p>A result means: for at least one kind of value, the rules name the values of one source. <b>{esc(STATES["machine_candidate"][0])}</b> means that a program found the numbers in the original file and that every rule a program can check passes. No person with medical training has read them.</p>
<div class="tiles">
<div class="tile"><span class="v">{number(cov, "headline.pairs_with_result.value")} <small>of {number(cov, "headline.pairs_with_result.of")}</small></span><span class="l">pairs of marker and region with a result</span></div>
<div class="tile"><span class="v">{number(cov, "signed.decisions.value")} <small>of {number(cov, "signed.decisions.of")}</small></span><span class="l">results signed by a person</span></div>
<div class="tile"><span class="v">{number(cov, "evidence.verified")} <small>of {number(cov, "evidence.of")}</small></span><span class="l">stored values that a program found again in the original</span></div>
<div class="tile"><span class="v">{number(cov, "outcomes.O2.value")} <small>of {number(cov, "outcomes.O2.of")}</small></span><span class="l">questions with a stated answer, also when the answer is "no result yet"</span></div>
</div>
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
{table(["#", "What is counted", '<th scope="col" class="num">Value</th>'], outcomes, "Outcomes O1 to O11")}
</section>"""


def cell_block(cov, index, label):
    c = cov["cells"][index]
    why = esc(reason_words(cov, next((r for r in c["reasons"] if r != "REVIEW_MISSING"), c["reasons"][0]), short=True)) if c["reasons"] else None
    ages = "; ages " + ", ".join(f'{a["from"]} to {a["to"]}' if a["to"] is not None else f'from {a["from"]}' for a in c["ages_covered"]) if c["ages_covered"] else ""
    return (f'<div>{esc(label)}{state(c["state"], why)}<span class="why">values of this kind: {number(cov, f"cells.{index}.rows")}; '
            f'found again by a program: {number(cov, f"cells.{index}.rows_verified")}{esc(ages)}; {esc(SEARCH[c["search"]])}</span></div>')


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
            same = all(cov["cells"][female][k] == cov["cells"][male][k] for k in ("state", "reasons", "rows", "rows_verified", "ages_covered"))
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
    cells = [f'{value_words(row)}{quote}', f'{esc(KINDS[row["kind"]])}{label}', who_words(row), source_words(release, row["source_id"]),
             f'{esc(STATUS[row["status"]])}<span class="why">{esc(THROUGH[row["through"]])}; {place_words(row)}</span>{reasons}']
    if with_measure:
        cells.insert(0, row_head(f'<a href="marker-{esc(row["measure_id"])}.html">{esc(release["measures"][row["measure_id"]]["name"])}</a>'))
    return cells


EVIDENCE_HEAD = ["Value", "Kind", "For whom", "Who says it", "State of the row"]


def page_marker(release, measure_id):
    cov = release["coverage"]
    measure = release["measures"][measure_id]
    rows = [r for r in release["evidence"] if r["measure_id"] == measure_id]
    decisions = [d for d in release["decisions"] if d["scope"]["measure_id"] == measure_id]
    by_id = {r["id"]: r for r in rows}
    decided = []
    pairs = {}
    for d in decisions:
        pairs.setdefault((d["scope"]["kind"], d["scope"]["region"]), []).append(d)
    for kind in DECIDED:
        for region in REGIONS:
            group = pairs.get((kind, region), [])
            same = len(group) == 2 and all(group[0][k] == group[1][k] for k in ("state", "reasons", "caveats", "selected_evidence_ids"))
            for d in group[:1] if same else group:
                whom = "women and men" if same else "women" if d["scope"]["sex"] == "female" else "men"
                chosen = "".join(f'<div>{value_words(by_id[i])} <span class="soft">{esc(age_words(by_id[i]))}</span></div>' for i in d["selected_evidence_ids"] if i in by_id)
                who = "".join(f'<span class="why">{esc(release["sources"][s]["title"])}</span>' for s in d["selected_source_ids"] if s in release["sources"])
                ids = "".join(f'<span class="why id">{esc(x["id"])}</span>' for x in (group if same else [d]))
                decided.append([row_head(f'{esc(KINDS[kind])}<span class="why">{esc(REGIONS[region])}, {whom}</span>'), state(d["state"]),
                                chosen + who or '<span class="soft">nothing chosen</span>', f'{reasons_summary(cov, d["reasons"] + d["caveats"])}{ids}'])
    voices = []
    for voice, words in VOICES:
        mine = [r for r in rows if release["sources"][r["source_id"]]["voice"] == voice and not r["stage"] and r["kind"] != "stated_optimal"]
        if mine:
            voices.append(f"<h3>{esc(words)}</h3>\n" + table(EVIDENCE_HEAD, [evidence_row(release, r) for r in mine], f"{esc(measure['name'])}: values stated by {esc(words.lower())}"))
    steps = sorted((r for r in rows if r["stage"]), key=lambda r: (r["source_id"], r["stage"]["order"], r["id"]))
    step_rows = [[row_head(f'{r["stage"]["order"]}. {esc(r["stage"]["name"])}<span class="why">{esc(r["stage"]["stage_kind"].replace("_", " "))}</span>')] + evidence_row(release, r) for r in steps]
    optimal = [r for r in rows if r["kind"] == "stated_optimal"]
    optimal_rows = [[row_head(f'{esc(r["stated_by"]["name"])}<span class="why">{esc(r["stated_by"]["role"])}</span>' if r["stated_by"] else "name not stored")] + evidence_row(release, r) for r in optimal]
    runs = [run for run in release["runs"] if any(i["evidence_id"] in by_id for i in run["inputs"])]
    body = f"""
<section>
<p>{esc(measure["name"])}, shown in {esc(measure["unit"])}. Every value that is stored, side by side, with who says it and for whom; then what the rules give for each question. Nothing is averaged and nothing is hidden.</p>
<p class="soft small">Measure <span class="id">{esc(measure_id)}</span> · <a href="coverage.html#{esc(measure_id)}">its line on the page Coverage</a></p>
</section>
<section>
<h2>What the rules give</h2>
<p class="soft">One line for each kind of value and region; women and men are on one line when the answer is the same. The reasons are those of the rules; below them is the id of each decision.</p>
{table(["Question", "State", "Chosen values", "Reasons"], decided, f"{esc(measure['name'])}: decisions") if decided else '<p class="soft">No question is asked for this measure.</p>'}
</section>
<section>
<h2>Every value, by who says it</h2>
<p class="soft">The order is official bodies, research, experts, laboratories: an order of voices, not a verdict.</p>
{chr(10).join(voices) if voices else '<p class="soft">No value is stored for this measure.</p>'}
</section>
<section>
<h2>Steps between normal and disease</h2>
{table(["Step"] + EVIDENCE_HEAD, step_rows, f"{esc(measure['name'])}: steps, by source") if step_rows else '<p class="soft">No step of a scale is stored for this measure.</p>'}
</section>
<section>
<h2>Optimal values, by name</h2>
<p class="soft">What a named person or body holds to be best. No choice is made among them.</p>
{table(["Who"] + EVIDENCE_HEAD, optimal_rows, f"{esc(measure['name'])}: optimal values by name") if optimal_rows else '<p class="soft">No optimal value by name is stored for this measure.</p>'}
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
    return table(["Method", "Status", "Lower limit", "Upper limit"], rows, caption)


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
{table(["Marker"] + EVIDENCE_HEAD, [evidence_row(release, r, True) for r in first], "Every stored value of the first set", "rows")}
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
<p class="lead">{number(cov, "stops.by_fate.stopped")} of {number(cov, "stops.of")} stored values of the first set are stopped by a rule. {number(cov, "stops.by_fate.eligible")} pass every rule for a question.</p>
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
    signed = (f'Signed by a person: {of(cov, "signed.decisions")} results, {of(cov, "signed.evidence")} stored values. '
              f'Everything else was at most checked by a program.')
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
