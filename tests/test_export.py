# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""FR-31 to FR-35: the file for biohack.it holds its contract, and says truly who checked each row."""

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import brlib  # noqa: E402
import build_db  # noqa: E402
import export_biohackit as exporter  # noqa: E402

CORE = ROOT / "tests" / "fixtures" / "core"
STORED = ROOT / "tests" / "fixtures" / "export"
PANELS = CORE / "measures" / "panels.json"
MEN_EU = "marker-b.standard-a-0000.ri.men-18-65@1"
AGAIN = ("python3 scripts/export_biohackit.py --release tests/fixtures/core/release "
         "--panels tests/fixtures/core/measures/panels.json --out tests/fixtures/export")


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for part in ("data", "method", "build"):
            shutil.copytree(CORE / part, self.root / part)

    def edit(self, file, schema_name, ident, change):
        path = self.root / file
        records = brlib.read_jsonl(path)
        hits = [r for r in records if r["id"] == ident and r.get("status") != "superseded"]
        self.assertEqual(len(hits), 1, ident)
        change(hits[0])
        brlib.write_jsonl(path, records, schema_name)

    def evidence(self, ident, change):
        self.edit("data/evidence/invented/marker-b.jsonl", "evidence", ident, change)

    def export(self):
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        document, notes = exporter.export(self.root / "release", PANELS)
        self.assertEqual(exporter.contract_problems(document), [])
        return document, notes

    def verify(self, row):
        """Make an imported row of the fixture a row that a program found again."""
        row.update(status="machine_verified", artifact_id="person-e-0000@eeeeeeeeeeee", reasons=[], purpose="goal",
                   low_included=True, sex="all",
                   age={"state": "all", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None},
                   locator={"type": "html_text", "page": None, "table": None, "row": None, "column": None,
                            "pattern": "Marker\\s+B\\s+above\\s+(?P<low>[0-9.]+)"},
                   verification={"method": "pattern", "tool": "scripts/extract.py", "artifact_sha256": "e" * 64,
                                 "checked_on": "2000-01-02"})


