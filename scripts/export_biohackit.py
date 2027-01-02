#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Write the file that biohack.it reads: export/biohackit/ranges.json, with its report.

    python3 scripts/export_biohackit.py [--release build/release] [--out export/biohackit] [--check]

It reads the release only (and the names of the panels in measures/panels.json).
It copies rows; it never computes, converts or rounds a number. The contract is
export/biohackit/README.md. Exit 1 when the file breaks the contract, or with
``--check`` when the stored files are old.
"""

import argparse
import json
import sys
from pathlib import Path

import brlib
import build_db

NOTICE = ("Not medical advice. Found and checked by a program in the original document. People review the method, "
          "not each value. A row says method_approved when a named person signed the version of the method that made it.")
LOINC_NOTICE = ("This material contains content from LOINC (https://loinc.org), "
                "copyright Regenstrief Institute, Inc.")
VERIFIED = ("machine_verified",)
DECIDED = ("reference_interval", "decision_limit", "therapeutic_target", "critical_limit")
CONDITIONAL = ("conditional_candidate", "conditional")
# DECISIONS D-36: purposes that never answer a question; their rows are given beside the answers, without a decision
BESIDE = ("syndrome_criterion", "laboratory_flag", "referral")
IN_USE = ("machine_candidate", "selected", "multiple_contextual") + CONDITIONAL
WITH_ROWS = IN_USE + ("conflict",)
# what a conditional answer may leave unknown: the row is written, and its caveats say what the document does not say
UNSAID = ("SEX_NOT_REPORTED", "AGE_NOT_REPORTED", "AGE_BOUND_INCLUSION_UNKNOWN", "BOUND_INCLUSION_UNKNOWN")
SEX = {"female": "F", "male": "M", "all": None}
# the limits of the columns of biohack.it (backend/terminology/models.py, read on 2 January 2027)
TEXT_MAX = {"population": 500, "method": 200, "endpoint": 200}
SOURCE_MAX = {"name": 500, "version": 200, "licence": 200, "url": 500}
DECIMALS, WHOLE_DIGITS, SIGNIFICANT = 6, 14, 15


class LeftOut(Exception):
    """A row that cannot be written in the file; the message is the reason code."""


def load(release):
    release = Path(release)
    manifest = json.loads((release / "manifest.json").read_text(encoding="utf-8"))
    names = ("measure", "source", "artifact", "cohort", "evidence", "decision")
    tables = {t: build_db.read_table(release / "reference.sqlite", t) for t in names}
    by_id = {t: brlib.index(rows) for t, rows in tables.items() if t != "evidence"}
    by_id["evidence"] = {(r["id"], r["revision"]): r for r in tables["evidence"]}
    by_id["current"] = brlib.current(tables["evidence"])
    return manifest, by_id


def whole_years(value):
    number = brlib.D(value)
    if number != number.to_integral_value() or number < 0:
        raise LeftOut("AGE_NOT_IN_WHOLE_YEARS")
    return int(number)


AGE_WORDS = ("adults", "children", "older_persons")


def age(row, conditional=False):
    """(from, from_included, to, to_included) in whole years; all null when the source says all ages, or prints a word.

    In a conditional answer an age that is not reported is null too, and a limit may come without its flag:
    the caveats of the row say so.
    """
    if row["age_state"] == "all" or row["age_state"] in AGE_WORDS:
        return None, None, None, None
    if row["age_state"] != "stated":
        if conditional:
            return None, None, None, None
        raise LeftOut("AGE_NOT_REPORTED")
    if row["age_unit"] != "years":
        raise LeftOut("AGE_NOT_IN_WHOLE_YEARS")
    limits = []
    for word in ("from", "to"):
        value, flag = row[f"age_{word}"], row[f"age_{word}_included"]
        if value is not None and flag is None and not conditional:
            raise LeftOut("AGE_BOUND_INCLUSION_UNKNOWN")
        limits += [whole_years(value) if value is not None else None, bool(flag) if value is not None and flag is not None else None]
    return tuple(limits)


def locator_words(locator):
    parts = [f"page {locator['page']}" if locator["page"] is not None else None, locator["table"],
             f"row {locator['row']}" if locator["row"] else None,
             f"column {locator['column']}" if locator["column"] else None]
    words = ", ".join(p for p in parts if p)
    return words or f"{locator['type']}, pattern {locator['pattern']}"


def flag(value):
    return None if value is None else bool(value)


def base_row(row, tables, conditional=False):
    """The fields of an export row that come from the evidence row alone. Raises LeftOut.

    conditional: the row is chosen in a conditional answer, which may not say the sex or the age.
    """
    source = tables["source"][row["source_id"]]
    measure = tables["measure"][row["measure_id"]]
    artifact = tables["artifact"].get(row["artifact_id"])
    cohort = tables["cohort"].get(row["cohort_id"]) or {}
    if source["voice"] == "commercial":
        raise LeftOut("VOICE_COMMERCIAL")
    if source["rights"]["redistribution"] == "not_published":
        raise LeftOut("RIGHTS_NOT_PUBLISHED")
    if row["sex"] not in SEX and not conditional:
        raise LeftOut("SEX_NOT_REPORTED")
    if artifact is None or row["verification"] is None or row["locator"] is None:
        raise LeftOut("NO_PROOF")
    if row["purpose"] is None:
        raise LeftOut("PURPOSE_NOT_READ")
    age_from, age_from_included, age_to, age_to_included = age(row, conditional)
    assay = cohort.get("assay") or {}
    stated = row["stated_by"] and {**row["stated_by"], "disclosures": source["disclosures"]}
    return {
        "id": f"{row['id']}@{row['revision']}",
        "measure_id": row["measure_id"],
        "loinc": measure["loinc"][0]["code"] if len(measure["loinc"]) == 1 else None,
        "kind": row["kind"], "kind_source_label": row["kind_source_label"], "purpose": row["purpose"],
        "region": source["issuer_region"],
        "countries": cohort.get("countries") or source["countries_of_collection"],
        "sex": SEX.get(row["sex"]),
        "age_from": age_from, "age_from_included": age_from_included,
        "age_to": age_to, "age_to_included": age_to_included,
        "age_words": row["age_state"] if row["age_state"] in AGE_WORDS else None,
        "low": row["low"], "low_included": flag(row["low_included"]),
        "high": row["high"], "high_included": flag(row["high_included"]),
        "unit": row["unit"],
        "ucum": measure["ucum"] if row["unit"] == measure["unit"] else None,
        "population": cohort.get("label") or "not_reported",
        "method": assay.get("method") or assay.get("platform"),
        "specimen": cohort.get("specimen") if cohort.get("specimen") not in (None, "not_reported") else None,
        "context": [{k: c[k] for k in ("type", "code", "words", "negated")} for c in row["context"]],
        "use_notes": [{"type": n["type"], "of": n["of"], "words": n["words"], "place": locator_words(n["place"])} for n in row["use_notes"]],
        "stage": row["stage"], "stated_by": stated, "endpoint": row["endpoint"],
        "voice": source["voice"],
        "source": {"name": source["title"], "version": artifact["version_label"] or "",
                   "licence": source["rights"]["licence"], "url": source["url"],
                   "retrieved_at": artifact["retrieved_on"]},
        "locator": locator_words(row["locator"]),
        "quote": row["quote"] if source["rights"]["quote_allowed"] else None,
        "artifact_sha256": row["verification"]["artifact_sha256"],
        "text_sha256": artifact["text_sha256"],
        "checked_on": row["verification"]["checked_on"],
        "evidence_status": row["status"],
        "decision_id": None, "decision_state": None,
        "review_state": "machine_verified", "signed_by": None,
        "reasons": row["reasons"], "caveats": [], "caveat_words": [],
    }


def signer(decision):
    """The name of the person who signed the method that made this decision, or None (DECISIONS D-29)."""
    signoff = decision["signoff"]
    if decision["state"] in ("selected", "multiple_contextual", "conditional") and signoff and signoff["verdict"] == "approved":
        return signoff["reviewer"]
    return None


def decided(row, decisions, words):
    """One row for each decision that names the evidence row, with the region and the sex of its scope.
    A value that the source gives for both sexes so becomes a row for women and a row for men."""
    out = []
    for decision in decisions:
        name = signer(decision)
        out.append({**row, "region": decision["scope"]["region"], "sex": SEX[decision["scope"]["sex"]],
                    "decision_id": decision["id"], "decision_state": decision["state"],
                    "review_state": "method_approved" if name else "machine_verified", "signed_by": name,
                    "reasons": decision["reasons"], "caveats": decision["caveats"],
                    "caveat_words": [words.get(code) or code for code in decision["caveats"]]})
    return out


def export(release, panels_path):
    """(the document, the notes for the report)."""
    manifest, tables = load(release)
    words = json.loads((Path(release) / "coverage.json").read_text(encoding="utf-8")).get("reason_words", {})
    notes = {"left_out": [], "no_single_loinc": []}
    chosen = {}  # (evidence id, revision) -> decisions that name it
    for decision in tables["decision"].values():
        if decision["state"] not in WITH_ROWS:
            continue
        wanted = "alternative" if decision["state"] == "conflict" else "selected"
        for candidate in decision["candidates"]:
            if candidate["disposition"] == wanted:
                chosen.setdefault((candidate["evidence_id"], candidate["revision"]), []).append(decision)
    rows, with_rows = [], set()
    for row in tables["current"]:
        key = (row["id"], row["revision"])
        # a flag, a sign of a syndrome or a limit for referral has no decision: it is given beside the answers
        beside = row["kind"] in DECIDED and key not in chosen and row["purpose"] in BESIDE
        if row["kind"] in DECIDED and key not in chosen and not beside:
            continue
        ident = f"{row['id']}@{row['revision']}"
        if row["status"] not in VERIFIED:
            notes["left_out"].append((ident, row["kind"], "NOT_VERIFIED"))
            continue
        # in a conditional answer, and among the values that differ, a row may leave the sex or the age unsaid
        conditional = row["kind"] in DECIDED and not beside and all(d["state"] in CONDITIONAL + ("conflict",) for d in chosen[key])
        try:
            base = base_row(row, tables, conditional)
        except LeftOut as why:
            notes["left_out"].append((ident, row["kind"], str(why)))
            continue
        if row["kind"] in DECIDED and not beside:
            new = decided(base, chosen[key], words)
            with_rows |= {d["id"] for d in chosen[key]}
        else:
            new = [base]  # a side-by-side row has no decision, so no method signature speaks for it
        rows += new
        if base["loinc"] is None:
            notes["no_single_loinc"].append(ident)
    abstentions = []
    for decision in tables["decision"].values():
        if decision["id"] in with_rows:
            continue
        scope = decision["scope"]
        measure = tables["measure"][scope["measure_id"]]
        named = decision["state"] in WITH_ROWS
        abstentions.append({
            "decision_id": decision["id"], "measure_id": scope["measure_id"],
            "loinc": measure["loinc"][0]["code"] if len(measure["loinc"]) == 1 else None,
            "kind": scope["kind"], "region": scope["region"], "sex": SEX[scope["sex"]],
            "state": "not_exported" if named else decision["state"],
            "reasons": decision["reasons"]})
    names = json.loads(Path(panels_path).read_text(encoding="utf-8")) if Path(panels_path).exists() else {}
    panels = {}
    for measure in tables["measure"].values():
        if measure["panel"] is not None:
            panels.setdefault(measure["panel"], []).append(measure["id"])
    document = {
        "schema_version": 6, "release": manifest["release"], "rules_version": manifest["rules_version"],
        "notice": NOTICE, "loinc_notice": LOINC_NOTICE,
        "panels": [{"id": key, "name": names.get(key, {}).get("name", key), "measures": sorted(ids)}
                   for key, ids in sorted(panels.items())],
        "rows": sorted(rows, key=lambda r: (r["id"], r["region"], r["sex"] or "")),
        "abstentions": sorted(abstentions, key=lambda a: a["decision_id"]),
    }
    return document, notes


def fits_column(text):
    """True when biohack.it can store the number without rounding: DecimalField(20, 6), 15 digits."""
    number = brlib.D(text)
    _, digits, exponent = number.as_tuple()
    decimals = max(0, -exponent)
    significant = len(number.normalize().as_tuple().digits)
    return decimals <= DECIMALS and len(digits) - decimals <= WHOLE_DIGITS and significant <= SIGNIFICANT


def age_columns(row):
    """(age_min_years, age_max_years) as biohack.it derives them: min included, max excluded."""
    low, high = row["age_from"], row["age_to"]
    low = None if low is None else low if row["age_from_included"] else low + 1
    high = None if high is None else high + 1 if row["age_to_included"] else high
    return low, high


def may_tie(a, b):
    """True when one person could match both rows and neither is more specific, as biohack.it counts."""
    if a["sex"] != b["sex"] and None not in (a["sex"], b["sex"]):
        return False
    (a_min, a_max), (b_min, b_max) = age_columns(a), age_columns(b)
    if (a_max is not None and b_min is not None and a_max <= b_min) or \
            (b_max is not None and a_min is not None and b_max <= a_min):
        return False
    def specific(row, ages):
        return (ages != (None, None)) + (row["sex"] is not None), row["method"] is not None
    return specific(a, (a_min, a_max)) == specific(b, (b_min, b_max))


def contract_problems(document):
    """Words for each break of the contract that the file alone shows. Empty when it holds."""
    found = [f"schema: {m}" for m in brlib.errors(document, "biohackit_export")]
    if found:
        return found
    codes, in_use = {}, {}
    for row in document["rows"]:
        name = row["id"]
        codes.setdefault(row["measure_id"], set()).add(row["loinc"])
        if row["low"] is None and row["high"] is None:
            found.append(f"{name}: no bound")
        if row["low"] is not None and row["high"] is not None and brlib.D(row["low"]) > brlib.D(row["high"]):
            found.append(f"{name}: low is above high")
        for word in ("low", "high"):
            if row[word] is not None and not fits_column(row[word]):
                found.append(f"{name}: {word} {row[word]} cannot be stored without rounding")
            unsaid = row["decision_state"] in CONDITIONAL + ("conflict",) and "BOUND_INCLUSION_UNKNOWN" in row["caveats"] and row[f"{word}_included"] is None
            if (row[word] is None) != (row[f"{word}_included"] is None) and not unsaid:
                found.append(f"{name}: {word} and {word}_included do not agree")
        for word in ("from", "to"):
            unsaid = row["decision_state"] in CONDITIONAL + ("conflict",) and "AGE_BOUND_INCLUSION_UNKNOWN" in row["caveats"] and row[f"age_{word}_included"] is None
            if (row[f"age_{word}"] is None) != (row[f"age_{word}_included"] is None) and not unsaid:
                found.append(f"{name}: age_{word} and age_{word}_included do not agree")
        if row["decision_state"] in CONDITIONAL and not row["caveats"]:
            found.append(f"{name}: a conditional row without its condition")
        if len(row["caveat_words"]) != len(row["caveats"]):
            found.append(f"{name}: caveats and caveat_words do not agree")
        age_min, age_max = age_columns(row)
        if age_min is not None and age_max is not None and age_min >= age_max:
            found.append(f"{name}: age_from is not below age_to")
        for field, most in TEXT_MAX.items():
            if row[field] is not None and len(row[field]) > most:
                found.append(f"{name}: {field} is longer than {most}")
        if (row["review_state"] == "method_approved") != (row["signed_by"] is not None):
            found.append(f"{name}: method_approved and signed_by do not agree")
        if row["review_state"] == "method_approved" and row["decision_state"] not in ("selected", "multiple_contextual", "conditional"):
            found.append(f"{name}: method_approved without a decision made with a signed method")
        if (row["kind"] in DECIDED and row["purpose"] not in BESIDE) != (row["decision_id"] is not None):
            found.append(f"{name}: decision_id does not fit the kind")
        if row["kind"] == "stated_optimal" and row["stated_by"] is None:
            found.append(f"{name}: stated_optimal without stated_by")
        if row["decision_state"] in IN_USE:
            # steps of one scale, and limits for different outcomes, are different statements: they do not compete
            context = json.dumps([row["context"], row["stage"], row["endpoint"], row["unit"], row["age_words"], row["specimen"]], sort_keys=True)
            in_use.setdefault((row["measure_id"], row["kind"], row["region"], context), []).append(row)
    for measure_id, found_codes in codes.items():
        if len(found_codes) > 1:
            found.append(f"{measure_id}: more than one LOINC code")
    owners = {}
    for measure_id, found_codes in codes.items():
        for code in found_codes - {None}:
            owners.setdefault(code, set()).add(measure_id)
    found += [f"{code}: one LOINC code for the measures {', '.join(sorted(m))}"
              for code, m in sorted(owners.items()) if len(m) > 1]
    for rows in in_use.values():
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if may_tie(a, b):
                    found.append(f"{a['id']} and {b['id']}: two rows in use fit one person equally well")
    decisions = [a["decision_id"] for a in document["abstentions"]]
    both = set(decisions) & {r["decision_id"] for r in document["rows"]}
    found += [f"{d}: a row and an abstention" for d in sorted(both)]
    found += [f"{d}: two abstentions" for d in sorted({d for d in decisions if decisions.count(d) > 1})]
    return found


def count(values):
    out = {}
    for value in values:
        out[value] = out.get(value, 0) + 1
    return sorted(out.items())


def report(document, notes):
    rows = document["rows"]
    out = ["# Export for biohack.it: report", "",
           f"Release {document['release']}, rules {document['rules_version']}. Written by `scripts/export_biohackit.py`; "
           "the contract is [README](README.md).", "",
           f"- Rows: {len(rows)}, of {len({r['id'] for r in rows})} evidence rows.",
           f"- Made with a method that a named person signed (`method_approved`): {sum(r['review_state'] == 'method_approved' for r in rows)} of {len(rows)}. "
           "People review the method, not each value.",
           f"- Checked by a program only (`machine_verified`): {sum(r['review_state'] == 'machine_verified' for r in rows)} of {len(rows)}.",
           f"- Scopes without a row (abstentions): {len(document['abstentions'])}.", "",
           "## Rows by kind, region and review state", "", "| Kind | Region | Decision | Review state | Rows |", "|---|---|---|---|---|"]
    keys = count((r["kind"], r["region"], r["decision_state"] or "side by side", r["review_state"]) for r in rows)
    out += [f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {n} |" for k, n in keys] or ["| none | | | | 0 |"]
    out += ["", "## Scopes without a row, by state", "", "| State | Scopes |", "|---|---|"]
    out += [f"| {state} | {n} |" for state, n in count(a["state"] for a in document["abstentions"])] or ["| none | 0 |"]
    out += ["", "## Left out, and why", "",
            "Rows of a decided kind that no decision names are not listed: they are not candidates for this file.", "",
            "| Reason | Kind | Rows |", "|---|---|---|"]
    out += [f"| {why} | {kind} | {n} |" for (why, kind), n in count((w, k) for _, k, w in notes["left_out"])] or ["| none | | 0 |"]
    out += ["", f"## Rows of a measure without exactly one LOINC code: {len(notes['no_single_loinc'])}", ""]
    out += [f"- `{ident}`" for ident in notes["no_single_loinc"]]
    return "\n".join(out).rstrip("\n") + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release", default=str(brlib.ROOT / "build" / "release"))
    parser.add_argument("--out", default=str(brlib.ROOT / "export" / "biohackit"))
    parser.add_argument("--panels", help="default: measures/panels.json beside the folder of the release's data")
    parser.add_argument("--check", action="store_true", help="write nothing; 1 when the stored files are old")
    args = parser.parse_args()
    document, notes = export(args.release, args.panels or brlib.ROOT / "measures" / "panels.json")
    problems = contract_problems(document)
    for line in problems:
        print(f"export_biohackit: {line}")
    if problems:
        return 1
    texts = {"ranges.json": json.dumps(document, ensure_ascii=False, indent=1) + "\n", "REPORT.md": report(document, notes)}
    out = Path(args.out)
    if args.check:
        old = [n for n, text in texts.items() if not (out / n).exists() or (out / n).read_text(encoding="utf-8") != text]
        print(f"export_biohackit: old or missing: {', '.join(old)}" if old else "export_biohackit: the files are up to date")
        return 1 if old else 0
    out.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    print(texts["REPORT.md"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
