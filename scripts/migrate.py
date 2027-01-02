#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Package B of docs/PLAN.md: the old catalog and LifeFrom become canonical files. No number is typed here.

    python3 scripts/migrate.py            write every file again from the inputs
    python3 scripts/migrate.py --check    write nothing; exit 1 when a file is old or a rule is broken
    python3 scripts/migrate.py --fetch    network: take LifeFrom at its fixed commit into .cache/imports/
    python3 scripts/migrate.py --loinc LoincTableCore.csv    look the LOINC codes up in a release at hand

Inputs: catalog/catalog.json, sources/, measures/, imports/PINS.json, imports/remarks.json, knowledge/stages.json,
method/rules-v2.json, research/kb-v0.3/pipeline/source_registry.csv, and .cache/imports/lifefrom-ri.csv.
Three facts are not in those files. They are recorded once in the canonical files and kept afterwards
(DECISIONS D-24): the size of a source file (from .cache/), and the property and specimen of a LOINC code
(from ``--loinc``). Standard library only; no clock; no network without ``--fetch``.
"""

import argparse
import ast
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

import brlib

ROOT = brlib.ROOT
LIFEFROM = "lifefrom-ri"
CACHED = Path(".cache/imports/lifefrom-ri.csv")
REPORT = Path("docs/migration-report.md")
FILES = {  # path under the repository -> schema
    "data/measures.jsonl": "measure",
    "data/sources/legacy.jsonl": "source",
    "data/artifacts/legacy.jsonl": "artifact",
    "data/cohorts/legacy.jsonl": "cohort",
    "data/evidence/legacy/own.jsonl": "evidence",
    "data/evidence/legacy/longevity-ranges.jsonl": "evidence",
    "data/evidence/legacy/nhanes-lab-percentiles.jsonl": "evidence",
    "data/evidence/legacy/lifefrom-ri.jsonl": "evidence",
    "data/evidence/legacy/stages.jsonl": "evidence",
}
SHORT = {"reference_interval": "ri", "population_percentiles": "pp", "decision_limit": "dl", "therapeutic_target": "tt", "context_limit": "cl",
         "critical_limit": "crit", "analytical_range": "ar", "outcome_association": "oa", "stated_optimal": "so"}
NUMBER = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
# the old voice of a source, guessed by scripts/build.py from its words, and the old authority of our own sources
TYPE_OF_LAYER = {"official": "guideline", "research": "primary_study", "opinion": "named_person", "laboratory": "laboratory_handbook", "commercial": "commercial_list"}
TYPE_OF_AUTHORITY = {"guideline": "guideline", "study": "primary_study", "dataset": "population_survey", "person": "named_person"}
# rules-v2, kind_migration, `optimal`: by the type of the source. A type that is not here cannot be told.
OPTIMAL_BY_TYPE = {"named_person": "stated_optimal", "commercial_list": "stated_optimal", "guideline": "therapeutic_target", "primary_study": "outcome_association"}
# LifeFrom: the first set only, by the crosswalk of the Knowledge Base prototype (build_evidence.py, MAP) or by the same id
LIFEFROM_SAME = {"albumin-serum": "albumin", "wbc": "white-blood-cells", "glucose-fasting": "fasting-glucose", "vitamin-d-25-oh": "vitamin-d"}
LIFEFROM_KIND = {"reference_interval": "reference_interval", "decision_limit": "decision_limit", "target": "therapeutic_target"}
LIFEFROM_TYPE = {"hospital laboratory": ("laboratory_handbook", "laboratory"), "hospital laboratory network": ("laboratory_handbook", "laboratory"), "harmonisation body": ("guideline", "official")}
# the column `country` of LifeFrom, word for word: (ISO 3166 codes, region of the issuer)
LIFEFROM_COUNTRY = {"United Kingdom": (["GB"], "OTHER"), "Germany": (["DE"], "EU"), "New Zealand": (["NZ"], "OTHER"), "United States": (["US"], "US"),
                    "Nordic countries (DK FI IS NO SE)": (["DK", "FI", "IS", "NO", "SE"], "EU")}
CROWN = "Crown copyright (Health New Zealand | Te Whatu Ora), reproduced by lab-reference-ranges under its terms with acknowledgement"
# `mild` and `high` do not say which of the other three kinds of step it is: the row then says band_of_a_scale, the widest word, and KIND_TO_BE_READ
STAGE_KIND = {"disease": "disease", "normal": "normal"}
BOTH_SEXES = re.compile(r"男/女|men and women|women and men|both sexes|males and females|females and males", re.IGNORECASE)
LOINC_PROPERTY = {"MCnc": "mass_concentration", "SCnc": "substance_concentration", "CCnc": "catalytic_activity", "NCnc": "number_concentration"}
DROPPED = [
    ("own row", "meaning, note, checked_on, checked_how", "they stay in rows/blood.json"),
    ("own row", "quote, for a source whose terms do not allow a quotation", "DECISIONS D-16; the words stay in rows/blood.json"),
    ("own source", "the old hash `null` of a web page", "no artifact is written for it; package C takes the page and its hash"),
    ("longevity-ranges row", "note, read_on, every address after the first", "they stay in imports/longevity-ranges.json"),
    ("nhanes-lab-percentiles row", "middle (the median) and flags", "the shape has no field for them; they stay in imports/nhanes-lab-percentiles.json"),
    ("LifeFrom row", "analyte_printed, age_printed, unit_normalised, the values in a common unit, document version, page, archive hash and archive address",
     "they stay in the file at its fixed commit; `legacy_id` is the SHA-256 of the line"),
    ("step", "quote, note", "the rights of these sources were not checked; the words stay in knowledge/stages.json"),
    ("measure", "group, comparable, wave", "the shape has no field for them; they stay in measures/measures.json"),
]


class Stop(Exception):
    """An input is missing or is not the one we fixed."""


def slug(words):
    return re.sub(r"[^a-z0-9]+", "-", str(words).lower()).strip("-")


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def raw_hash(row):
    """SHA-256 of a row of a JSON input, keys sorted, no white space."""
    return sha(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def age_of(start, end):
    """A missing age is not_reported, never adult. Nobody told us whether a limit is included."""
    if start is None and end is None:
        return {"state": "not_reported", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}
    return {"state": "stated", "from": None if start is None else str(start), "from_included": None, "to": None if end is None else str(end), "to_included": None, "unit": "years"}


def age_words(age):
    if age["state"] != "stated":
        return "agenr"
    if age["from"] and age["to"]:
        return f"{age['from']}-{age['to']}"
    return f"{age['from']}plus" if age["from"] else f"upto{age['to']}"


def bounds(low, high, low_included, high_included):
    """(fields, reasons), or the reason why the row cannot be a record."""
    for value in (low, high):
        if value is not None and not NUMBER.match(value):
            return None, "BOUND_NOT_A_NUMBER"
    if low is None and high is None:
        return None, "NO_BOUND"
    if low is not None and high is not None and not brlib.D(low) < brlib.D(high):
        return None, "LOW_NOT_BELOW_HIGH"
    low_included = None if low is None else low_included
    high_included = None if high is None else high_included
    unknown = (low is not None and low_included is None) or (high is not None and high_included is None)
    form = "two_sided" if low is not None and high is not None else "upper_only" if low is None else "lower_only"
    return {"form": form, "low": low, "low_included": low_included, "high": high, "high_included": high_included}, ["BOUND_INCLUSION_UNKNOWN"] if unknown else []


# DECISIONS D-31: sources of the old catalog that are a summary of another document. Words, no number.
# esc-lipids-2025 is the two-page "10 commandments" by the chairs of the task force, not the focused update itself.
# ws-t-404-9-2026 was read in a copy on another site, not compared with the file of the National Health Commission.
SECONDARY = {"esc-lipids-2025": [{"type": "summary_of", "target": "esc-eas-dyslipidaemias-update-2025"}],
             "ws-t-404-9-2026": [{"type": "copy_of", "target": "ws-t-404-9-2026"}]}
# Facts of a source of the old catalog that were read in its file since: each is found again at the place named in
# the proofs of data/extraction/<source>.json ("date and DOI of the paper"; "published and in force").
READ_IN_THE_FILE = {
    "esc-lipids-2025": {"published": "2026-02-07", "doi": "10.1093/eurheartj/ehaf919"},
    "ws-t-404-9-2026": {"published": "2026-05-25", "status": "in_force"},
}


def evidence(**fields):
    base = {"revision": 1, "supersedes": None, "artifact_id": None, "cohort_id": None, "stratum_id": None, "locator": None, "quote": None,
            "quantile_low": None, "quantile_high": None, "low_ci": None, "high_ci": None, "context": [], "use_notes": [], "purpose": None, "stage": None, "stated_by": None, "endpoint": None,
            "derivation": {"type": "source_assertion", "parents": [], "factor": None, "factor_source": None},
            "status": "imported_unverified", "verification": None, "ai_review": None, "human_review": None, "reasons": []}
    return {**base, **fields}


def source(**fields):
    base = {"doi": None, "pmid": None, "published": None, "status": "unknown", "superseded_by": None, "countries_of_collection": [], "jurisdiction": [],
            "relations": [], "disclosures": None, "registry_id": None}
    return {**base, **fields}


def rights(licence, redistribution, quote_allowed, terms_url=None):
    return {"licence": licence, "redistribution": redistribution, "quote_allowed": quote_allowed, "terms_url": terms_url, "checked_on": None}


def cohort(**fields):
    base = {"countries": [], "recruitment_years": None, "sampling": "not_reported", "health_definition": "not_reported", "exclusions": "not_reported", "n_total": None,
            "n_unit": None, "fasting": "not_reported", "specimen": "not_reported", "assay": {"method": None, "platform": None, "traceable_to": None}, "population_descriptors": []}
    return {**base, **fields}


def kind_of(old, source_type, rules):
    """(kind, reasons) by the table kind_migration of the rules."""
    table = rules["kind_migration"]
    if table.get(old) in rules["kinds"]:
        return table[old], []
    if old == "optimal" and source_type in OPTIMAL_BY_TYPE:
        return OPTIMAL_BY_TYPE[source_type], []
    return ("stated_optimal", ["KIND_TO_BE_READ"]) if old == "optimal" else (None, [])


def stated_by(kind, said_by, source_type):
    return {"name": said_by, "role": source_type.replace("_", " ")} if kind == "stated_optimal" else None


class Out:
    """What a run gives: records by file, one fate for each old row, and what the report says."""

    def __init__(self):
        self.files = {path: [] for path in FILES}
        self.sources, self.cohorts = {}, {}
        self.fates = []  # (origin, old state, old kind, legacy_id, fate, new kind)
        self.lines = []  # (origin, old id or hash, name of the row, reason, words)
        self.words = Counter()  # (origin, field, old word, new word)
        self.doubts = []  # (what, name of the row, words)
        self.steps = []  # (name of the step, fate)

    def add_source(self, record):
        old = self.sources.setdefault(record["id"], record)
        if old != record:
            raise Stop(f"two different sources want the id {record['id']}")

    def keep(self, path, record, origin, state, kind):
        self.files[path].append(record)
        self.fates.append((origin, state, kind, record["legacy_id"], path, record["kind"]))

    def leave(self, origin, state, kind, legacy_id, name, reason, words):
        self.fates.append((origin, state, kind, legacy_id, f"report: {reason}", None))
        self.lines.append((origin, legacy_id, name, reason, words))


def registry_ids(text):
    """Address -> id in the register of sources of the Knowledge Base. Only an equal address counts."""
    return {r["url"]: r["source_id"] for r in csv.DictReader(io.StringIO(text))}


# ---- our own rows ----

def own_type(old):
    if old["authority"] == "standard":
        return "harmonised_multicentre_study" if len(old["countries"]) > 1 else "national_standard"
    return TYPE_OF_AUTHORITY[old["authority"]]


def own_sources(inp, out, rows):
    days = {}
    for r in rows:
        days[r["source"]] = max(days.get(r["source"], ""), r["checked_on"])
    for name, old in sorted(inp["sources"].items()):
        doi = old["url"].removeprefix("https://doi.org/") if old["url"].startswith("https://doi.org/") else None
        public = old["terms"].startswith("official standard")
        out.add_source(source(id=name, title=old["title"], issuer=old["body"], type=own_type(old), voice=old["layer"], url=old["url"], doi=doi,
                              published=str(old["year"]) if old["year"] else None, issuer_region={"INT": "WORLD"}.get(old["region"], old["region"]),
                              jurisdiction=sorted(old["countries"]), independence_cluster=name, rights=rights(old["terms"], "facts_and_locator", public),
                              registry_id=inp["registry"].get(old["url"])))
        if old["sha256"] is None or name not in days:
            continue
        ident = f"{name}@{old['sha256'][:12]}"
        size = inp["sizes"].get(name) or (inp["recorded"]["artifacts"].get(ident) or {}).get("bytes")
        if not size:
            raise Stop(f"{name}: the size of the file is not recorded and .cache/{name}.{old['format']} is not there: run python3 scripts/sources.py")
        scanned = all(r["evidence"]["how"] == "image" for r in rows if r["source"] == name)
        out.files["data/artifacts/legacy.jsonl"].append(
            {"id": ident, "source_id": name, "url": old["file"], "mirror_url": old.get("mirror"), "format": "pdf_scanned" if scanned and old["format"] == "pdf" else old["format"],
             "sha256": old["sha256"], "bytes": size, "stable": True, "retrieved_on": days[name], "version_label": None, "text_sha256": None, "extractor": None,
             "committed": False, "supersedes": None})


def own_row(r, old, rules):
    """One row of rows/ -> (record, None) or (None, reason)."""
    kind, reasons = kind_of(r["kind"], own_type(old), rules)
    if kind is None:
        return None, "KIND_NOT_IN_THE_TABLE"
    fields, more = bounds(r["low"], r["high"], r.get("low_included"), r.get("high_included"))
    if fields is None:
        return None, more
    image = r["evidence"]["how"] == "image"
    table = r["where"] if r["where"].lower().startswith("table") else None
    kind_type = "scanned_page" if image else "html_text" if old["format"] == "html" else "pdf_text"
    locator = {"type": kind_type, "page": r["evidence"].get("page"), "table": table, "row": None, "column": None, "pattern": r["evidence"].get("pattern")}
    sex = r["sex"] if r["sex"] != "any" else "all" if BOTH_SEXES.search(r["quote"]) else "not_reported"
    head = f"{r['measure']}-{r['source']}-{r['kind'].replace('_', '-')}"
    stratum = r["id"].removeprefix(head).strip("-") if r["id"].startswith(head) else slug(r["id"])
    return evidence(
        id=f"{r['measure']}.{r['source']}.{SHORT[kind]}.{stratum or 'all'}", measure_id=r["measure"], source_id=r["source"],
        artifact_id=f"{r['source']}@{old['sha256'][:12]}" if old["sha256"] else None, through="own", legacy_id=r["id"], locator=locator,
        quote=r["quote"] if old["terms"].startswith("official standard") else None, kind=kind, kind_source_label="not_stated", **fields, unit=r["unit"],
        sex=sex, age=age_of(r["age_from"], r["age_to"]), context=[{**c, "negated": False} for c in r["applies_when"]],
        reasons=reasons + more + ["SCANNED_PAGE_ONE_READER" if image else "LOCATOR_TO_BE_WRITTEN"]), None


# ---- the two projects imported in the old catalog ----

def dataset_source(inp, out, name):
    pin = inp["pins"][name]
    out.add_source(source(id=name, title=pin["title"], issuer=pin["by"], type="compiled_dataset", voice="research", url=pin["home"], published=pin["date"],
                          issuer_region="OTHER", independence_cluster=name, rights=rights(pin["licence"], "open", True, pin["home"]),
                          registry_id=inp["registry"].get(pin["home"])))
    if "bytes" in pin and "retrieved_on" in pin:
        repo = pin["home"].removeprefix("https://github.com/")
        out.files["data/artifacts/legacy.jsonl"].append(
            {"id": f"{name}@{pin['sha256'][:12]}", "source_id": name, "url": f"https://raw.githubusercontent.com/{repo}/{pin['commit']}/{pin['path']}", "mirror_url": None,
             "format": pin["path"].rpartition(".")[2], "sha256": pin["sha256"], "bytes": pin["bytes"], "stable": True, "retrieved_on": pin["retrieved_on"],
             "version_label": pin["commit"], "text_sha256": None, "extractor": None, "committed": False, "supersedes": None})


def longevity_row(r, rules, remarks):
    """One row of longevity-ranges as it is in the old catalog -> (record, source, cohort or None), or (None, reason, None)."""
    source_type = TYPE_OF_LAYER[r["layer"]]
    kind, reasons = kind_of(r["kind"], source_type, rules)
    if kind is None:
        return None, "KIND_NOT_IN_THE_TABLE", None
    sign = r.get("label")  # lt, lte: below this the value is abnormal; gt, gte: above it
    fields, more = bounds(r["low"], r["high"], {"gte": True, "gt": False}.get(sign), {"lte": True, "lt": False}.get(sign))
    if fields is None:
        return None, more, None
    name = "longevity-ranges"
    source_id = f"lr-{slug(r['said_by'])[:40].strip('-')}-{sha(r['said_by'])[:6]}"
    found = source(id=source_id, title=r["said_by"], issuer="not_reported", type=source_type, voice=r["layer"], url=r["url"], issuer_region="OTHER",
                   independence_cluster=name, relations=[{"type": "imported_through", "target": name}],
                   rights=rights("unknown for the work itself; the quotation is published by longevity-ranges under CC BY 4.0", "unknown", True))
    age = age_of(r["age_from"], r["age_to"])
    sex = r["sex"] if r["sex"] in ("female", "male") else "not_reported"
    ancestry = r.get("ancestry") or "all"
    stratum = "-".join(filter(None, [{"not_reported": "nr"}.get(sex, sex), age_words(age), ancestry if ancestry != "all" else None, sign]))
    people = None
    if ancestry != "all":
        people = cohort(id=f"{source_id}:{ancestry}", source_id=source_id, label=f"People that longevity-ranges describes as {ancestry}",
                        population_descriptors=[{"taxonomy": "ancestry, in the words of longevity-ranges", "value": ancestry}], strata=[])
    derived = not r["bounds_in_quote"]
    said = any(all(r.get(k) == remark[k] for k in ("through", "measure", "kind", "low", "high")) for remark in remarks)
    runs = sorted({remark["found_by"] for remark in remarks if all(r.get(k) == remark[k] for k in ("through", "measure", "kind", "low", "high"))})
    record = evidence(
        id=f"{r['measure']}.{source_id}.{SHORT[kind]}.{stratum}", measure_id=r["measure"], source_id=source_id, cohort_id=people and people["id"],
        through=name, legacy_id=raw_hash(r), quote=r["quote"] or None, kind=kind, kind_source_label=", ".join(filter(None, [r["basis"], sign])), **fields,
        unit=r["unit"], sex=sex, age=age, stated_by=stated_by(kind, r["said_by"], source_type),
        derivation={"type": "read_from_quotation" if derived else "source_assertion", "parents": [], "factor": None, "factor_source": None},
        ai_review={"consensus": "disagreement", "run_ids": runs} if said else None,
        reasons=reasons + more + (["BOUND_DERIVED_FROM_QUOTATION"] if derived else []))
    return record, found, people


def nhanes_row(r, pin):
    """One row of nhanes-lab-percentiles as it is in the old catalog -> (record, source, cohort), or (None, reason, None)."""
    fields, more = bounds(r["low"], r["high"], None, None)
    if fields is None or r["kind"] != "population_percentiles":
        return None, more if fields is None else "KIND_NOT_IN_THE_TABLE", None
    name = "nhanes-lab-percentiles"
    source_id = f"nhanes-{slug(r['cycles'])}"
    found = source(id=source_id, title=f"NHANES {r['cycles']}, as counted by {pin['title']}", issuer=pin["by"], type="population_survey", voice="research", url=pin["home"],
                   issuer_region="US", countries_of_collection=["US"], independence_cluster=name, relations=[{"type": "imported_through", "target": name}],
                   rights=rights(pin["licence"], "open", True, pin["home"]))
    age = age_of(r["age_from"], r["age_to"])
    stratum = f"{r['sex']}-{age_words(age)}"
    years = [int(y) for y in re.findall(r"[0-9]{4}", r["cycles"])]
    people = cohort(id=f"{source_id}:{r['measure']}", source_id=source_id, label=f"NHANES {r['cycles']}, people with a value of {r['measure']}", countries=["US"],
                    recruitment_years={"from": min(years), "to": max(years)} if years else None,
                    health_definition=f"the people that {pin['title']} calls its reference population; its definition was not read by us", n_unit="people",
                    strata=[{"id": stratum, "sex": r["sex"], "age": age, "n": r["people"]}])
    record = evidence(id=f"{r['measure']}.{source_id}.pp.{stratum}", measure_id=r["measure"], source_id=source_id, cohort_id=people["id"], stratum_id=stratum, through=name,
                      legacy_id=raw_hash(r), kind="population_percentiles", kind_source_label="p2_5 to p97_5", **fields, unit=r["unit"], quantile_low="0.025",
                      quantile_high="0.975", sex=r["sex"], age=age, reasons=more)
    return record, found, people


def old_catalog(inp, out):
    rows = inp["catalog"]["rows"]
    own = [r for r in rows if r["through"] == "own"]
    own_sources(inp, out, own)
    for name in sorted({r["through"] for r in rows} - {"own"}):
        dataset_source(inp, out, name)
    for r in rows:
        origin, state = r["through"], r["state"].partition(":")[0]
        if origin == "own":
            record, reason = own_row(r, inp["sources"][r["source"]], inp["rules"])
            legacy, name, found, people = r["id"], r["id"], None, None
        else:
            legacy, name = raw_hash(r), f"{r['measure']}, {r['kind']}, {r['low']} to {r['high']} {r['unit']}"
            if origin == "longevity-ranges":
                record, found, people = longevity_row(r, inp["rules"], inp["remarks"])
            elif origin == "nhanes-lab-percentiles":
                record, found, people = nhanes_row(r, inp["pins"][origin])
            else:
                record, found, people = None, "ORIGIN_NOT_KNOWN", None
            reason = found if record is None else None
        if record is None:
            out.leave(origin, state, r["kind"], legacy, name, reason, json.dumps({k: r.get(k) for k in ("measure", "kind", "low", "high", "unit", "sex")}, ensure_ascii=False))
            continue
        if found:
            out.add_source(found)
        if people:
            if not people["strata"]:  # a cohort known only by a descriptor: one stratum for each row
                record["stratum_id"] = record["id"].rpartition(".")[2]
                people["strata"] = [{"id": record["stratum_id"], "sex": record["sex"], "age": record["age"], "n": None}]
            kept = out.cohorts.setdefault(people["id"], people)
            if kept is not people:
                kept["strata"] += [s for s in people["strata"] if s not in kept["strata"]]
        if r["sex"] == "any":
            out.words[(origin, "sex", "any", record["sex"])] += 1
        if r["age_from"] is None and r["age_to"] is None:
            out.words[(origin, "age", "none (the old page wrote adults)", "not_reported")] += 1
        unit = inp["measures"][r["measure"]]["unit"]
        if r["unit"] != unit:
            out.doubts.append(("unit", record["id"], f"{origin}: {r['measure']} is printed in {r['unit']}; the catalog shows it in {unit}"))
        if record["ai_review"]:
            out.doubts.append(("remark", record["id"], r["state"]))
        out.keep(f"data/evidence/legacy/{origin}.jsonl", record, origin, state, r["kind"])


# ---- LifeFrom lab-reference-ranges ----

def lifefrom_rows(raw):
    """[(SHA-256 of the line, row)]. A line is a row: the file has no line break inside a field."""
    lines = raw.decode("utf-8-sig").splitlines()
    rows = list(csv.DictReader(lines))
    if len(rows) != len(lines) - 1:
        raise Stop("LifeFrom: a field holds a line break, so a line is not a row")
    return [(sha(line), row) for line, row in zip(lines[1:], rows)]


def printed_numbers(words):
    return {brlib.D(n) for n in re.findall(r"[0-9]+(?:\.[0-9]+)?", words.replace(",", "."))}


def lifefrom_age(r):
    """Only a limit whose number is in the printed words. The 18 that LifeFrom writes for `adult` is not printed."""
    printed = set(re.findall(r"[0-9]+", r["age_printed"]))
    start, end = (r[k] if r[k] in printed else None for k in ("age_min_years", "age_max_years"))
    return age_of(start, end), [k for k in ("age_min_years", "age_max_years") if r[k] and r[k] not in printed]


def lifefrom_row(legacy, r, first_set, rules):
    """One row of LifeFrom -> (record, None) or (None, reason). The cohort is added by the caller."""
    kind = LIFEFROM_KIND.get(r["interval_kind"])
    if kind is None:
        return None, "KIND_NOT_IN_THE_TABLE"
    reasons = [] if rules["kind_migration"].get(r["interval_kind"]) == kind else ["KIND_TO_BE_READ"]  # `target` is not in the table of the rules
    low, high = r["low"] or None, r["high"] or None
    sign = re.fullmatch(r"\s*([<>≤≥])\s*([0-9]+(?:[.,][0-9]+)?)\s*", r["range_as_printed"])
    one = sign and (low is None) != (high is None) and brlib.D(sign[2].replace(",", ".")) == brlib.D(low or high)
    fields, more = bounds(low, high, {">": False, "≥": True}.get(sign[1]) if one else None, {"<": False, "≤": True}.get(sign[1]) if one else None)
    if fields is None:
        return None, more
    slug_ = r["marker_slug"]
    measure = slug_ if slug_ in first_set else LIFEFROM_SAME[slug_] if LIFEFROM_SAME.get(slug_) in first_set else f"lifefrom-{slug_}"
    source_id = f"lifefrom-{slug(r['source_id'])}"
    derived = any(brlib.D(b) not in printed_numbers(r["range_as_printed"]) for b in (low, high) if b is not None)
    age, _ = lifefrom_age(r)
    return evidence(
        id=f"{measure}.{source_id}.{SHORT[kind]}.{slug(r['row_id'])}", measure_id=measure, source_id=source_id, stratum_id=slug(r["row_id"]), through=LIFEFROM,
        legacy_id=legacy, quote=r["range_as_printed"] or None, kind=kind, kind_source_label=": ".join(filter(None, [r["interval_kind"], r["kind_note"]])), **fields,
        unit=r["unit_printed"], sex={"M": "male", "F": "female"}.get(r["sex"], "not_reported"), age=age,
        derivation={"type": "read_from_quotation" if derived else "source_assertion", "parents": [], "factor": None, "factor_source": None},
        reasons=reasons + more + (["BOUND_DERIVED_FROM_QUOTATION"] if derived else [])), None


def lifefrom(inp, out, first_set):
    if inp["lifefrom"] is None:
        raise Stop(f"{CACHED} is not there: run python3 scripts/migrate.py --fetch (network)")
    pin = inp["pins"][LIFEFROM]
    if sha(inp["lifefrom"]) != pin["sha256"]:
        raise Stop(f"{CACHED} is not the file fixed in imports/PINS.json")
    dataset_source(inp, out, LIFEFROM)
    keys, measures = {}, {}
    for legacy, r in lifefrom_rows(inp["lifefrom"]):
        record, reason = lifefrom_row(legacy, r, first_set, inp["rules"])
        if record is None:
            out.leave(LIFEFROM, "lifefrom", r["interval_kind"], legacy, r["row_id"], reason, f"{r['marker_slug']}: {r['range_as_printed']} {r['unit_printed']}")
            continue
        codes, region = LIFEFROM_COUNTRY[r["country"]]
        kind, voice = LIFEFROM_TYPE[r["organisation_type"]]
        licence = CROWN if r["country"] == "New Zealand" else "unknown for the document itself; the limits are published by lab-reference-ranges under CC BY 4.0"
        out.sources.setdefault(record["source_id"], source(
            id=record["source_id"], title=r["document_title"], issuer=r["lab"], type=kind, voice=voice, url=r["source_url"], issuer_region=region, jurisdiction=codes,
            independence_cluster=record["source_id"], relations=[{"type": "imported_through", "target": LIFEFROM}], rights=rights(licence, "unknown", True)))
        key = (record["source_id"], r["marker_slug"], r["specimen"], r["method_or_platform"])
        if key not in keys:
            number = sum(k[:2] == key[:2] for k in keys) + 1
            keys[key] = f"{record['source_id']}:{slug(r['marker_slug'])}" + (f"-{number}" if number > 1 else "")
            out.cohorts[keys[key]] = cohort(
                id=keys[key], source_id=record["source_id"], label=f"{r['lab']}: {r['marker_name']}", fasting="fasting" if re.search(r"\bfasting\b", r["specimen"]) else "not_reported",
                specimen="not_reported" if r["specimen"] in ("", "not stated") else r["specimen"],
                assay={"method": r["method_or_platform"] or None, "platform": None, "traceable_to": None}, strata=[])
        record["cohort_id"] = keys[key]
        out.cohorts[keys[key]]["strata"].append({"id": record["stratum_id"], "sex": record["sex"], "age": record["age"], "n": None})
        if record["measure_id"].startswith("lifefrom-"):
            measures.setdefault(record["measure_id"], []).append(r)
        if r["sex"] == "all":
            out.words[(LIFEFROM, "sex", "all", "not_reported")] += 1
        _, left = lifefrom_age(r)
        if record["age"]["state"] != "stated" or left:
            took = "not_reported" if record["age"]["state"] != "stated" else f"{record['age']['from'] or ''} to {record['age']['to'] or ''}".strip()
            out.words[(LIFEFROM, "age", f"{r['age_printed']} [LifeFrom: {r['age_min_years'] or '–'} to {r['age_max_years'] or '–'}]", took)] += 1
        if record["derivation"]["type"] == "read_from_quotation":
            out.doubts.append(("printed", record["id"], f"low {r['low'] or '–'}, high {r['high'] or '–'}; printed range: {r['range_as_printed']}"))
        if r["low"] == "0":
            out.doubts.append(("zero", record["id"], f"printed range: {r['range_as_printed']}"))
        out.keep("data/evidence/legacy/lifefrom-ri.jsonl", record, LIFEFROM, "lifefrom", r["interval_kind"])
    return measures


# ---- the steps between normal and disease ----

def limit_of(words):
    """The bounds that the words of knowledge/stages.json give, before the bracket. None when the words are of another form."""
    text = words.partition(" (")[0].strip()
    n = r"([0-9]+(?:\.[0-9]+)?)"
    for pattern, take in ((rf"{n} to below {n}", lambda m: (m[1], m[2], None, False)), (rf"{n} to {n}", lambda m: (m[1], m[2], None, None)),
                          (rf"{n} or more", lambda m: (m[1], None, True, None)), (rf"below {n}", lambda m: (None, m[1], None, False)),
                          (rf"above {n}", lambda m: (m[1], None, False, None))):
        if found := re.fullmatch(pattern, text):
            return take(found)
    return None


def stage_row(r, order, measures):
    """One step -> (record, None) or (None, reason)."""
    if not r.get("source"):
        return None, "NO_SOURCE"
    if r["test"] not in measures:
        return None, "MEASURE_NOT_IN_THE_CATALOG"
    limit = limit_of(r["limit"])
    fields, more = bounds(*limit) if limit else (None, "LIMIT_WORDS_NOT_READ")
    if fields is None:
        return None, more
    kind = STAGE_KIND.get(r["kind"])
    context = [{"type": "risk_group", "code": slug(r["for_whom"])[:40].strip("-"), "words": r["for_whom"], "negated": False}] if r["for_whom"] else []
    return evidence(
        id=f"{r['test']}.{r['source']}.dl.{slug(r['step'])}", measure_id=r["test"], source_id=r["source"], through="own", legacy_id=raw_hash(r), kind="decision_limit",
        kind_source_label="not_stated", **fields, unit=r["unit"], sex="not_reported", age=age_of(None, None), context=context,
        stage={"name": r["step"], "stage_kind": kind or "band_of_a_scale", "order": order},
        reasons=([] if kind else ["KIND_TO_BE_READ"]) + more + ["LOCATOR_TO_BE_WRITTEN"]), None


def stages(inp, out):
    seen = {}
    for r in inp["stages"]["rows"]:
        name = f"{r.get('source')}, {r['test']}, {r['step']}"
        key = (r.get("source"), r["test"])
        seen[key] = seen.get(key, 0) + (r["kind"] != "normal")
        record, reason = stage_row(r, 0 if r["kind"] == "normal" else seen[key], inp["measures"])
        if record is None:
            out.steps.append((name, f"report: {reason}"))
            continue
        old = inp["stages"]["sources"][r["source"]]
        out.add_source(source(id=r["source"], title=old["document"], issuer=old["body"], type="guideline", voice="official", url=old["url"], published=str(old["year"]),
                              issuer_region={"INT": "WORLD"}.get(old["region"], old["region"]), independence_cluster=r["source"],
                              rights=rights("unknown", "unknown", False), registry_id=inp["registry"].get(old["url"])))
        out.files["data/evidence/legacy/stages.jsonl"].append(record)
        out.steps.append((name, "data/evidence/legacy/stages.jsonl"))


# ---- measures ----

def unit_words(path):
    """The table WORDS of scripts/units.py, read as text: the file is not imported, because it can open the network."""
    for node in ast.parse(Path(path).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "WORDS":
            return ast.literal_eval(node.value)
    raise Stop("scripts/units.py has no table WORDS")


def ucum_of(unit, words):
    """The UCUM code of a plain concentration, read the way scripts/units.py reads one; None for every other unit."""
    text = unit.lower()
    for word, short in words:
        text = text.replace(word, short)
    found = re.fullmatch(r"([munp]?)(g|mol)/([dm]?)l", text.strip().replace(" ", ""))
    return f"{found[1]}{found[2]}/{found[3]}L" if found else None


def loinc_table(text):
    """({code: (property, system)}, release) from LoincTableCore.csv. The release is the newest VersionLastChanged."""
    rows = list(csv.DictReader(io.StringIO(text)))
    newest = max((tuple(int(p) for p in r["VersionLastChanged"].split(".")) for r in rows if re.fullmatch(r"[0-9]+(\.[0-9]+)*", r["VersionLastChanged"])), default=None)
    if newest is None:
        raise Stop("the LOINC table names no release")
    return {r["LOINC_NUM"]: (r["PROPERTY"], r["SYSTEM"]) for r in rows}, ".".join(str(p) for p in newest)


def property_of(word):
    if word in LOINC_PROPERTY:
        return LOINC_PROPERTY[word]
    return "fraction" if word.endswith("Fr") else "ratio" if word.endswith("Rto") or word == "Ratio" else "rate" if "Rat" in word else "other"


def identity(code, inp):
    """(loinc, property, specimen): from the LOINC table at hand, else as recorded before for the same code, else unknown."""
    if code is None:
        return [], "unknown", "unknown"
    if inp["loinc"]:
        table, release = inp["loinc"]
        if code in table:
            return [{"code": code, "release": release}], property_of(table[code][0]), table[code][1] or "unknown"
        return [{"code": code, "release": "unknown"}], "unknown", "unknown"
    for old in inp["recorded"]["measures"].values():
        if [c["code"] for c in old["loinc"]] == [code]:
            return old["loinc"], old["property"], old["specimen"]
    return [{"code": code, "release": "unknown"}], "unknown", "unknown"


def measures(inp, out, first_set, imported):
    level = {name: n for n in (1, 2) for names in inp["priorities"][str(n)].values() for name in names}
    panel = {name: key for key, p in inp["panels"].items() for name in p["always"]}
    twins = [m for m in ("lipoprotein-a", "lipoprotein-a-molar") if m in inp["measures"]]
    for name, m in inp["measures"].items():
        loinc, prop, specimen = identity(m["loinc"], inp)
        out.files["data/measures.jsonl"].append(
            {"id": name, "name": m["name"], "domain": m["domain"], "panel": panel.get(name), "loinc": loinc, "property": prop, "specimen": specimen, "unit": m["unit"],
             "ucum": ucum_of(m["unit"], inp["unit_words"]), "never_convert_to": [t for t in twins if t != name] if name in twins else [], "priority": level.get(name, 3),
             "first_set": name in first_set, "aliases": []})
    for name, rows in sorted(imported.items()):
        common = sorted({r["unit_common"] for r in rows if r["unit_common"]})
        unit = common[0] if len(common) == 1 else rows[0]["unit_printed"]
        out.files["data/measures.jsonl"].append(
            {"id": name, "name": rows[0]["marker_name"], "domain": "blood", "panel": None, "loinc": [], "property": "unknown", "specimen": "unknown", "unit": unit,
             "ucum": ucum_of(unit, inp["unit_words"]), "never_convert_to": [], "priority": 3, "first_set": False, "aliases": []})


# ---- everything together ----

def unique_ids(out):
    """An id that two rows would share gets the start of its legacy_id, on every row that shares it."""
    for path, schema in FILES.items():
        if schema != "evidence":
            continue
        count = Counter(r["id"] for r in out.files[path])
        for r in out.files[path]:
            if count[r["id"]] > 1:
                r["id"] = f"{r['id']}-{r['legacy_id'][:8]}"


def account(old, out):
    """Problems: every old row has exactly one fate, and a record for each row that is not in the report."""
    problems = []
    fates = Counter(f[3] for f in out.fates)
    want = Counter(old)
    for legacy in sorted(set(want) | set(fates)):
        if want[legacy] != fates[legacy]:
            problems.append(f"{legacy}: {want[legacy]} old rows and {fates[legacy]} fates")
    kept = Counter(r["legacy_id"] for path, schema in FILES.items() if schema == "evidence" and not path.endswith("stages.jsonl") for r in out.files[path])
    told = Counter(f[3] for f in out.fates if not f[4].startswith("report: "))
    for legacy in sorted(set(kept) | set(told)):
        if kept[legacy] != told[legacy]:
            problems.append(f"{legacy}: {told[legacy]} rows said to be records and {kept[legacy]} records")
    return problems


def check(out):
    """Problems of the records themselves: schema, ids, references."""
    problems = []
    for path, schema in FILES.items():
        for r in out.files[path]:
            problems += [f"{path} {r.get('id')}: {m}" for m in brlib.errors(r, schema)]
        seen = Counter(r["id"] for r in out.files[path])
        problems += [f"{path} {name}: id used {n} times" for name, n in seen.items() if n > 1]
    rows = [r for path, schema in FILES.items() if schema == "evidence" for r in out.files[path]]
    seen = Counter(r["id"] for r in rows)
    problems += [f"evidence {name}: id used {n} times" for name, n in seen.items() if n > 1]
    known = {kind: {r["id"] for r in out.files[path]} for kind, path in (("measure", "data/measures.jsonl"), ("source", "data/sources/legacy.jsonl"),
                                                                       ("artifact", "data/artifacts/legacy.jsonl"), ("cohort", "data/cohorts/legacy.jsonl"))}
    strata = {(c["id"], s["id"]) for c in out.files["data/cohorts/legacy.jsonl"] for s in c["strata"]}
    for r in rows:
        for kind in ("measure", "source", "artifact", "cohort"):
            if r[f"{kind}_id"] is not None and r[f"{kind}_id"] not in known[kind]:
                problems.append(f"evidence {r['id']}: {kind}_id {r[kind + '_id']} is not there")
        if r["stratum_id"] is not None and (r["cohort_id"], r["stratum_id"]) not in strata:
            problems.append(f"evidence {r['id']}: stratum {r['stratum_id']} is not in its cohort")
        if r["status"] != "imported_unverified" and r["verification"] is None:
            problems.append(f"evidence {r['id']}: status {r['status']} without a verification")
    return problems


def build(inp):
    """All files from the inputs: (Out, problems)."""
    out = Out()
    first_set = set(inp["priorities"].get("first_set", []))
    old_catalog(inp, out)
    imported = lifefrom(inp, out, first_set)
    stages(inp, out)
    measures(inp, out, first_set, imported)
    unique_ids(out)
    for name, relations in SECONDARY.items():
        if name in out.sources:
            out.sources[name] = {**out.sources[name], "relations": out.sources[name]["relations"] + relations}
    for name, facts in READ_IN_THE_FILE.items():
        if name in out.sources:
            out.sources[name] = {**out.sources[name], **facts}
    out.files["data/sources/legacy.jsonl"] = list(out.sources.values())
    out.files["data/cohorts/legacy.jsonl"] = list(out.cohorts.values())
    old = [r["id"] if r["through"] == "own" else raw_hash(r) for r in inp["catalog"]["rows"]] + [legacy for legacy, _ in lifefrom_rows(inp["lifefrom"])]
    problems = account(old, out) + check(out)
    problems += [f"priorities: {name} of first_set is not a measure" for name in sorted(first_set - set(inp["measures"]))]
    return out, problems


# ---- the report ----

def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in row) + " |" for row in rows), ""]


def report(inp, out):
    fates = out.fates
    origins = list(dict.fromkeys(f[0] for f in fates))
    rows = [r for path, schema in FILES.items() if schema == "evidence" and not path.endswith("stages.jsonl") for r in out.files[path]]
    text = ["# Migration report", "", "Written by `scripts/migrate.py` (package B of [PLAN](PLAN.md)). Do not edit: run the program.", "",
            "The old catalog and LifeFrom lab-reference-ranges became evidence records. **Every record is `imported_unverified`: no number was found again in its original by the new program yet, "
            "and no person with medical training has read any value.** Nothing was filled in: what the old row does not say is `not_reported`.", "", "## Inputs", ""]
    text += table(["Input", "SHA-256"], [(name, digest) for name, digest in inp["hashes"]])
    text += ["## Every old row is accounted for", ""]
    text += table(["Origin", "Old rows", "Became one record", "Listed below with a reason"],
                  [(o, sum(f[0] == o for f in fates), sum(f[0] == o and not f[4].startswith("report: ") for f in fates), sum(f[0] == o and f[4].startswith("report: ") for f in fates)) for o in origins]
                  + [("**all**", len(fates), sum(not f[4].startswith("report: ") for f in fates), sum(f[4].startswith("report: ") for f in fates))])
    text += ["## Where the rows went", "", "For each origin, old state and old kind: the file, the new kind, and how many rows.", ""]
    went = Counter((f[0], f[1], f[2], f[4], f[5] or "–") for f in fates)
    text += table(["Origin", "Old state", "Old kind", "Fate", "New kind", "Rows"], [(*key, n) for key, n in sorted(went.items())])
    text += ["## Status and reasons of the records", ""]
    text += table(["Status", "Records"], sorted(Counter(r["status"] for r in rows).items()))
    reasons = Counter((r["through"], code) for r in rows for code in r["reasons"])
    reasons += Counter(("steps", code) for r in out.files["data/evidence/legacy/stages.jsonl"] for code in r["reasons"])
    text += table(["Origin", "Reason", "Records"], [(*key, n) for key, n in sorted(reasons.items())])
    text += ["`LOCATOR_TO_BE_WRITTEN`: the row was proved by `scripts/sources.py` with a pattern on the whole text; it becomes `machine_verified` when `scripts/extract.py` proves it at a row and a column. "
             "`BOUND_DERIVED_FROM_QUOTATION`: a bound of the row is not a number of its own quotation or printed range. "
             "`KIND_TO_BE_READ`: the table of the rules cannot tell the kind; for a step, the old word (`mild`, `high`) does not say which kind of step it is, and the record says `band_of_a_scale` until it is read. `BOUND_INCLUSION_UNKNOWN`: nobody said whether the bound itself is inside.", "",
             "## Rows that did not become a record", ""]
    text += table(["Origin", "Old id or hash", "Row", "Reason", "Words"], out.lines) if out.lines else ["None.", ""]
    text += ["## Words that were not carried over", "", "A missing sex or age stays missing. The old word is kept here.", ""]
    text += table(["Origin", "Field", "Old word", "Now", "Rows"], [(*key, n) for key, n in sorted(out.words.items())])
    own = [m for m in out.files["data/measures.jsonl"] if not m["id"].startswith("lifefrom-")]
    other = [m for m in out.files["data/measures.jsonl"] if m["id"].startswith("lifefrom-")]
    text += ["## Measures", "",
             f"{len(own)} measures of the catalog, {sum(m['first_set'] for m in own)} of them in the first set; {sum(bool(m['loinc']) for m in own)} with a LOINC code, "
             f"{sum(m['property'] != 'unknown' for m in own)} with property and specimen read in a LOINC release; {sum(m['ucum'] is not None for m in own)} with a UCUM code "
             "(only plain concentrations, which `scripts/units.py` can read).", "",
             f"{len(other)} markers of LifeFrom are outside the first set. They keep an id with `lifefrom-` until a person maps them, and are not measures of the catalog:", ""]
    text += table(["Id", "Name in LifeFrom", "Rows", "A measure of the catalog has the same id without the prefix"],
                  [(m["id"], m["name"], sum(r["measure_id"] == m["id"] for r in rows), "yes" if m["id"].removeprefix("lifefrom-") in inp["measures"] else "–") for m in other])
    text += ["## The steps between normal and disease", "", f"`knowledge/stages.json` has {len(out.steps)} steps. They are not part of the old rows counted above.", ""]
    text += table(["Step", "Fate"], out.steps)
    text += ["## What the program noticed", "", "Doubts on the data, found by rule. Nothing was corrected.", ""]
    titles = {"printed": "A bound that is not a number of the printed range (LifeFrom). The row says `BOUND_DERIVED_FROM_QUOTATION`.",
              "zero": "A lower bound printed as 0 (LifeFrom). It is kept as printed; it may stand for \"no lower limit\".",
              "remark": "A later reading by an AI contests the row (`imports/remarks.json`). It is stored in `ai_review` and changes no status.",
              "unit": "The unit printed is not the unit in which the catalog shows the measure. Nothing is converted."}
    for what, title in titles.items():
        found = [d for d in out.doubts if d[0] == what]
        text += [f"### {title}", ""]
        if what == "unit":
            text += table(["Words", "Rows"], sorted(Counter(d[2] for d in found).items()))
        else:
            text += table(["Record", "Words"], [d[1:] for d in found]) if found else ["None.", ""]
    text += ["## What has no place in the new shape", ""]
    text += table(["Of", "Fields", "Where they are"], DROPPED)
    return "\n".join(text)


# ---- files ----

def read_inputs(root, loinc=None):
    def load(path):
        return json.loads((root / path).read_text(encoding="utf-8"))

    hashed = ["catalog/catalog.json", "imports/PINS.json", "imports/remarks.json", "knowledge/stages.json", "measures/measures.json", "measures/panels.json",
              "measures/priorities.json", "method/rules-v2.json", *sorted(p.relative_to(root).as_posix() for p in (root / "sources").glob("*.json"))]
    sources = {}
    for path in sorted((root / "sources").glob("*.json")):
        sources |= json.loads(path.read_text(encoding="utf-8"))
    sizes = {}
    for name, old in sources.items():
        path = root / ".cache" / f"{name}.{old['format']}"
        if old["sha256"] and path.exists() and brlib.sha256_file(path) == old["sha256"]:
            sizes[name] = path.stat().st_size
    cached = root / CACHED
    pins = load("imports/PINS.json")
    return {"catalog": load("catalog/catalog.json"), "sources": sources, "measures": load("measures/measures.json"), "priorities": load("measures/priorities.json"),
            "panels": load("measures/panels.json"), "stages": load("knowledge/stages.json"), "pins": pins, "remarks": load("imports/remarks.json"),
            "rules": load("method/rules-v2.json"), "registry": registry_ids((root / "research/kb-v0.3/pipeline/source_registry.csv").read_text(encoding="utf-8")),
            "lifefrom": cached.read_bytes() if cached.exists() else None, "unit_words": unit_words(root / "scripts/units.py"), "sizes": sizes, "loinc": loinc_table(Path(loinc).read_text(encoding="utf-8-sig")) if loinc else None,
            "recorded": {"artifacts": brlib.index(brlib.read_jsonl(root / "data/artifacts/legacy.jsonl")), "measures": brlib.index(brlib.read_jsonl(root / "data/measures.jsonl"))},
            "hashes": [(path, brlib.sha256_file(root / path)) for path in hashed] + [(f"LifeFrom lab-reference-ranges, {pins[LIFEFROM]['path']} at commit {pins[LIFEFROM]['commit']}", pins[LIFEFROM]["sha256"])]}


def texts(inp, out):
    """{path: text} of every file this program owns."""
    found = {path: "".join(brlib.canonical(out.files[path], schema)) for path, schema in FILES.items()}
    found[REPORT.as_posix()] = report(inp, out) + "\n"
    return found


def fetch(root):
    """Network. The file of LifeFrom at the commit of imports/PINS.json, with its hash checked."""
    import urllib.request  # only here: a build never opens the network

    pin = json.loads((root / "imports/PINS.json").read_text(encoding="utf-8"))[LIFEFROM]
    url = f"https://raw.githubusercontent.com/{pin['home'].removeprefix('https://github.com/')}/{pin['commit']}/{pin['path']}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "open-ranges-import"}), timeout=60) as answer:
        raw = answer.read()
    if sha(raw) != pin["sha256"]:
        raise Stop("LifeFrom: the file is not the one fixed in imports/PINS.json")
    (root / CACHED).parent.mkdir(parents=True, exist_ok=True)
    (root / CACHED).write_bytes(raw)
    print(f"migrate: {CACHED} taken, {len(raw)} bytes, hash as fixed")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 when a file is old or a rule is broken")
    parser.add_argument("--fetch", action="store_true", help="network: take LifeFrom at its fixed commit into .cache/imports/")
    parser.add_argument("--loinc", help="LoincTableCore.csv of a LOINC release: property and specimen are read there and recorded")
    args = parser.parse_args(argv)
    try:
        if args.fetch:
            fetch(ROOT)
        inp = read_inputs(ROOT, args.loinc)
        out, problems = build(inp)
    except Stop as stop:
        print(f"migrate: {stop}")
        return 1
    found = texts(inp, out)
    if args.check:
        problems += [f"{path}: run python3 scripts/migrate.py" for path, text in found.items() if not (ROOT / path).exists() or (ROOT / path).read_text(encoding="utf-8") != text]
    for problem in problems:
        print(problem)
    if problems:
        print(f"migrate: {len(problems)} problems")
        return 1
    if not args.check:
        for path, text in found.items():
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / path).write_text(text, encoding="utf-8", newline="\n")
    records = sum(not f[4].startswith("report: ") for f in out.fates)
    print(f"migrate: {len(out.fates)} old rows, {records} records, {len(out.lines)} in the report; {len(out.steps)} steps; {'up to date' if args.check else 'written'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