class StoredFile(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((STORED / "ranges.json").read_text(encoding="utf-8"))

    def test_it_is_the_export_of_the_invented_release(self):
        document, notes = exporter.export(CORE / "release", PANELS)
        self.assertEqual(self.document, document, f"write it again: {AGAIN}")
        self.assertEqual((STORED / "REPORT.md").read_text(encoding="utf-8"), exporter.report(document, notes))

    def test_it_is_valid_and_holds_the_contract(self):
        self.assertEqual(brlib.errors(self.document, "biohackit_export"), [])
        self.assertEqual(exporter.contract_problems(self.document), [])
        self.assertEqual(len(self.document["rows"]), 8)

    def test_rows_and_abstentions_cover_every_scope_once(self):
        decisions = {d["id"] for d in brlib.read_jsonl(CORE / "release" / "decisions.jsonl")}
        with_rows = {r["decision_id"] for r in self.document["rows"]} - {None}
        without = [a["decision_id"] for a in self.document["abstentions"]]
        self.assertEqual(with_rows | set(without), decisions)
        self.assertEqual(with_rows & set(without), set())
        self.assertEqual(len(without), len(set(without)))
        self.assertEqual(len(decisions), 11)

    def test_the_method_is_not_signed_so_no_row_says_method_approved(self):
        self.assertFalse((CORE / "method" / "signoffs.jsonl").exists())
        self.assertIn("People review the method, not each value.", self.document["notice"])
        self.assertEqual({(r["review_state"], r["signed_by"]) for r in self.document["rows"]}, {("machine_verified", None)})

    def test_what_is_exported_and_what_is_not(self):
        ids = {r["id"] for r in self.document["rows"]}
        self.assertIn(MEN_EU, ids)                                               # chosen by a candidate
        self.assertIn("marker-b.standard-h-0000.ri.women-18-65@1", ids)          # an alternative of a conflict
        self.assertIn("marker-b.survey-d-0000.pp.women-18-65@1", ids)            # a side-by-side kind
        self.assertNotIn("marker-c.guideline-g-0000.dl.step-1-mgdl@1", ids)      # a decided kind that no decision names
        self.assertNotIn("marker-b.standard-a-0000.ri.women-18-65@1", ids)       # the superseded revision
        self.assertFalse({i for i in ids if "list-f" in i or "person-e" in i})   # commercial; not verified
        self.assertEqual({r["voice"] for r in self.document["rows"]}, {"official", "research"})

    def test_a_row_is_copied_and_never_computed(self):
        row = next(r for r in self.document["rows"] if r["id"] == MEN_EU)
        self.assertEqual({k: row[k] for k in ("measure_id", "loinc", "kind", "region", "sex", "age_from", "age_from_included",
                                               "age_to", "age_to_included", "low", "low_included", "high", "high_included",
                                               "unit", "ucum", "decision_id", "decision_state", "evidence_status", "quote")},
                         {"measure_id": "marker-b", "loinc": "0000-0", "kind": "reference_interval", "region": "EU", "sex": "M",
                          "age_from": 18, "age_from_included": True, "age_to": 65, "age_to_included": False,
                          "low": "12.0", "low_included": True, "high": "24.0", "high_included": True, "unit": "mg/dL",
                          "ucum": "mg/dL", "decision_id": "marker-b.ri.eu.male.general", "decision_state": "machine_candidate",
                          "evidence_status": "machine_verified", "quote": None})
        self.assertEqual(row["locator"], "page 3, Table 1 (invented), row Marker B, men-18-65, column reference interval")
        self.assertEqual(row["source"], {"name": "Invented Standard A: reference intervals of Marker B",
                                         "version": "invented edition 1", "licence": "unknown",
                                         "url": "https://example.org/standard-a-0000", "retrieved_at": "2000-01-01"})
        self.assertEqual((row["artifact_sha256"], row["checked_on"]), ("a" * 64, "2000-01-02"))

    def test_a_quotation_only_where_the_rights_allow_it(self):
        quotes = {r["id"]: r["quote"] for r in self.document["rows"]}
        self.assertEqual({i for i, q in quotes.items() if q}, {"marker-b.standard-c-0000.ri.women-18-65@1"})

    def test_a_value_for_both_sexes_is_a_row_for_each_decision(self):
        rows = [r for r in self.document["rows"] if r["measure_id"] == "marker-c"]
        self.assertEqual([(r["sex"], r["decision_id"], r["low"], r["high"], r["high_included"]) for r in rows],
                         [("F", "marker-c.dl.world.female.general", None, "5.0", False),
                          ("M", "marker-c.dl.world.male.general", None, "5.0", False)])
        self.assertEqual({(r["age_from"], r["age_to"]) for r in rows}, {(None, None)})


class Contract(unittest.TestCase):
    """Each check of the contract, on a copy of the stored file with one fault."""

    def setUp(self):
        self.document = json.loads((STORED / "ranges.json").read_text(encoding="utf-8"))
        self.row = next(r for r in self.document["rows"] if r["id"] == MEN_EU)

    def assert_problem(self, words):
        found = exporter.contract_problems(self.document)
        self.assertTrue(any(words in line for line in found), found)

    def test_one_code_for_one_measure(self):
        self.row["loinc"] = "0003-4"
        self.assert_problem("marker-b: more than one LOINC code")

    def test_one_measure_for_one_code(self):
        for row in self.document["rows"]:
            if row["measure_id"] == "marker-c":
                row["loinc"] = "0000-0"
        self.assert_problem("0000-0: one LOINC code for the measures marker-b, marker-c")

    def test_at_least_one_bound(self):
        self.row.update(low=None, low_included=None, high=None, high_included=None)
        self.assert_problem(f"{MEN_EU}: no bound")

    def test_low_not_above_high(self):
        self.row["low"] = "24.1"
        self.assert_problem(f"{MEN_EU}: low is above high")

    def test_age_from_below_age_to_as_biohackit_counts_them(self):
        self.row.update(age_from=64, age_from_included=False)   # from 65 included, to 65 excluded: nobody
        self.assert_problem(f"{MEN_EU}: age_from is not below age_to")
        self.row.update(age_to=65, age_to_included=True)        # now 65 is inside
        self.assertEqual(exporter.contract_problems(self.document), [])

    def test_a_bound_has_its_flag(self):
        self.row["high_included"] = None
        self.assert_problem(f"{MEN_EU}: high and high_included do not agree")

    def test_a_number_that_the_column_would_round(self):
        for value in ("0.1234567", "123456789012345.5", "1234567890123456"):
            with self.subTest(value):
                self.row.update(low="0", high=value)
                self.assert_problem(f"high {value} cannot be stored without rounding")
        self.row["high"] = "12345678901234.5"
        self.assertEqual(exporter.contract_problems(self.document), [])

    def test_no_two_rows_in_use_fit_one_person_equally_well(self):
        twin = copy.deepcopy(self.row)
        twin.update(id="marker-b.standard-z-0000.ri.men-30-70@1", age_from=30, age_to=70)
        self.document["rows"].append(twin)
        self.assert_problem(f"{MEN_EU} and marker-b.standard-z-0000.ri.men-30-70@1: two rows in use fit one person")
        twin.update(age_from=65, age_to=70)                      # the next band: 65 is in one row only
        self.assertEqual(exporter.contract_problems(self.document), [])
        twin.update(age_from=30, sex=None)                       # overlaps, and is less specific: no tie
        self.assertEqual(exporter.contract_problems(self.document), [])

    def test_steps_of_one_scale_fit_one_person_and_do_not_compete(self):
        other = copy.deepcopy(self.row)
        other.update(id="marker-b.standard-a-0000.ri.invented-step@1", stage={"name": "Invented step", "stage_kind": "band_of_a_scale", "order": 2})
        self.document["rows"].append(other)
        self.assertEqual(exporter.contract_problems(self.document), [])
        other["stage"] = self.row["stage"]
        self.assert_problem("two rows in use fit one person equally well")

    def test_the_two_sides_of_a_conflict_are_not_in_use_and_may_overlap(self):
        conflict = [r for r in self.document["rows"] if r["decision_state"] == "conflict"]
        self.assertEqual(len(conflict), 2)
        self.assertTrue(exporter.may_tie(*conflict))
        conflict[0]["decision_state"] = conflict[1]["decision_state"] = "machine_candidate"
        self.assert_problem("two rows in use fit one person")

    def test_method_approved_names_who_signed_the_method(self):
        self.row["review_state"] = "method_approved"
        self.assert_problem(f"{MEN_EU}: method_approved and signed_by do not agree")

    def test_a_scope_is_a_row_or_an_abstention(self):
        self.document["abstentions"][0]["decision_id"] = self.row["decision_id"]
        self.assert_problem("marker-b.ri.eu.male.general: a row and an abstention")

    def test_the_schema_is_checked_first(self):
        self.row["voice"] = "commercial"
        self.assert_problem("schema: rows[0].voice: 'commercial' is not one of the allowed values")


class FromARelease(Case):
    def sign(self, state):
        ident = "marker-b.ri.eu.male.general"
        signoff = {"reviewer": "Invented Reviewer R", "role": "invented role", "day": "2000-01-03", "rules_version": "0.0-invented",
                   "method_sha256": "e" * 64, "verdict": "approved", "note": None}
        self.edit("build/decisions.jsonl", "decision", ident,
                  lambda d: d.update(state=state, pending_state="selected" if state == "machine_candidate" else None, signoff=signoff))
        document, _ = self.export()
        row = next(r for r in document["rows"] if r["id"] == MEN_EU)
        others = {r["review_state"] for r in document["rows"] if r["id"] != MEN_EU}
        return (row["review_state"], row["signed_by"], row["decision_state"]), others

    def test_a_decision_made_with_a_signed_method_is_method_approved_and_names_the_person(self):
        # DECISIONS D-29
        self.assertEqual(self.sign("selected"),
                         (("method_approved", "Invented Reviewer R", "selected"), {"machine_verified"}))

    def test_a_signoff_that_no_longer_holds_is_not_an_approval(self):
        self.assertEqual(self.sign("machine_candidate")[0], ("machine_verified", None, "machine_candidate"))

    def test_a_row_says_what_it_is_for_what_the_source_calls_it_and_its_conditions(self):
        # DECISIONS D-36
        note = {"type": "confirm_with", "of": None, "words": "a second test on another day",
                "place": {"type": "pdf_text", "page": 3, "table": None, "row": "Note under Table 1 (invented)", "column": None, "pattern": "a second test"}}
        self.evidence("marker-b.standard-a-0000.ri.men-18-65", lambda r: r.update(use_notes=[note]))
        row = next(r for r in self.export()[0]["rows"] if r["id"] == MEN_EU)
        self.assertEqual((row["purpose"], row["kind_source_label"]), ("reference", "reference interval"))
        self.assertEqual(row["use_notes"], [{"type": "confirm_with", "of": None, "words": "a second test on another day", "place": "page 3, row Note under Table 1 (invented)"}])

    def test_a_flag_of_the_laboratory_is_given_beside_the_answers_without_a_decision(self):
        ident = "marker-b.standard-a-0000.ri.men-18-65"
        self.evidence(ident, lambda r: r.update(purpose="laboratory_flag"))
        self.edit("build/decisions.jsonl", "decision", "marker-b.ri.eu.male.general",
                  lambda d: d.update(state="insufficient_evidence", pending_state=None, selected_evidence_ids=[], selected_source_ids=[], age_coverage=[],
                                     candidates=[{**c, "disposition": "excluded", "reasons": ["PURPOSE_NOT_GENERAL"]} for c in d["candidates"]]))
        document, _ = self.export()
        row = next(r for r in document["rows"] if r["id"] == MEN_EU)
        self.assertEqual((row["purpose"], row["decision_id"], row["decision_state"], row["review_state"]), ("laboratory_flag", None, None, "machine_verified"))
        self.assertIn("marker-b.ri.eu.male.general", [a["decision_id"] for a in document["abstentions"]])
        row["decision_id"] = "marker-b.ri.eu.male.general"
        self.assertIn(f"{MEN_EU}: decision_id does not fit the kind", exporter.contract_problems(document))

    def test_a_row_whose_purpose_nobody_read_is_left_out(self):
        self.evidence("marker-b.survey-d-0000.pp.women-18-65", lambda r: r.update(purpose=None))
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        document, notes = exporter.export(self.root / "release", PANELS)
        self.assertIn(("marker-b.survey-d-0000.pp.women-18-65@1", "population_percentiles", "PURPOSE_NOT_READ"), notes["left_out"])

    def test_a_negated_situation_is_given_as_negated(self):
        ident = "marker-b.survey-d-0000.pp.women-18-65"
        self.evidence(ident, lambda r: r.update(context=[{"type": "pregnancy", "code": "pregnant", "words": "pregnant", "negated": True}]))
        row = next(r for r in self.export()[0]["rows"] if r["id"] == f"{ident}@1")
        self.assertEqual(row["context"], [{"type": "pregnancy", "code": "pregnant", "words": "pregnant", "negated": True}])

    def conditional(self, **evidence):
        """Make the decision of the men in Europe a conditional answer on a row that leaves something unsaid."""
        ident = "marker-b.ri.eu.male.general"
        self.evidence("marker-b.standard-a-0000.ri.men-18-65", lambda r: r.update(**evidence))
        self.edit("build/decisions.jsonl", "decision", ident,
                  lambda d: d.update(state="conditional_candidate", pending_state="conditional", caveats=["SEX_NOT_REPORTED", "AGE_NOT_REPORTED"]))
        reason_words = {"SEX_NOT_REPORTED": "Invented sentence on the sex.", "AGE_NOT_REPORTED": "Invented sentence on the age."}
        coverage = json.loads((self.root / "build" / "coverage.json").read_text(encoding="utf-8"))
        (self.root / "build" / "coverage.json").write_text(json.dumps({**coverage, "reason_words": reason_words}), encoding="utf-8")

    def test_a_conditional_answer_is_exported_with_its_condition_in_words(self):
        # DECISIONS D-32: the row is written, nothing is filled in, and the caveats say what the document does not say
        no_age = {"state": "not_reported", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}
        self.conditional(sex="not_reported", age=no_age)
        document, notes = self.export()
        row = next(r for r in document["rows"] if r["id"] == MEN_EU)
        self.assertEqual((row["decision_state"], row["review_state"]), ("conditional_candidate", "machine_verified"))
        self.assertEqual(row["caveats"], ["SEX_NOT_REPORTED", "AGE_NOT_REPORTED"])
        self.assertEqual(row["caveat_words"], ["Invented sentence on the sex.", "Invented sentence on the age."])
        self.assertEqual((row["sex"], row["age_from"], row["age_to"], row["age_words"]), ("M", None, None, None))
        self.assertNotIn(MEN_EU, [ident for ident, _, _ in notes["left_out"]])
        self.assertNotIn("marker-b.ri.eu.male.general", [a["decision_id"] for a in document["abstentions"]])

    def test_the_same_unknowns_without_a_conditional_answer_leave_the_row_out(self):
        no_age = {"state": "not_reported", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}
        self.evidence("marker-b.standard-a-0000.ri.men-18-65", lambda r: r.update(age=no_age))
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        document, notes = exporter.export(self.root / "release", PANELS)
        self.assertNotIn(MEN_EU, {r["id"] for r in document["rows"]})
        self.assertIn((MEN_EU, "reference_interval", "AGE_NOT_REPORTED"), notes["left_out"])

    def test_the_values_that_differ_reach_the_file_also_when_the_sex_is_not_stated(self):
        # DECISIONS D-35: a conflict is shown with both, each with what its document leaves unsaid
        ident = "marker-b.ri.eu.female.general"
        decision = next(d for d in brlib.read_jsonl(self.root / "build" / "decisions.jsonl") if d["id"] == ident)
        alternatives = [c["evidence_id"] for c in decision["candidates"] if c["disposition"] == "alternative"]
        self.assertEqual((decision["state"], len(alternatives)), ("conflict", 2))
        self.evidence(alternatives[0], lambda r: r.update(sex="not_reported"))
        self.edit("build/decisions.jsonl", "decision", ident, lambda d: d.update(caveats=["SEX_NOT_REPORTED"]))
        document, notes = self.export()
        rows = [r for r in document["rows"] if r["decision_id"] == ident]
        self.assertEqual(sorted(r["id"].split("@")[0] for r in rows), sorted(alternatives))
        self.assertEqual({(r["decision_state"], r["sex"], tuple(r["caveats"])) for r in rows}, {("conflict", "F", ("SEX_NOT_REPORTED",))})
        self.assertEqual({len(r["caveat_words"]) for r in rows}, {1})
        self.assertNotIn(ident, [a["decision_id"] for a in document["abstentions"]])

    def test_a_conditional_row_without_its_condition_breaks_the_contract(self):
        self.conditional()
        document, _ = self.export()
        row = next(r for r in document["rows"] if r["id"] == MEN_EU)
        row["caveats"], row["caveat_words"] = [], []
        self.assertIn(f"{MEN_EU}: a conditional row without its condition", exporter.contract_problems(document))
        row["caveats"] = ["SEX_NOT_REPORTED"]
        self.assertIn(f"{MEN_EU}: caveats and caveat_words do not agree", exporter.contract_problems(document))

    def test_an_age_printed_as_a_word_is_given_as_that_word(self):
        # DECISIONS D-30: never 18; the four age fields are null
        word = {"state": "adults", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}
        self.evidence("marker-b.standard-a-0000.ri.men-18-65", lambda r: r.update(age=word))
        document, _ = self.export()
        row = next(r for r in document["rows"] if r["id"] == MEN_EU)
        self.assertEqual((row["age_words"], row["age_from"], row["age_from_included"], row["age_to"], row["age_to_included"]), ("adults", None, None, None, None))
        self.assertEqual({r["age_words"] for r in document["rows"] if r["id"] != MEN_EU}, {None})
        self.assertEqual(brlib.errors(document, "biohackit_export"), [])
        row["age_words"] = "grown-ups"
        self.assertIn("rows[", " ".join(brlib.errors(document, "biohackit_export")))

    def test_the_caveats_of_a_decision_pass_into_its_rows(self):
        # DECISIONS D-26, D-27: what must be said beside a value goes with it
        ident = "marker-b.ri.eu.male.general"
        caveats = ["SEX_NOT_SPLIT_BY_SOURCE", "SPECIMEN_NOT_STATED_BY_GUIDELINE"]
        self.edit("build/decisions.jsonl", "decision", ident, lambda d: d.update(caveats=caveats))
        document, _ = self.export()
        self.assertEqual(brlib.errors(document, "biohackit_export"), [])
        self.assertEqual(document["schema_version"], 6)
        for row in document["rows"]:
            self.assertEqual(row["caveats"], caveats if row["decision_id"] == ident else row["caveats"])
            if row["decision_id"] is None:
                self.assertEqual(row["caveats"], [])
        self.assertEqual([r["caveats"] for r in document["rows"] if r["decision_id"] == ident], [caveats])
        del document["rows"][0]["caveats"]
        self.assertIn("rows[0]: caveats is missing", brlib.errors(document, "biohackit_export"))

    def test_a_side_by_side_row_has_no_decision_so_no_signature_speaks_for_it(self):
        self.sign("selected")
        rows = [r for r in self.export()[0]["rows"] if r["decision_id"] is None]
        self.assertGreater(len(rows), 0)
        self.assertEqual({(r["review_state"], r["signed_by"]) for r in rows}, {("machine_verified", None)})

    def test_method_approved_needs_a_decision_made_with_a_signed_method(self):
        document, _ = self.export()
        row = next(r for r in document["rows"] if r["id"] == MEN_EU)
        row.update(review_state="method_approved", signed_by="Invented Reviewer R")
        self.assertIn(f"{MEN_EU}: method_approved without a decision made with a signed method", exporter.contract_problems(document))

    def test_a_commercial_voice_is_never_exported(self):
        self.evidence("marker-b.list-f-0000.so.all", self.verify)
        document, notes = self.export()
        self.assertNotIn("commercial", {r["voice"] for r in document["rows"]})
        self.assertIn(("marker-b.list-f-0000.so.all@1", "stated_optimal", "VOICE_COMMERCIAL"), notes["left_out"])

    def test_an_opinion_is_exported_with_who_states_it_and_what_they_sell(self):
        self.evidence("marker-b.person-e-0000.so.all", self.verify)
        row = next(r for r in self.export()[0]["rows"] if "person-e" in r["id"])
        self.assertEqual((row["voice"], row["sex"], row["region"], row["low"], row["high"], row["decision_state"]),
                         ("opinion", None, "OTHER", "15", None, None))
        self.assertEqual(row["stated_by"], {"name": "Invented Person E", "role": "invented author",
                                            "disclosures": "Sells an invented test of Marker B."})
        self.assertEqual(row["locator"], "html_text, pattern Marker\\s+B\\s+above\\s+(?P<low>[0-9.]+)")

    def test_rows_that_the_file_cannot_hold_are_left_out_with_the_reason(self):
        survey = "marker-b.survey-d-0000.pp.women-18-65"
        cases = [
            ("AGE_NOT_IN_WHOLE_YEARS", lambda r: r["age"].update(unit="months")),
            ("AGE_NOT_IN_WHOLE_YEARS", lambda r: r["age"].update({"from": "18.5"})),
            ("AGE_NOT_REPORTED", lambda r: r["age"].update({"state": "not_reported", "from": None, "from_included": None,
                                                           "to": None, "to_included": None, "unit": None})),
            ("AGE_BOUND_INCLUSION_UNKNOWN", lambda r: r["age"].update(to_included=None)),
            ("SEX_NOT_REPORTED", lambda r: r.update(sex="not_reported")),
        ]
        for reason, change in cases:
            with self.subTest(reason):
                self.setUp()
                self.evidence(survey, change)
                document, notes = self.export()
                self.assertNotIn(f"{survey}@1", {r["id"] for r in document["rows"]})
                self.assertIn((f"{survey}@1", "population_percentiles", reason), notes["left_out"])
                self.assertIn(f"| {reason} | population_percentiles | 1 |", exporter.report(document, notes))

    def test_a_source_that_may_not_be_published_is_left_out(self):
        self.edit("data/sources/invented.jsonl", "source", "survey-d-0000",
                  lambda s: s["rights"].update(redistribution="not_published", quote_allowed=False))
        document, notes = self.export()
        self.assertEqual([w for i, _, w in notes["left_out"] if "survey-d" in i], ["RIGHTS_NOT_PUBLISHED"])

    def test_a_decision_whose_rows_cannot_be_written_is_an_abstention_that_says_so(self):
        self.evidence("marker-b.standard-c-0000.ri.men-18-65", lambda r: r["age"].update(unit="months"))
        document, _ = self.export()
        found = {a["decision_id"]: a["state"] for a in document["abstentions"]}
        self.assertEqual(found["marker-b.ri.cn.male.general"], "not_exported")
        self.assertNotIn("marker-b.ri.cn.female.general", found)

    def test_a_measure_with_two_codes_has_no_code_and_is_named(self):
        self.edit("data/measures.jsonl", "measure", "marker-c",
                  lambda m: m["loinc"].append({"code": "0004-2", "release": "0.00-invented"}))
        document, notes = self.export()
        self.assertEqual({r["loinc"] for r in document["rows"] if r["measure_id"] == "marker-c"}, {None})
        self.assertEqual(notes["no_single_loinc"], ["marker-c.guideline-g-0000.dl.step-1@1"])
        self.assertIn("- `marker-c.guideline-g-0000.dl.step-1@1`", exporter.report(document, notes))

    def test_the_program_writes_two_files_and_check_sees_an_old_one(self):
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        command = [sys.executable, str(ROOT / "scripts" / "export_biohackit.py"), "--release", str(self.root / "release"),
                   "--panels", str(PANELS), "--out", str(self.root / "export")]
        self.assertEqual(subprocess.run(command + ["--check"], capture_output=True, check=False).returncode, 1)
        self.assertFalse((self.root / "export").exists())
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("- Rows: 8, of 7 evidence rows.", done.stdout)
        self.assertEqual((self.root / "export" / "ranges.json").read_bytes(), (STORED / "ranges.json").read_bytes())
        self.assertEqual(subprocess.run(command + ["--check"], capture_output=True, check=False).returncode, 0)
        self.evidence("marker-b.standard-a-0000.ri.men-18-65", lambda r: r.update(high="25.0"))
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        self.assertEqual(subprocess.run(command + ["--check"], capture_output=True, check=False).returncode, 1)


if __name__ == "__main__":
    unittest.main()
