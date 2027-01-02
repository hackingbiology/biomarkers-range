# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Package E: the gates, the decision table and the invariants of method/rules-v2.json, on invented data.

FR-23 to FR-28, FR-12, FR-14, FR-18 (FORBIDDEN_CONVERSION), FR-22. The data are in tests/fixtures/gates.
"""

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import brlib  # noqa: E402
import decide  # noqa: E402
import gates  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "gates"
BASE_SCOPE = {"measure_id": "marker-b", "kind": "reference_interval", "region": "EU", "sex": "female", "context": "general"}
WOMEN_A = "marker-b.standard-a-0000.ri.women-18-65"
WOMEN_C = "marker-b.standard-c-0000.ri.women-18-65"
MEN_A = "marker-b.standard-a-0000.ri.men-18-65"
STEP_1, STEP_2 = "marker-b.guideline-h-0000.dl.step-1", "marker-b.guideline-h-0000.dl.step-2"
NO_AGE = {"state": "not_reported", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}


def put(record, path, value):
    """Set a field by a dotted path, as the cases of cases.json write it."""
    keys = path.split(".")
    for key in keys[:-1]:
        record = record[key]
    record[keys[-1]] = value


def fresh_context():
    ctx = gates.context(FIXTURE / "data")
    ctx["units"] = {**ctx["units"], "COMMON": {"marker-b": ("mg/dL", "invented substance")},
                    "SAME_UNIT": [{"for": {"measure": "marker-b"}, "names": ["mg/dL", "invented mg in a dL"], "basis": "invented basis"}],
                    "SECOND_SCALE": {"marker-b": {"unit": "invented scale", "basis": "invented basis"}}}
    ctx["masses"] = {"invented substance": {"molar_mass": "100"}}
    ctx["specimen_names"] = {"marker-b": {"invented blood word": "serum"}}
    return ctx


def rules():
    path = ROOT / "method" / "rules-v2.json"
    return {**json.loads(path.read_text(encoding="utf-8")), "sha256": brlib.sha256_file(path)}


class World:
    """The invented data in memory, to change and decide without writing a file."""

    def __init__(self):
        self.ctx = fresh_context()
        self.runs = []
        self.review = {"state": "not_signed", "signoff": None, "reasons": ["METHOD_NOT_SIGNED"]}

    def row(self, evidence_id):
        return self.ctx["evidence"][evidence_id]

    def source_of(self, evidence_id):
        return self.ctx["sources"][self.row(evidence_id)["source_id"]]

    def cohort_of(self, evidence_id):
        return self.ctx["cohorts"][self.row(evidence_id)["cohort_id"]]

    def add(self, evidence_id, new_id, **changes):
        row = copy.deepcopy(self.row(evidence_id))
        row["id"] = new_id
        for path, value in changes.items():
            put(row, path.replace("__", "."), value)
        self.ctx["evidence"][new_id] = row
        return row

    def drop(self, *evidence_ids):
        for evidence_id in evidence_ids:
            del self.ctx["evidence"][evidence_id]

    def decide(self, line=None, **scope):
        line = line or {**BASE_SCOPE, **scope}
        rows = sorted((r for r in self.ctx["evidence"].values() if r["measure_id"] == line["measure_id"]), key=lambda r: r["id"])
        decision = decide.decide_scope(line, rows, self.ctx, rules(), self.runs)
        decide.apply_review(decision, self.review)
        return decision


def candidate(decision, evidence_id):
    return next(c for c in decision["candidates"] if c["evidence_id"] == evidence_id)


class GateCases(unittest.TestCase):
    """FR-23: one invented case for each gate and each answer."""

    def test_each_case_gives_its_answer_and_reasons(self):
        listed = json.loads((FIXTURE / "cases.json").read_text(encoding="utf-8"))
        for case in listed["cases"]:
            with self.subTest(case["name"]):
                world = World()
                row = world.row(case.get("row", listed["default_row"]))
                targets = {"evidence": row, "source": world.ctx["sources"][row["source_id"]], "measure": world.ctx["measures"][row["measure_id"]],
                           "cohort": world.ctx["cohorts"].get(row["cohort_id"])}
                for target, changes in case.get("patch", {}).items():
                    for path, value in changes.items():
                        put(targets[target], path, value)
                answers, reasons = gates.evaluate(row, {**BASE_SCOPE, **case.get("scope", {})}, world.ctx)
                self.assertEqual(answers[case["gate"]], case["answer"])
                for code in case["reasons"]:
                    self.assertIn(code, reasons)

    def test_every_gate_has_a_case_for_every_answer_the_rules_give_it(self):
        listed = json.loads((FIXTURE / "cases.json").read_text(encoding="utf-8"))["cases"]
        seen = {(case["gate"], case["answer"]) for case in listed}
        for gate in rules()["gates"]:
            if gate["id"] not in gates.ROW_GATES:
                continue
            self.assertIn((gate["id"], "pass"), seen)
            for answer in ("fail", "unknown"):
                if answer in gate["reason_codes"]:
                    self.assertIn((gate["id"], answer), seen)

    def test_answers_are_only_the_four_words(self):
        world = World()
        for row in world.ctx["evidence"].values():
            answers, _ = gates.evaluate(row, {**BASE_SCOPE, "measure_id": row["measure_id"]}, world.ctx)
            self.assertEqual(tuple(answers), gates.ROW_GATES)
            self.assertLessEqual(set(answers.values()), {"pass", "fail", "unknown", "not_applicable"})

    def test_a_reason_stands_beside_every_answer_that_is_not_pass(self):
        world = World()
        for row in world.ctx["evidence"].values():
            for kind in gates.KIND_SHORT:
                answers, reasons = gates.evaluate(row, {**BASE_SCOPE, "measure_id": row["measure_id"], "kind": kind}, world.ctx)
                if any(answer in ("fail", "unknown") for answer in answers.values()):
                    self.assertTrue(reasons, row["id"])

    def test_original_not_read_for_every_imported_row_without_artifact(self):
        # FR-12
        world = World()
        for through in ("longevity-ranges", "nhanes-lab-percentiles", "lifefrom-ri"):
            row = world.add(WOMEN_A, f"marker-b.invented-import.{through}", through=through, artifact_id=None, status="imported_unverified", verification=None)
            answers, reasons = gates.evaluate(row, BASE_SCOPE, world.ctx)
            self.assertEqual(answers["PROVENANCE"], "unknown")
            self.assertIn("ORIGINAL_NOT_READ", reasons)


class Partition(unittest.TestCase):
    """Gate PARTITION: the set of one source, whole, with the split that the source publishes."""

    def setUp(self):
        self.world = World()
        self.first = self.world.row(WOMEN_A)

    def answer(self, *rows):
        return gates.partition(list(rows), BASE_SCOPE, self.world.ctx)

    def test_one_row_passes(self):
        self.assertEqual(self.answer(self.first), ("pass", []))

    def test_bands_that_touch_pass(self):
        older = self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-65-80", age__from="65", age__to="80")
        self.assertEqual(self.answer(self.first, older), ("pass", []))

    def test_bands_that_share_an_age_fail(self):
        older = self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-60-80", age__from="60", age__to="80")
        self.assertEqual(self.answer(self.first, older), ("fail", ["STRATA_OVERLAP"]))

    def test_a_last_age_inside_both_bands_fails(self):
        self.first["age"]["to_included"] = True
        older = self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-65-80", age__from="65", age__to="80")
        self.assertEqual(self.answer(self.first, older), ("fail", ["STRATA_OVERLAP"]))

    def test_bands_in_months_and_years_are_compared(self):
        babies = self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.girls", age__from="0", age__to="240", age__unit="months")
        self.assertEqual(self.answer(self.first, babies), ("fail", ["STRATA_OVERLAP"]))

    def test_all_ages_beside_a_band_fails(self):
        everyone = self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.all-ages", sex="all", age={**NO_AGE, "state": "all"})
        self.assertEqual(self.answer(self.first, everyone), ("fail", ["STRATA_OVERLAP"]))

    def test_steps_of_one_scale_are_not_an_overlap(self):
        steps = [self.world.row(f"marker-b.guideline-h-0000.dl.step-{n}") for n in (1, 2)]
        self.assertEqual(self.answer(*steps), ("pass", []))

    def test_the_same_band_in_two_units_is_not_an_overlap(self):
        other_unit = self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65-g", unit="g/L", low="0.100", high="0.200")
        self.assertEqual(self.answer(self.first, other_unit), ("pass", []))

    def test_rows_of_two_sources_fail(self):
        self.assertEqual(self.answer(self.first, self.world.row(WOMEN_C))[1], ["STRATA_FROM_SEVERAL_SOURCES", "STRATA_OVERLAP"])

    def test_a_row_worked_out_from_a_quotation_is_unknown(self):
        self.first["derivation"]["type"] = "read_from_quotation"
        self.assertEqual(self.answer(self.first), ("unknown", ["PARTITION_NOT_DESCRIBED"]))


class DecisionTable(unittest.TestCase):
    """FR-24 to FR-26, FR-28: the rows of the decision table."""

    def setUp(self):
        self.world = World()

    def test_not_applicable_when_the_scope_says_so(self):
        decision = self.world.decide(line={**BASE_SCOPE, "kind": "critical_limit", "not_applicable": "KIND_HAS_NO_MEANING_FOR_MEASURE"})
        self.assertEqual((decision["state"], decision["reasons"], decision["candidates"]), ("not_applicable", ["KIND_HAS_NO_MEANING_FOR_MEASURE"], []))

    def test_insufficient_when_no_set_passes(self):
        decision = self.world.decide(region="US")
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertEqual(decision["reasons"][0], "REGION_NOT_COVERED")
        self.assertEqual(decision["selected_evidence_ids"], [])
        self.assertTrue(all(c["disposition"] == "excluded" for c in decision["candidates"]))

    def test_insufficient_gives_only_the_reasons_of_sources_of_the_region(self):
        # the laboratory is of the region; the compiled list and standard F are of other places and say nothing here
        self.world.drop(WOMEN_A, WOMEN_C)
        for n in range(3):
            self.world.add("marker-b.compilation-k-0000.ri.age-missing", f"marker-b.compilation-k-0000.ri.age-missing-{n}")
        reasons = self.world.decide()["reasons"]
        self.assertEqual(reasons[0], "LOCAL_LABORATORY_VALUE")
        for code in ("REGION_NOT_COVERED", "ORIGINAL_NOT_READ", "AGE_NOT_REPORTED", "CURRENTNESS_UNKNOWN"):
            self.assertNotIn(code, reasons)
        # no source of the region at all: that is the only reason
        self.world.drop("marker-b.laboratory-e-0000.ri.women-18-65")
        self.assertEqual(self.world.decide()["reasons"], ["REGION_NOT_COVERED"])

    def test_insufficient_names_a_kind_without_rows(self):
        self.assertEqual(self.world.decide(kind="therapeutic_target")["reasons"], ["NO_EVIDENCE_OF_KIND"])

    def test_insufficient_names_a_measure_without_rows(self):
        self.world.drop(*list(self.world.ctx["evidence"]))
        self.assertEqual(self.world.decide()["reasons"], ["NO_EVIDENCE_FOR_MEASURE"])

    def test_two_standards_that_differ_give_conflict(self):
        # FR-26
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("conflict", None))
        self.assertEqual(decision["reasons"], ["SOURCES_DIFFER_NO_APPROVED_METHOD"])
        self.assertEqual(decision["selected_evidence_ids"], [])
        for evidence_id in (WOMEN_A, WOMEN_C):
            self.assertEqual(candidate(decision, evidence_id)["disposition"], "alternative")
            self.assertIn("SOURCES_DIFFER_NO_APPROVED_METHOD", candidate(decision, evidence_id)["reasons"])

    def test_two_sources_of_one_cluster_that_differ_give_conflict(self):
        self.world.source_of(WOMEN_C)["independence_cluster"] = "standard-a"
        self.assertEqual(self.world.decide()["state"], "conflict")

    def test_one_set_is_a_candidate_pending_selected(self):
        decision = self.world.decide(sex="male")
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "selected"))
        self.assertEqual(decision["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "METHOD_NOT_SIGNED"])
        self.assertEqual((decision["selected_evidence_ids"], decision["selected_source_ids"]), ([MEN_A], ["standard-a-0000"]))
        self.assertEqual(candidate(decision, MEN_A)["disposition"], "selected")
        self.assertEqual(decision["age_coverage"], [{"from": "18", "to": "65"}])
        self.assertEqual(decision["caveats"], ["AGE_COVERAGE_PARTIAL"])

    def test_independent_sources_that_agree_give_one_candidate(self):
        self.world.row(WOMEN_C).update(low="10", high="20.00")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "selected"))
        self.assertEqual(decision["reasons"], ["SOURCES_AGREE", "METHOD_NOT_SIGNED"])
        self.assertEqual(decision["selected_source_ids"], ["standard-a-0000"])
        self.assertEqual(candidate(decision, WOMEN_C)["disposition"], "alternative")

    def test_sources_with_their_own_stated_countries_are_pending_multiple_contextual(self):
        self.world.cohort_of(WOMEN_A)["countries"] = ["DK", "SE"]
        self.world.cohort_of(WOMEN_C)["countries"] = ["FR", "IT"]
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "multiple_contextual"))
        self.assertEqual(decision["reasons"], ["DIFFERENT_STATED_CONTEXT", "METHOD_NOT_SIGNED"])
        self.assertEqual(decision["selected_source_ids"], ["standard-a-0000", "standard-c-0000"])

    def test_countries_stated_by_one_source_only_stay_a_conflict(self):
        self.world.cohort_of(WOMEN_A)["countries"] = ["DK", "SE"]
        self.assertEqual(self.world.decide()["state"], "conflict")

    def test_sources_that_share_a_country_stay_a_conflict(self):
        self.world.cohort_of(WOMEN_A)["countries"] = ["DK", "SE"]
        self.world.cohort_of(WOMEN_C)["countries"] = ["SE", "FR"]
        self.assertEqual(self.world.decide()["state"], "conflict")

    def test_a_superseded_source_never_answers_as_current(self):
        # rules 2.3: ATP III of 2001 must not answer as current
        self.world.source_of(WOMEN_C)["status"] = "superseded"
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"], decision["caveats"]), ("machine_candidate", ["standard-a-0000"], ["AGE_COVERAGE_PARTIAL"]))
        self.assertEqual(candidate(decision, WOMEN_C)["disposition"], "excluded")
        self.assertIn("SOURCE_SUPERSEDED", candidate(decision, WOMEN_C)["reasons"])
        self.world.drop(WOMEN_A)
        alone = self.world.decide()
        self.assertEqual((alone["state"], alone["selected_source_ids"], alone["reasons"][0]), ("insufficient_evidence", [], "SOURCE_SUPERSEDED"))

    def test_a_source_of_unknown_currentness_answers_only_when_nothing_is_in_force(self):
        self.world.source_of(WOMEN_C)["status"] = "unknown"
        self.assertEqual(self.world.decide()["selected_source_ids"], ["standard-a-0000"])
        self.world.drop(WOMEN_A)
        alone = self.world.decide()
        self.assertEqual((alone["state"], alone["selected_source_ids"]), ("machine_candidate", ["standard-c-0000"]))
        self.assertEqual(alone["caveats"], ["CURRENTNESS_UNKNOWN", "AGE_COVERAGE_PARTIAL"])

    def test_a_retracted_source_is_never_chosen(self):
        self.world.drop(WOMEN_C)
        self.world.source_of(WOMEN_A)["status"] = "retracted"
        decision = self.world.decide()
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertIn("SOURCE_RETRACTED", decision["reasons"])

    def test_a_set_is_taken_whole_or_not_at_all(self):
        # FR-25
        self.world.drop(WOMEN_C)
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-65-80", age__from="65", age__to="80", age__to_included=None)
        decision = self.world.decide()
        # DECISIONS D-32: an unknown in one row makes the whole set conditional; the row that passes is not taken alone
        self.assertEqual((decision["state"], decision["caveats"][0]), ("conditional_candidate", "AGE_BOUND_INCLUSION_UNKNOWN"))
        self.assertEqual(len(decision["selected_evidence_ids"]), 2)
        self.world.row("marker-b.standard-a-0000.ri.women-65-80")["status"] = "contested"
        stopped = self.world.decide()
        self.assertEqual(stopped["state"], "insufficient_evidence")
        self.assertEqual(candidate(stopped, WOMEN_A)["gates"]["PARTITION"], "unknown")
        self.assertIn("SET_NOT_WHOLE", candidate(stopped, WOMEN_A)["reasons"])

    def test_a_whole_set_of_two_bands_covers_both(self):
        self.world.drop(WOMEN_C)
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-65-80", age__from="65", age__to="80")
        decision = self.world.decide()
        self.assertEqual(decision["selected_evidence_ids"], [WOMEN_A, "marker-b.standard-a-0000.ri.women-65-80"])
        self.assertEqual(decision["age_coverage"], [{"from": "18", "to": "80"}])

    def test_bands_that_overlap_stop_the_set(self):
        self.world.drop(WOMEN_C)
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-60-80", age__from="60", age__to="80")
        decision = self.world.decide()
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertEqual(candidate(decision, WOMEN_A)["gates"]["PARTITION"], "fail")
        self.assertIn("STRATA_OVERLAP", decision["reasons"])

    def test_steps_of_a_guideline_are_one_set(self):
        decision = self.world.decide(kind="decision_limit", region="CN")
        self.assertEqual(decision["state"], "machine_candidate")
        self.assertEqual(len(decision["selected_evidence_ids"]), 2)
        self.assertEqual((decision["age_coverage"], decision["caveats"]), ([{"from": "0", "to": None}], []))

    def guideline(self, **scope):
        return self.world.decide(**{"kind": "decision_limit", "region": "CN", **scope})

    def test_a_guideline_that_names_the_test_and_not_the_tube_passes_with_a_caveat(self):
        # DECISIONS D-27
        self.world.cohort_of(STEP_1)["specimen"] = "not_reported"
        decision = self.guideline()
        self.assertEqual((decision["state"], decision["caveats"]), ("machine_candidate", ["SPECIMEN_NOT_STATED_BY_GUIDELINE"]))
        for step in (STEP_1, STEP_2):
            found = candidate(decision, step)
            self.assertEqual((found["disposition"], found["gates"]["IDENTITY"]), ("selected", "pass"))
            self.assertIn("SPECIMEN_NOT_STATED_BY_GUIDELINE", found["reasons"])

    def test_no_caveat_when_the_guideline_states_the_specimen(self):
        decision = self.guideline()
        self.assertEqual((decision["state"], decision["caveats"]), ("machine_candidate", []))
        self.assertEqual(candidate(decision, STEP_1)["reasons"], ["ONLY_ELIGIBLE_CLUSTER"])

    def test_for_a_measure_of_the_exception_list_the_specimen_must_be_stated(self):
        # DECISIONS D-27: glucose is the named exception
        self.assertEqual(rules()["specimen_must_be_stated"], ["fasting-glucose"])
        self.assertEqual(gates.context(FIXTURE / "data")["specimen_must_be_stated"], ("fasting-glucose",))
        self.world.cohort_of(STEP_1)["specimen"] = "not_reported"
        self.world.ctx["specimen_must_be_stated"] = ("marker-b",)
        decision = self.guideline()
        self.assertEqual((decision["state"], decision["caveats"]), ("conditional_candidate", ["SPECIMEN_UNKNOWN"]))
        self.assertEqual(candidate(decision, STEP_1)["gates"]["IDENTITY"], "unknown")

    def test_adults_means_women_and_men_and_the_decision_says_so(self):
        # DECISIONS D-26: set by the extraction as sex all with the reason; the gate accepts it and carries the caveat
        self.world.row(STEP_1)["reasons"] = ["SEX_NOT_SPLIT_BY_SOURCE"]
        for sex in ("female", "male"):
            decision = self.guideline(sex=sex)
            self.assertEqual((decision["state"], decision["caveats"]), ("machine_candidate", ["SEX_NOT_SPLIT_BY_SOURCE"]))
            self.assertIn("SEX_NOT_SPLIT_BY_SOURCE", candidate(decision, STEP_1)["reasons"])
            self.assertNotIn("SEX_NOT_SPLIT_BY_SOURCE", candidate(decision, STEP_2)["reasons"])

    def test_both_caveats_stand_before_the_others(self):
        self.world.row(STEP_1)["reasons"] = ["SEX_NOT_SPLIT_BY_SOURCE"]
        self.world.cohort_of(STEP_1)["specimen"] = "not_reported"
        self.world.row(STEP_1)["age"] = {"state": "stated", "from": "18", "from_included": True, "to": None, "to_included": None, "unit": "years"}
        self.world.row(STEP_2)["age"] = dict(self.world.row(STEP_1)["age"])
        self.assertEqual(self.guideline()["caveats"], ["SEX_NOT_SPLIT_BY_SOURCE", "SPECIMEN_NOT_STATED_BY_GUIDELINE", "AGE_COVERAGE_PARTIAL"])

    def test_a_reference_interval_of_people_without_a_stated_sex_is_at_most_conditional(self):
        # DECISIONS D-26, last sentence
        self.world.drop(WOMEN_C)
        self.world.row(WOMEN_A).update(sex="all", reasons=["SEX_NOT_SPLIT_BY_SOURCE"])
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["caveats"][0]), ("conditional_candidate", "SEX_NOT_REPORTED"))
        self.assertIn("SEX_NOT_REPORTED", candidate(decision, WOMEN_A)["reasons"])
        self.assertNotIn("SEX_NOT_SPLIT_BY_SOURCE", decision["caveats"])

    def test_adults_as_a_printed_word_answers_the_general_question_with_a_caveat(self):
        # DECISIONS D-30: the word is stored, never 18
        for step in (STEP_1, STEP_2):
            self.world.row(step)["age"] = {**NO_AGE, "state": "adults"}
        decision = self.guideline()
        self.assertEqual((decision["state"], decision["caveats"], decision["age_coverage"]), ("machine_candidate", ["AGE_ADULTS_AS_PRINTED"], []))
        self.assertIn("AGE_ADULTS_AS_PRINTED", candidate(decision, STEP_1)["reasons"])
        self.assertEqual(self.world.row(STEP_1)["age"]["from"], None)

    def test_children_and_older_persons_as_printed_words_are_a_group_of_their_own(self):
        for word in ("children", "older_persons"):
            world = World()
            world.add(STEP_1, "marker-b.guideline-h-0000.dl.step-1.group", age={**NO_AGE, "state": word})
            decision = world.decide(kind="decision_limit", region="CN")
            found = candidate(decision, "marker-b.guideline-h-0000.dl.step-1.group")
            self.assertEqual((found["gates"]["SCOPE"], found["disposition"]), ("fail", "excluded"))
            self.assertIn("AGE_GROUP_OTHER", found["reasons"])
            self.assertEqual((decision["state"], len(decision["selected_evidence_ids"])), ("machine_candidate", 2))

    def test_adults_as_a_word_beside_a_band_in_numbers_of_the_same_statement_is_an_overlap(self):
        self.world.add(STEP_1, "marker-b.guideline-h-0000.dl.step-1.adults", age={**NO_AGE, "state": "adults"})
        self.world.row(STEP_1)["age"] = {"state": "stated", "from": "60", "from_included": True, "to": None, "to_included": None, "unit": "years"}
        decision = self.guideline()
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertIn("STRATA_OVERLAP", decision["reasons"])

    def secondary(self, relation, target, fetched=False):
        source = self.world.source_of(STEP_1)
        source["relations"] = [{"type": relation, "target": target}]
        if target != source["id"]:
            self.world.ctx["sources"][target] = {**source, "id": target, "relations": []}
            if fetched:
                self.world.ctx["artifacts"]["invented-original@000000000000"] = {"id": "invented-original@000000000000", "source_id": target, "sha256": "0" * 64}
        return self.guideline()

    def test_a_summary_answers_with_a_caveat_when_the_original_is_not_at_hand(self):
        # DECISIONS D-31
        for target in ("guideline-h-0000", "invented-original-0000"):
            self.setUp()
            decision = self.secondary("summary_of", target)
            self.assertEqual((decision["state"], decision["caveats"]), ("machine_candidate", ["SECONDARY_DOCUMENT"]))
            self.assertIn("SECONDARY_DOCUMENT", candidate(decision, STEP_1)["reasons"])

    def test_a_summary_does_not_answer_when_the_original_was_fetched(self):
        decision = self.secondary("summary_of", "invented-original-0000", fetched=True)
        self.assertEqual((decision["state"], decision["reasons"], decision["caveats"]), ("insufficient_evidence", ["ORIGINAL_TO_BE_READ"], []))
        self.assertEqual(candidate(decision, STEP_1)["gates"]["PROVENANCE"], "unknown")

    def test_a_copy_on_another_site_says_that_it_was_not_compared(self):
        decision = self.secondary("copy_of", "guideline-h-0000")
        self.assertEqual((decision["state"], decision["caveats"]), ("machine_candidate", ["COPY_NOT_COMPARED"]))

    def test_the_range_of_a_limit_is_never_a_band_of_values(self):
        # the ACG prints the range in which the upper limit of ALT lies: the row is kept and answers nothing
        self.world.drop(STEP_2)
        self.world.row(STEP_1)["reasons"] = ["RANGE_OF_A_LIMIT"]
        decision = self.guideline()
        found = candidate(decision, STEP_1)
        self.assertEqual((found["gates"]["KIND"], found["disposition"]), ("unknown", "excluded"))
        self.assertIn("RANGE_OF_A_LIMIT", found["reasons"])
        self.assertEqual((decision["state"], decision["selected_evidence_ids"]), ("insufficient_evidence", []))

    def test_a_caveat_is_never_the_reason_why_there_is_nothing(self):
        self.world.cohort_of(STEP_1)["specimen"] = "not_reported"
        decision = self.guideline(region="US")
        self.assertEqual((decision["state"], decision["reasons"], decision["caveats"]), ("insufficient_evidence", ["REGION_NOT_COVERED"], []))

    def test_a_source_of_another_country_does_not_answer_a_region(self):
        # FR-28
        self.world.drop(WOMEN_A, WOMEN_C)
        decision = self.world.decide()
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertIn("REGION_NOT_COVERED", candidate(decision, "marker-b.standard-f-0000.ri.women-18-65")["reasons"])

    def test_stored_runs_are_named_and_do_not_decide(self):
        # FR-22
        run = {"id": "run.invented", "status": "not_applicable", "reasons": ["METHOD_INPUTS_MISSING"], "inputs": [{"evidence_id": WOMEN_A, "revision": 1, "role": "a"}, {"evidence_id": WOMEN_C, "revision": 1, "role": "b"}]}
        self.world.runs = [run, {**run, "id": "run.invented-elsewhere", "inputs": [{"evidence_id": MEN_A, "revision": 1, "role": "a"}]}]
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["run_ids"]), ("conflict", ["run.invented"]))
        self.assertEqual(decision["reasons"], ["SOURCES_DIFFER_NO_APPROVED_METHOD", "METHOD_INPUTS_MISSING"])
        self.world.runs = [{**run, "status": "completed", "reasons": []}]
        settled = self.world.decide()
        self.assertEqual((settled["state"], settled["reasons"]), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD"]))


class Conditional(unittest.TestCase):
    """DECISIONS D-32: unknown makes an answer conditional; wrong stops it."""

    def setUp(self):
        self.world = World()
        self.world.drop(WOMEN_C)

    def test_an_unknown_gives_a_conditional_candidate_that_carries_the_condition(self):
        self.world.row(WOMEN_A)["sex"] = "not_reported"
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("conditional_candidate", "conditional"))
        self.assertEqual(decision["caveats"], ["SEX_NOT_REPORTED", "AGE_COVERAGE_PARTIAL"])
        self.assertEqual(decision["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "METHOD_NOT_SIGNED"])
        found = candidate(decision, WOMEN_A)
        self.assertEqual((found["disposition"], found["gates"]["SCOPE"]), ("selected", "unknown"))
        self.assertEqual(self.world.row(WOMEN_A)["sex"], "not_reported")

    def test_each_unknown_is_a_condition_in_the_order_of_the_gates(self):
        self.world.row(WOMEN_A).update(sex="not_reported", high_included=None, age=NO_AGE)
        self.world.cohort_of(WOMEN_A)["specimen"] = "not_reported"
        self.world.cohort_of(WOMEN_A)["assay"]["traceable_to"] = None
        decision = self.world.decide()
        self.assertEqual(decision["state"], "conditional_candidate")
        self.assertEqual(decision["caveats"], ["SPECIMEN_UNKNOWN", "SEX_NOT_REPORTED", "AGE_NOT_REPORTED", "BOUND_INCLUSION_UNKNOWN", "TRACEABILITY_NOT_REPORTED"])
        self.assertEqual(decision["age_coverage"], [])

    def test_with_a_signed_method_it_becomes_conditional_and_never_selected(self):
        self.world.row(WOMEN_A)["sex"] = "not_reported"
        self.world.review = {"state": "signed", "signoff": {"reviewer": "Invented Reviewer R"}, "reasons": []}
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("conditional", None))
        self.assertEqual(decision["caveats"][0], "SEX_NOT_REPORTED")

    def second(self, **changes):
        self.world.add(WOMEN_A, WOMEN_C, source_id="standard-c-0000", cohort_id="standard-c-0000:reference-people", artifact_id="standard-c-0000@cccccccccccc",
                       verification__artifact_sha256="c" * 64, **changes)

    def test_a_full_answer_comes_before_a_conditional_one_that_says_the_same(self):
        self.second(sex="not_reported")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("machine_candidate", ["standard-a-0000"]))
        # it is not chosen, and it does not vanish: it is listed beside the answer as saying the same
        self.assertEqual(candidate(decision, WOMEN_C)["disposition"], "alternative")
        self.assertIn("SEX_NOT_REPORTED", candidate(decision, WOMEN_C)["reasons"])
        self.assertIn("SOURCES_AGREE", candidate(decision, WOMEN_C)["reasons"])

    def test_an_original_with_a_condition_comes_before_a_full_summary_that_says_the_same(self):
        # DECISIONS D-31: the summary is the better filled form; the original answers, with its condition
        self.second(sex="not_reported")
        self.world.source_of(WOMEN_A)["relations"] = [{"type": "summary_of", "target": "standard-a-0000"}]
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("conditional_candidate", ["standard-c-0000"]))
        self.assertEqual(decision["reasons"][:2], ["SOURCES_AGREE", "ORIGINAL_BEFORE_SUMMARY"])
        self.assertIn("SEX_NOT_REPORTED", decision["caveats"])
        self.assertEqual(candidate(decision, WOMEN_A)["disposition"], "alternative")
        self.assertIn("SOURCES_AGREE", candidate(decision, WOMEN_A)["reasons"])
        # two summaries, or two originals: the full one stays the answer
        self.world.source_of(WOMEN_C)["relations"] = [{"type": "summary_of", "target": "standard-c-0000"}]
        self.assertEqual(self.world.decide()["selected_source_ids"], ["standard-a-0000"])

    def test_a_better_filled_form_does_not_win(self):
        # DECISIONS D-37: a conditional source that says something else is shown beside the full one, as a disagreement
        self.second(sex="not_reported", low="11.0")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("conflict", []))
        self.assertEqual({candidate(decision, i)["disposition"] for i in (WOMEN_A, WOMEN_C)}, {"alternative"})
        self.assertEqual(decision["caveats"][0], "SEX_NOT_REPORTED")

    def test_a_conditional_source_for_other_people_does_not_disturb_the_full_one(self):
        self.second(sex="not_reported", low="11.0", age={"state": "stated", "from": "70", "from_included": True, "to": "80", "to_included": False, "unit": "years"})
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("machine_candidate", ["standard-a-0000"]))
        self.assertEqual(candidate(decision, WOMEN_C)["disposition"], "alternative")
        self.assertIn("SOURCES_NOT_COMPARABLE", candidate(decision, WOMEN_C)["reasons"])

    def test_conditional_answers_that_disagree_are_a_conflict(self):
        self.world.row(WOMEN_A)["sex"] = "not_reported"
        self.world.add(WOMEN_A, WOMEN_C, source_id="standard-c-0000", cohort_id="standard-c-0000:reference-people", artifact_id="standard-c-0000@cccccccccccc",
                       verification__artifact_sha256="c" * 64, low="11.0")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"], decision["reasons"]), ("conflict", None, ["SOURCES_DIFFER_NO_APPROVED_METHOD"]))

    def test_a_fail_always_stops(self):
        self.world.row(WOMEN_A)["sex"] = "not_reported"
        for change in ({"region": "US"}, {"kind": "decision_limit"}):
            self.assertEqual(self.world.decide(**change)["state"], "insufficient_evidence", change)
        self.world.row(WOMEN_A)["unit"] = "invented units"
        self.assertEqual(self.world.decide()["state"], "insufficient_evidence")

    def test_a_number_that_no_program_found_never_answers(self):
        self.world.row(WOMEN_A).update(sex="not_reported", status="imported_unverified", verification=None)
        decision = self.world.decide()
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertEqual(candidate(decision, WOMEN_A)["gates"]["PROVENANCE"], "unknown")

    def test_one_study_one_laboratory_a_survey_or_a_list_never_answers(self):
        for kind in ("primary_study", "laboratory_handbook", "population_survey", "compiled_dataset", "named_person", "commercial_list"):
            world = World()
            world.drop(WOMEN_C)
            world.row(WOMEN_A)["sex"] = "not_reported"
            world.source_of(WOMEN_A)["type"] = kind
            self.assertEqual(world.decide()["state"], "insufficient_evidence", kind)

    def test_a_superseded_source_never_answers_also_with_a_condition(self):
        self.world.row(WOMEN_A)["sex"] = "not_reported"
        self.world.source_of(WOMEN_A)["status"] = "superseded"
        self.assertEqual(self.world.decide()["state"], "insufficient_evidence")

    def test_a_kind_that_nobody_read_never_answers(self):
        self.world.row(WOMEN_A).update(sex="not_reported", reasons=["KIND_TO_BE_READ"])
        self.assertEqual(self.world.decide()["state"], "insufficient_evidence")


class Situations(unittest.TestCase):
    """DECISIONS D-33: answers by situation."""

    def setUp(self):
        self.world = World()
        self.world.drop(WOMEN_C)

    def context(self, kind, code, negated=False):
        return {"type": kind, "code": code, "words": code.replace("-", " "), "negated": negated}

    def test_not_pregnant_answers_the_general_question_with_the_words_shown(self):
        self.world.row(WOMEN_A)["context"] = [self.context("pregnancy", "pregnant", True)]
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "selected"))
        self.assertEqual(decision["caveats"], ["NOT_PREGNANT_AS_PRINTED", "AGE_COVERAGE_PARTIAL"])

    def test_values_by_fasting_are_one_answer_by_situation(self):
        self.world.row(WOMEN_A)["context"] = [self.context("fasting", "fasting")]
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65.non-fasting", context=[self.context("fasting", "non-fasting")], high="24.0")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "multiple_contextual"))
        self.assertEqual(decision["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "VALUES_BY_SITUATION", "METHOD_NOT_SIGNED"])
        self.assertEqual(len(decision["selected_evidence_ids"]), 2)
        self.assertEqual(decision["selected_source_ids"], ["standard-a-0000"])

    def test_values_by_analyser_and_by_material_are_by_situation_too(self):
        self.world.row(WOMEN_A)["context"] = [self.context("method", "invented-analyser-1")]
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65.analyser-2", context=[self.context("method", "invented-analyser-2")], high="24.0")
        self.assertEqual(self.world.decide()["pending_state"], "multiple_contextual")
        world = World()
        world.drop(WOMEN_C)
        plasma = copy.deepcopy(world.cohort_of(WOMEN_A))
        plasma.update(id="standard-a-0000:plasma", specimen="plasma")
        world.ctx["cohorts"]["standard-a-0000:plasma"] = plasma
        world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65.plasma", cohort_id="standard-a-0000:plasma", high="24.0")
        decision = world.decide()
        self.assertEqual((decision["pending_state"], len(decision["selected_evidence_ids"])), ("multiple_contextual", 2))

    def test_one_situation_alone_is_an_answer_that_shows_it(self):
        self.world.row(WOMEN_A)["context"] = [self.context("fasting", "fasting")]
        decision = self.world.decide()
        self.assertEqual((decision["pending_state"], decision["caveats"]), ("selected", ["SITUATION_AS_PRINTED", "AGE_COVERAGE_PARTIAL"]))

    def test_the_same_situation_twice_for_the_same_people_is_an_overlap(self):
        self.world.row(WOMEN_A)["context"] = [self.context("fasting", "fasting")]
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65.again", context=[self.context("fasting", "fasting")], high="24.0")
        decision = self.world.decide()
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertIn("STRATA_OVERLAP", decision["reasons"])

    def goal(self, step, code):
        self.world.row(step).update(kind="therapeutic_target", stage=None, context=[self.context("risk_group", code)])

    def test_a_goal_is_given_by_group(self):
        self.goal(STEP_1, "invented-low-risk")
        self.goal(STEP_2, "invented-high-risk")
        decision = self.world.decide(kind="therapeutic_target", region="CN")
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "multiple_contextual"))
        self.assertIn("VALUES_BY_SITUATION", decision["reasons"])
        self.assertEqual(len(decision["selected_evidence_ids"]), 2)

    def test_a_goal_for_one_group_shows_the_group(self):
        self.goal(STEP_1, "invented-low-risk")
        self.world.drop(STEP_2)
        decision = self.world.decide(kind="therapeutic_target", region="CN")
        self.assertEqual((decision["pending_state"], decision["caveats"]), ("selected", ["SITUATION_AS_PRINTED"]))

    def test_a_limit_for_a_group_does_not_answer_the_general_limit(self):
        self.world.row(STEP_1)["context"] = [self.context("risk_group", "invented-high-risk")]
        decision = self.world.decide(kind="decision_limit", region="CN")
        self.assertEqual(decision["selected_evidence_ids"], [STEP_2])
        self.assertIn("CONTEXT_OTHER", candidate(decision, STEP_1)["reasons"])


class LikeWithLike(unittest.TestCase):
    """CONFLICT compares like with like: same people, units with a stored factor, steps as scales."""

    def setUp(self):
        self.world = World()

    def states(self, **scope):
        decision = self.world.decide(**scope)
        return decision["state"], decision["reasons"][:2]

    def test_the_same_bounds_in_another_unit_with_a_stored_factor_agree(self):
        # 10.0 to 20.0 mg/dL is 1.0 to 2.0 mmol/L with the invented molar mass 100
        self.world.row(WOMEN_C).update(low="1.0", high="2.0", unit="mmol/L")
        self.assertEqual(self.states(), ("machine_candidate", ["SOURCES_AGREE", "METHOD_NOT_SIGNED"]))
        self.world.row(WOMEN_C)["high"] = "2.1"
        self.assertEqual(self.states(), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD"]))

    def test_a_rounded_value_agrees_at_the_figures_that_the_other_prints(self):
        # 10.4 mg/dL is 1.04 mmol/L; a source that prints one decimal says 1.0
        self.world.row(WOMEN_A)["low"] = "10.4"
        self.world.row(WOMEN_C).update(low="1.0", high="2.0", unit="mmol/L")
        self.assertEqual(self.states()[0], "machine_candidate")
        self.world.row(WOMEN_A)["low"] = "10.6"
        self.assertEqual(self.states()[0], "conflict")

    def test_another_name_of_the_unit_is_the_same_unit(self):
        self.world.row(WOMEN_C).update(low="10.0", high="20", unit="invented mg in a dL")
        self.assertEqual(self.states()[0], "machine_candidate")

    def test_the_second_scale_is_not_compared_with_the_first(self):
        self.world.row(WOMEN_C).update(low="3", high="4", unit="invented scale")
        self.assertEqual(self.states(), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD", "SOURCES_NOT_COMPARABLE"]))

    def test_sources_for_ages_that_do_not_meet_are_not_set_against_each_other(self):
        self.world.row(WOMEN_C).update(age={"state": "stated", "from": "65", "from_included": True, "to": "80", "to_included": False, "unit": "years"})
        self.assertEqual(self.states(), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD", "SOURCES_NOT_COMPARABLE"]))

    def test_the_same_value_with_another_sign_is_for_a_person_to_look_at(self):
        self.world.row(WOMEN_C).update(low="10.0", high="20.0", high_included=False)
        self.assertEqual(self.states(), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD", "SOURCES_DIFFER_BY_STEP_OR_SIGN"]))

    def scale(self, source_suffix, steps):
        """Steps of a scale for marker-b in CN by a second guideline."""
        source = copy.deepcopy(self.world.source_of(STEP_1))
        source.update(id=f"guideline-{source_suffix}-0000", independence_cluster=f"guideline-{source_suffix}")
        self.world.ctx["sources"][source["id"]] = source
        for order, (low, high) in enumerate(steps, 1):
            self.world.add(STEP_1, f"marker-b.{source['id']}.dl.step-{order}", source_id=source["id"], low=low, high=high,
                           low_included=True if low else None, high_included=False if high else None,
                           form="two_sided" if low and high else "lower_only" if low else "upper_only",
                           stage={"name": f"Invented step {order}", "stage_kind": "band_of_a_scale", "order": order})

    def test_a_longer_scale_with_a_condition_comes_before_a_full_shorter_one_that_says_the_same(self):
        # DECISIONS D-35 across the two tiers: the longer scale answers, conditional; the full source is listed as agreeing
        self.world.row(STEP_1)["high_included"] = False
        self.scale("j", [(None, "20.0"), ("20.0", "30.0"), ("30.0", "40.0"), ("40.0", None)])
        for order in (1, 2, 3, 4):
            self.world.row(f"marker-b.guideline-j-0000.dl.step-{order}")["sex"] = "not_reported"
        decision = self.world.decide(kind="decision_limit", region="CN")
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("conditional_candidate", ["guideline-j-0000"]))
        self.assertEqual(decision["reasons"][:2], ["SOURCES_AGREE", "LONGER_SCALE_GIVEN"])
        self.assertIn("SEX_NOT_REPORTED", decision["caveats"])
        for step in (STEP_1, STEP_2):
            self.assertEqual(candidate(decision, step)["disposition"], "alternative")
        # a conditional scale that is not longer stays listed, and the full one answers
        for order in (3, 4):
            self.world.drop(f"marker-b.guideline-j-0000.dl.step-{order}")
        self.world.row("marker-b.guideline-j-0000.dl.step-2")["high"] = None
        decision = self.world.decide(kind="decision_limit", region="CN")
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("machine_candidate", ["guideline-h-0000"]))

    def test_scales_with_the_same_cut_points_agree(self):
        self.world.row(STEP_1)["high_included"] = False
        self.scale("j", [("20.0", "30.0"), ("30.0", None)])
        self.assertEqual(self.states(kind="decision_limit", region="CN"), ("machine_candidate", ["SOURCES_AGREE", "METHOD_NOT_SIGNED"]))

    def test_a_longer_scale_with_every_cut_point_of_the_shorter_agrees_and_is_given(self):
        # DECISIONS D-35
        self.world.row(STEP_1)["high_included"] = False
        self.scale("j", [(None, "20.0"), ("20.0", "30.0"), ("30.0", "40.0"), ("40.0", None)])
        decision = self.world.decide(kind="decision_limit", region="CN")
        self.assertEqual((decision["state"], decision["reasons"]), ("machine_candidate", ["SOURCES_AGREE", "LONGER_SCALE_GIVEN", "METHOD_NOT_SIGNED"]))
        self.assertEqual((decision["selected_source_ids"], len(decision["selected_evidence_ids"])), (["guideline-j-0000"], 4))
        self.assertEqual(candidate(decision, STEP_1)["disposition"], "alternative")
        self.assertIn("SOURCES_AGREE", candidate(decision, STEP_1)["reasons"])

    def test_the_exact_value_on_different_sides_is_a_conflict_also_for_one_point(self):
        # DECISIONS D-35: is 30.0 in the lower step or in the upper one?
        self.world.row(STEP_1).update(high_included=True)
        self.world.row(STEP_2).update(low_included=False)
        self.scale("j", [("20.0", "30.0"), ("30.0", None)])
        self.assertEqual(self.states(kind="decision_limit", region="CN"), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD", "SOURCES_DIFFER_BY_STEP_OR_SIGN"]))

    def test_scales_that_share_only_some_cut_points_are_not_forced(self):
        self.world.row(STEP_1)["high_included"] = False
        self.scale("j", [("20.0", "35.0"), ("35.0", None)])
        self.assertEqual(self.states(kind="decision_limit", region="CN"), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD", "SOURCES_DIFFER_BY_STEP_OR_SIGN"]))

    def test_a_band_written_with_another_end_is_for_a_person_to_look_at(self):
        # 20.0 to 30.0 with both ends inside, beside 20.0 to 29.9: the same step written in two ways, or not
        self.scale("j", [("20.0", "29.9"), ("30.0", None)])
        self.assertEqual(self.states(kind="decision_limit", region="CN"), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD", "SOURCES_DIFFER_BY_STEP_OR_SIGN"]))

    def test_one_limit_alone_is_set_beside_the_scale_of_another_source(self):
        # DECISIONS D-37: a summary that gives one limit does not hide a scale that puts it elsewhere
        self.world.drop(STEP_2)
        self.world.row(STEP_1).update(stage=None, low="35.0", high=None, high_included=None, form="lower_only")
        self.scale("j", [(None, "20.0"), ("20.0", "30.0"), ("30.0", None)])
        self.assertEqual(self.states(kind="decision_limit", region="CN"), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD"]))
        self.world.row(STEP_1).update(low="30.0")
        self.assertEqual(self.states(kind="decision_limit", region="CN")[0], "machine_candidate")
        self.world.row(STEP_1).update(low_included=False)
        self.assertEqual(self.states(kind="decision_limit", region="CN"), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD", "SOURCES_DIFFER_BY_STEP_OR_SIGN"]))

    def test_scales_with_no_cut_point_in_common_differ(self):
        self.scale("j", [("21.0", "31.0"), ("31.0", None)])
        self.assertEqual(self.states(kind="decision_limit", region="CN"), ("conflict", ["SOURCES_DIFFER_NO_APPROVED_METHOD"]))


class Purpose(unittest.TestCase):
    """DECISIONS D-36, D-38, D-39: what a limit is for, the conditions around it, for whom a region speaks, ages."""

    def setUp(self):
        self.world = World()
        self.world.drop(WOMEN_C)

    def note(self, kind, of, words="invented words"):
        return {"type": kind, "of": of, "words": words, "place": {"type": "pdf_text", "page": 3, "table": None, "row": "invented note", "column": None, "pattern": "invented note"}}

    def test_a_flag_a_sign_of_a_syndrome_and_a_limit_for_referral_never_answer(self):
        for purpose in gates.BESIDE_PURPOSES:
            world = World()
            world.drop(WOMEN_C)
            world.row(WOMEN_A)["purpose"] = purpose
            decision = world.decide()
            found = candidate(decision, WOMEN_A)
            self.assertEqual((decision["state"], found["disposition"], found["gates"]["SCOPE"]), ("insufficient_evidence", "excluded", "fail"), purpose)
            self.assertIn("PURPOSE_NOT_GENERAL", found["reasons"])
        for purpose in ("diagnosis", "classification", "risk", "goal", "reference", "screening"):
            world = World()
            world.drop(WOMEN_C)
            world.row(WOMEN_A)["purpose"] = purpose
            self.assertEqual(world.decide()["state"], "machine_candidate", purpose)

    def test_a_row_of_another_purpose_does_not_break_the_set_of_its_source(self):
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65.flag", purpose="laboratory_flag", high="18.0")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_evidence_ids"]), ("machine_candidate", [WOMEN_A]))

    def test_a_number_whose_purpose_nobody_read_does_not_answer(self):
        self.world.row(WOMEN_A)["purpose"] = None
        decision = self.world.decide()
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertEqual(candidate(decision, WOMEN_A)["gates"]["KIND"], "unknown")
        self.assertIn("PURPOSE_TO_BE_READ", candidate(decision, WOMEN_A)["reasons"])

    def test_only_for_a_disease_stops_the_general_answer(self):
        for of in ("disease", "syndrome"):
            self.world.row(WOMEN_A)["use_notes"] = [self.note("only_for", of)]
            decision = self.world.decide()
            self.assertEqual(decision["state"], "insufficient_evidence", of)
            self.assertIn("ONLY_FOR_A_DISEASE", candidate(decision, WOMEN_A)["reasons"])

    def test_a_goal_for_a_disease_or_a_group_is_an_answer_by_situation(self):
        # DECISIONS D-33 holds inside D-36: a goal is always for somebody
        for step, words in ((STEP_1, "invented disease"), (STEP_2, "invented other disease")):
            self.world.row(step).update(kind="therapeutic_target", purpose="goal", stage=None, use_notes=[self.note("only_for", "disease", words)])
        decision = self.world.decide(kind="therapeutic_target", region="CN")
        self.assertEqual((decision["state"], decision["pending_state"], len(decision["selected_evidence_ids"])), ("machine_candidate", "multiple_contextual", 2))
        self.assertIn("VALUES_BY_SITUATION", decision["reasons"])
        self.assertNotIn("ONLY_FOR_A_DISEASE", candidate(decision, STEP_1)["reasons"])
        self.world.drop(STEP_2)
        alone = self.world.decide(kind="therapeutic_target", region="CN")
        self.assertEqual((alone["pending_state"], alone["caveats"]), ("selected", ["SITUATION_AS_PRINTED"]))
        # the same note on a limit still stops it
        self.world.row(STEP_1).update(kind="decision_limit", purpose="diagnosis")
        self.assertIn("ONLY_FOR_A_DISEASE", candidate(self.world.decide(kind="decision_limit", region="CN"), STEP_1)["reasons"])

    def test_only_for_a_risk_group_is_an_answer_by_situation(self):
        self.world.row(WOMEN_A)["use_notes"] = [self.note("only_for", "risk_group", "invented low risk")]
        alone = self.world.decide()
        self.assertEqual((alone["pending_state"], alone["caveats"]), ("selected", ["SITUATION_AS_PRINTED", "AGE_COVERAGE_PARTIAL"]))
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65.high-risk", use_notes=[self.note("only_for", "risk_group", "invented high risk")], high="15.0")
        decision = self.world.decide()
        self.assertEqual((decision["pending_state"], len(decision["selected_evidence_ids"])), ("multiple_contextual", 2))
        self.assertIn("VALUES_BY_SITUATION", decision["reasons"])

    def test_the_other_notes_travel_and_do_not_stop(self):
        self.world.row(WOMEN_A)["use_notes"] = [self.note(kind, None) for kind in ("adjust_for", "confirm_with", "lasting", "together_with", "warning")] + [self.note("not_for", "people")]
        self.assertEqual(self.world.decide()["state"], "machine_candidate")

    def test_not_fasting_is_a_situation_like_fasting(self):
        fasting = {"type": "fasting", "code": "fasting", "words": "fasting", "negated": False}
        self.world.row(WOMEN_A)["context"] = [fasting]
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-18-65.not-fasting", context=[{**fasting, "negated": True}], high="24.0")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"], len(decision["selected_evidence_ids"])), ("machine_candidate", "multiple_contextual", 2))

    def test_a_report_of_bodies_of_two_regions_answers_for_those_two_and_not_for_the_world(self):
        # DECISIONS D-38
        self.world.source_of(WOMEN_A).update(issuer_region="JOINT", jurisdiction=["US", "EU"])
        states = {region: self.world.decide(region=region)["state"] for region in gates.REGIONS}
        self.assertEqual(states, {"WORLD": "insufficient_evidence", "EU": "machine_candidate", "US": "machine_candidate", "CN": "insufficient_evidence"})

    def test_a_study_of_some_countries_of_europe_answers_for_europe_with_the_countries_named(self):
        self.world.source_of(WOMEN_A).update(jurisdiction=["DK", "FI", "IS", "NO", "SE"])
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["caveats"]), ("machine_candidate", ["SOME_COUNTRIES_OF_EUROPE", "AGE_COVERAGE_PARTIAL"]))
        self.world.source_of(WOMEN_A).update(jurisdiction=["EU"])
        self.assertEqual(self.world.decide()["caveats"], ["AGE_COVERAGE_PARTIAL"])

    def test_the_reference_interval_of_a_blood_fat_says_that_it_is_not_a_goal(self):
        # DECISIONS D-39
        self.assertEqual(rules()["reference_interval_is_not_a_goal"], ["ldl-cholesterol", "total-cholesterol", "triglycerides"])
        self.world.ctx["not_a_goal"] = ("marker-b",)
        self.assertEqual(self.world.decide()["caveats"], ["REFERENCE_INTERVAL_NOT_A_GOAL", "AGE_COVERAGE_PARTIAL"])
        limit = self.world.decide(kind="decision_limit", region="CN")
        self.assertNotIn("REFERENCE_INTERVAL_NOT_A_GOAL", limit["caveats"])

    def completed(self, start, end):
        return {"state": "stated", "from": start, "from_included": True, "to": end, "to_included": True, "unit": "completed_years"}

    def test_ages_in_completed_years_hold_until_the_next_birthday(self):
        self.world.row(WOMEN_A)["age"] = self.completed("12", "14")
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-15-65", age=self.completed("15", "65"), high="24.0")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["age_coverage"]), ("machine_candidate", [{"from": "12", "to": "66"}]))
        self.assertEqual(gates.band(self.world.row(WOMEN_A)), (brlib.D("12"), True, brlib.D("15"), False))

    def test_the_same_numbers_as_exact_ages_leave_a_gap(self):
        exact = {**self.completed("12", "14"), "unit": "years"}
        self.world.row(WOMEN_A)["age"] = exact
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-15-65", age={**self.completed("15", "65"), "unit": "years"}, high="24.0")
        self.assertEqual(self.world.decide()["age_coverage"], [{"from": "12", "to": "14"}, {"from": "15", "to": "65"}])

    def test_bands_in_completed_years_that_share_a_year_overlap(self):
        self.world.row(WOMEN_A)["age"] = self.completed("12", "15")
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-15-65", age=self.completed("15", "65"), high="24.0")
        self.assertIn("STRATA_OVERLAP", self.world.decide()["reasons"])


class OneCluster(unittest.TestCase):
    """DECISIONS D-40: inside one cluster the document that states the limit first answers; an eligible source never vanishes."""

    def setUp(self):
        self.world = World()
        # standard C is a document of the same cluster that takes its limits from standard A
        self.world.source_of(WOMEN_C).update(independence_cluster="standard-a", relations=[{"type": "derived_from", "target": "standard-a-0000"}])
        self.world.row(WOMEN_C).update(low="10.0", high="20.0")

    def test_the_document_that_repeats_is_listed_and_the_first_one_answers(self):
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"], decision["reasons"]), ("machine_candidate", ["standard-a-0000"], ["ONLY_ELIGIBLE_CLUSTER", "METHOD_NOT_SIGNED"]))
        found = candidate(decision, WOMEN_C)
        self.assertEqual(found["disposition"], "alternative")
        self.assertIn("REPEATS_ANOTHER_DOCUMENT", found["reasons"])
        self.assertNotIn("SIGN_WORDED_OTHERWISE", decision["caveats"])

    def test_the_first_one_answers_also_when_only_the_repeating_one_is_known_to_be_in_force(self):
        # the normal band of the first document must not be lost because a later document is better filled
        self.world.source_of(WOMEN_A)["status"] = "unknown"
        self.world.add(WOMEN_A, "marker-b.standard-a-0000.ri.women-65-80", age__from="65", age__to="80")
        decision = self.world.decide()
        self.assertEqual((decision["selected_source_ids"], len(decision["selected_evidence_ids"])), (["standard-a-0000"], 2))
        self.assertIn("CURRENTNESS_UNKNOWN", decision["caveats"])
        self.assertEqual(candidate(decision, WOMEN_C)["disposition"], "alternative")

    def test_the_same_number_with_another_wording_of_the_sign_is_not_a_conflict(self):
        self.world.row(WOMEN_C).update(high_included=False)
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("machine_candidate", ["standard-a-0000"]))
        self.assertEqual(decision["caveats"], ["SIGN_WORDED_OTHERWISE", "AGE_COVERAGE_PARTIAL"])
        self.assertIn("REPEATS_ANOTHER_DOCUMENT", candidate(decision, WOMEN_C)["reasons"])

    def test_a_shared_issuer_makes_the_joint_document_repeat_the_body_s_own(self):
        self.world.source_of(WOMEN_C)["relations"] = [{"type": "shares_issuer", "target": "standard-a-0000"}]
        self.world.row(WOMEN_C).update(high_included=False, context=[{"type": "state", "code": "invented-state", "words": "invented state", "negated": False}])
        self.world.row(WOMEN_A)["kind"] = self.world.row(WOMEN_C)["kind"] = "therapeutic_target"
        decision = self.world.decide(kind="therapeutic_target")
        self.assertEqual((decision["state"], decision["selected_source_ids"]), ("machine_candidate", ["standard-a-0000"]))
        self.assertIn("SIGN_WORDED_OTHERWISE", decision["caveats"])

    def test_another_number_in_the_same_cluster_is_still_a_disagreement(self):
        self.world.row(WOMEN_C).update(high="21.0")
        decision = self.world.decide()
        self.assertEqual(decision["state"], "conflict")
        self.assertEqual({candidate(decision, i)["disposition"] for i in (WOMEN_A, WOMEN_C)}, {"alternative"})

    def test_without_the_relation_or_in_another_cluster_nothing_is_called_repeating(self):
        self.world.source_of(WOMEN_C)["relations"] = []
        self.assertNotIn("REPEATS_ANOTHER_DOCUMENT", candidate(self.world.decide(), WOMEN_C)["reasons"])
        self.setUp()
        self.world.source_of(WOMEN_C)["independence_cluster"] = "standard-c"
        decision = self.world.decide()
        self.assertEqual(decision["reasons"][0], "SOURCES_AGREE")
        self.assertNotIn("REPEATS_ANOTHER_DOCUMENT", candidate(decision, WOMEN_C)["reasons"])

    def test_an_eligible_source_never_vanishes(self):
        """Every source that could answer is chosen or listed: as an alternative, as agreeing, as not comparable or as repeating."""
        def check(world, **scope):
            line = {**BASE_SCOPE, **scope}
            rows = sorted((r for r in world.ctx["evidence"].values() if r["measure_id"] == line["measure_id"]), key=lambda r: r["id"])
            fresh = copy.deepcopy(world)
            _, full, conditional = decide.eligible_sets(rows, line, fresh.ctx)
            decision = world.decide(**scope)
            for source_id, members in {**full, **conditional}.items():
                for row in members:
                    found = candidate(decision, row["id"])
                    self.assertIn(found["disposition"], ("selected", "alternative"), (scope, row["id"]))
                    self.assertTrue(found["reasons"], row["id"])
            return len(full) + len(conditional)
        seen = check(self.world)
        for change in ({"sex": "not_reported"}, {"low": "11.0", "sex": "not_reported"}, {"age": {"state": "stated", "from": "70", "from_included": True, "to": "80", "to_included": False, "unit": "years"}},
                       {"unit": "invented scale"}, {"high_included": False}):
            world = World()
            world.row(WOMEN_C).update(change)
            seen += check(world)
            world.source_of(WOMEN_C)["status"] = "unknown"
            seen += check(world)
        world = World()
        seen += check(world, kind="decision_limit", region="CN")
        self.assertGreater(seen, 15)

    def test_a_critical_limit_answers_only_when_it_asks_for_urgent_action(self):
        # DECISIONS D-39
        world = World()
        for step in (STEP_1, STEP_2):
            world.row(step).update(kind="critical_limit", stage=None)
        world.drop(STEP_2)
        decision = world.decide(kind="critical_limit", region="CN")
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertIn("CRITICAL_ONLY_IF_URGENT", candidate(decision, STEP_1)["reasons"])
        world.row(STEP_1)["purpose"] = "urgent_action"
        self.assertEqual(world.decide(kind="critical_limit", region="CN")["state"], "machine_candidate")


class FirstCaveat(unittest.TestCase):
    def test_not_a_goal_is_the_first_caveat_of_the_decision_and_so_of_the_export(self):
        world = World()
        world.ctx["not_a_goal"] = ("marker-b",)
        world.source_of(WOMEN_A)["status"] = "unknown"
        world.row(WOMEN_A)["sex"] = "not_reported"
        world.drop(WOMEN_C)
        decision = world.decide()
        self.assertEqual(decision["state"], "conditional_candidate")
        self.assertIn("SEX_NOT_REPORTED", decision["caveats"][1:])
        self.assertEqual(decision["caveats"][0], "REFERENCE_INTERVAL_NOT_A_GOAL")
        self.assertIn("CURRENTNESS_UNKNOWN", decision["caveats"][1:])
        sentence = json.loads((ROOT / "method" / "reason-codes.json").read_text(encoding="utf-8"))["REFERENCE_INTERVAL_NOT_A_GOAL"]
        self.assertTrue(sentence.startswith("This is where people of that group fall. It is not a goal"))


class Files(unittest.TestCase):
    """decide.py on a copy of the fixture folder: scopes, signoffs, the whole output."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(FIXTURE / "data", self.root / "data")
        shutil.copytree(FIXTURE / "method", self.root / "method")
        shutil.copytree(FIXTURE / "measures", self.root / "measures")
        self.data = self.root / "data"

    def decisions(self):
        return {d["id"]: d for d in decide.decide(self.data)}

    def rewrite(self, kind, change):
        path = brlib.files(kind, self.data)[0]
        rows = brlib.read_jsonl(path)
        for row in rows:
            change(row)
        brlib.write_jsonl(path, rows, brlib.KINDS[kind][0])

    def sign(self, **changes):
        line = {"reviewer": "Invented Reviewer R", "role": "invented role", "day": "2000-01-03", "rules_version": rules()["version"],
                "method_sha256": decide.method_sha256(self.root), "verdict": "approved", "note": None, **changes}
        path = self.root / "method" / "signoffs.jsonl"
        brlib.write_jsonl(path, brlib.read_jsonl(path) + [line], "signoff")

    def own_method_file(self, name, change):
        """Give the temporary root its own copy of a method file, changed."""
        target = self.root / "method" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(change((ROOT / "method" / name).read_text(encoding="utf-8")), encoding="utf-8")

    def states(self):
        found = {}
        for decision in self.decisions().values():
            found[decision["state"]] = found.get(decision["state"], 0) + 1
        return found

    def test_scopes_are_every_measure_kind_region_and_sex(self):
        scopes = brlib.load("scopes", self.data)
        self.assertEqual(len(scopes), 2 * 4 * 4 * 2)
        self.assertEqual(len({decide.decision_id(s) for s in scopes}), len(scopes))
        self.assertEqual({s["context"] for s in scopes}, {"general"})
        self.assertEqual(brlib.canonical(scopes), brlib.canonical(decide.make_scopes(brlib.load("measures", self.data), rules(), [])))

    def test_a_mark_typed_by_a_person_is_kept_when_scopes_are_written_again(self):
        scopes = brlib.load("scopes", self.data)
        scopes[0]["not_applicable"] = "KIND_HAS_NO_MEANING_FOR_MEASURE"
        again = decide.make_scopes(brlib.load("measures", self.data), rules(), scopes)
        self.assertEqual(brlib.canonical(again), brlib.canonical(scopes))
        self.assertEqual(sum("not_applicable" in s for s in again), 1)

    def test_a_measure_outside_the_first_set_has_no_scope(self):
        measures = brlib.load("measures", self.data)
        measures[1]["first_set"] = False
        self.assertEqual({s["measure_id"] for s in decide.make_scopes(measures, rules(), [])}, {"marker-b"})

    def test_every_scope_has_a_state_and_every_candidate_a_reason(self):
        # FR-23, O2, O8
        found = decide.decide(self.data)
        self.assertEqual(len(found), 64)
        self.assertNotIn("not_evaluated", {d["state"] for d in found})
        self.assertEqual({d["state"] for d in found}, {"conflict", "insufficient_evidence", "machine_candidate"})
        done, total = decide.explained(found)
        self.assertGreater(total, 0)
        self.assertEqual(done, total)
        self.assertEqual(decide.problems(found, self.data), [])
        for d in found:
            self.assertEqual(brlib.errors(d, "decision"), [], d["id"])

    def test_problems_finds_a_candidate_without_a_reason_and_an_unknown_code(self):
        found = decide.decide(self.data)
        broken = next(d for d in found if d["state"] == "conflict")
        broken["candidates"][0]["reasons"] = []
        broken["reasons"] = ["INVENTED_CODE"]
        broken["state"] = "selected"
        text = " ".join(decide.problems(found, self.data))
        for words in ("has no reason", "INVENTED_CODE is not in", "without a signed method"):
            self.assertIn(words, text)

    def test_no_ai_vote(self):
        # FR-27, invariant NO_AI_VOTE; invariant DESCRIPTORS
        before = decide.decide(self.data)
        self.rewrite("evidence", lambda row: row.update(ai_review={"consensus": "disagreement", "run_ids": ["invented-run-9"]} if row["ai_review"] else None))
        self.rewrite("cohorts", lambda cohort: cohort.update(population_descriptors=[]))
        self.assertEqual(decide.decide(self.data), before)
        self.rewrite("evidence", lambda row: row.update(status="contested", reasons=["NUMBER_NOT_AT_LOCATOR"]) if row["id"] == MEN_A else None)
        self.assertNotEqual(decide.decide(self.data), before)

    def test_a_missing_age_is_never_part_of_a_full_answer_and_nothing_is_filled_in(self):
        # FR-14, invariant NO_MISSING_INFERENCE, DECISIONS D-32: make the row with no age the only, verified, row of a standard
        def only_the_row_without_age(row):
            if row["id"] == "marker-b.compilation-k-0000.ri.age-missing":
                donor = brlib.index(brlib.read_jsonl(FIXTURE / "data" / "evidence" / "invented.jsonl"))[WOMEN_C]
                row.update({k: donor[k] for k in ("source_id", "artifact_id", "cohort_id", "through", "locator", "status", "verification", "purpose")})
        self.rewrite("evidence", only_the_row_without_age)
        self.rewrite("evidence", lambda row: row.update(id="marker-b.standard-c-0000.ri.gone") if row["id"] in (WOMEN_C,) else None)
        self.rewrite("evidence", lambda row: row.update(sex="male") if row["id"] == "marker-b.standard-c-0000.ri.gone" else None)
        self.rewrite("evidence", lambda row: row.update(status="withdrawn") if row["id"] == WOMEN_A else None)
        decision = self.decisions()["marker-b.ri.eu.female.general"]
        found = candidate(decision, "marker-b.compilation-k-0000.ri.age-missing")
        self.assertEqual({g: a for g, a in found["gates"].items() if a != "pass"}, {"SCOPE": "unknown"})
        self.assertEqual((decision["state"], decision["pending_state"], found["disposition"]), ("conditional_candidate", "conditional", "selected"))
        self.assertEqual((decision["caveats"][0], decision["age_coverage"]), ("AGE_NOT_REPORTED", []))
        for d in self.decisions().values():
            for c in d["candidates"]:
                if "AGE_NOT_REPORTED" in c["reasons"] and c["disposition"] == "selected":
                    self.assertEqual(d["state"], "conditional_candidate")
                    self.assertIn("AGE_NOT_REPORTED", d["caveats"])
        age = brlib.index(brlib.current(brlib.load("evidence", self.data)))["marker-b.compilation-k-0000.ri.age-missing"]["age"]
        self.assertEqual((age["state"], age["from"], age["to"]), ("not_reported", None, None))

    def test_every_selected_bound_is_a_bound_of_one_evidence_row_of_the_kind(self):
        # invariants NO_AVERAGE and NO_KIND_SUBSTITUTION
        evidence = brlib.index(brlib.current(brlib.load("evidence", self.data)))
        chosen = 0
        for decision in self.decisions().values():
            sources = {evidence[i]["source_id"] for i in decision["selected_evidence_ids"]}
            self.assertEqual(sorted(sources), decision["selected_source_ids"])
            self.assertEqual(sorted(c["evidence_id"] for c in decision["candidates"] if c["disposition"] == "selected"), decision["selected_evidence_ids"])
            for evidence_id in decision["selected_evidence_ids"]:
                chosen += 1
                self.assertEqual(evidence[evidence_id]["kind"], decision["scope"]["kind"])
                self.assertEqual(evidence[evidence_id]["measure_id"], decision["scope"]["measure_id"])
            if decision["pending_state"] == "selected":
                self.assertEqual(len(sources), 1)
        self.assertGreater(chosen, 0)
        self.assertFalse({"low", "high", "unit"} & {key for d in self.decisions().values() for key in d})

    def test_without_a_signed_method_nothing_is_selected(self):
        # DECISIONS D-29
        self.assertEqual(self.states(), {"conflict": 1, "insufficient_evidence": 59, "machine_candidate": 4})
        for decision in self.decisions().values():
            self.assertIsNone(decision["signoff"])
            self.assertEqual("METHOD_NOT_SIGNED" in decision["reasons"], decision["state"] == "machine_candidate")
        self.assertEqual(decide.method_review(self.root)["state"], "not_signed")

    def test_one_signature_on_the_method_selects_every_result_of_the_program(self):
        before = self.decisions()
        self.sign()
        after = self.decisions()
        self.assertEqual(self.states(), {"conflict": 1, "insufficient_evidence": 59, "selected": 4})
        for ident, decision in after.items():
            if before[ident]["state"] == "machine_candidate":
                self.assertEqual((decision["state"], decision["pending_state"]), (before[ident]["pending_state"], None))
                self.assertEqual(decision["reasons"], [r for r in before[ident]["reasons"] if r != "METHOD_NOT_SIGNED"])
                self.assertEqual((decision["signoff"]["reviewer"], decision["signoff"]["method_sha256"]), ("Invented Reviewer R", decide.method_sha256(self.root)))
                self.assertEqual(decision["selected_evidence_ids"], before[ident]["selected_evidence_ids"])
            else:
                self.assertEqual(decision, before[ident])
            self.assertEqual(brlib.errors(decision, "decision"), [])

    def test_a_signed_method_gives_multiple_contextual_where_that_was_pending(self):
        world = World()
        world.review = {"state": "signed", "signoff": {"reviewer": "Invented Reviewer R"}, "reasons": []}
        world.cohort_of(WOMEN_A)["countries"] = ["DK", "SE"]
        world.cohort_of(WOMEN_C)["countries"] = ["FR", "IT"]
        decision = world.decide()
        self.assertEqual((decision["state"], decision["pending_state"], decision["reasons"]), ("multiple_contextual", None, ["DIFFERENT_STATED_CONTEXT"]))

    def test_a_signature_cannot_turn_a_conflict_or_an_empty_answer_into_a_choice(self):
        self.sign()
        after = self.decisions()
        self.assertEqual((after["marker-b.ri.eu.female.general"]["state"], after["marker-b.ri.eu.female.general"]["signoff"]), ("conflict", None))
        self.assertEqual(after["marker-b.ri.us.female.general"]["state"], "insufficient_evidence")

    def test_a_change_of_the_rules_makes_the_signature_void(self):
        self.sign()
        self.own_method_file("rules-v2.json", lambda text: text.replace('"default_clinical_use": false', '"default_clinical_use": false, "invented_rule": true'))
        review = decide.method_review(self.root)
        self.assertEqual((review["state"], review["reasons"]), ("outdated", ["METHOD_NOT_SIGNED", "METHOD_SIGNOFF_OUTDATED"]))
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["pending_state"], after["signoff"]), ("machine_candidate", "selected", None))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "METHOD_NOT_SIGNED", "METHOD_SIGNOFF_OUTDATED"])
        self.assertNotIn("selected", self.states())

    def test_the_register_of_methods_and_the_list_of_countries_are_signed_and_the_words_are_not(self):
        first = decide.method_sha256(self.root)
        self.assertEqual(decide.METHOD_FILES, ("rules-v2.json", "partition/registry.json", "search/countries.json"))
        self.own_method_file("reason-codes.json", lambda text: text.replace("The row is for the other sex.", "The row is for the other sex, in other words."))
        self.assertEqual(decide.method_sha256(self.root), first)
        self.own_method_file("search/countries.json", lambda text: text.replace('"AT"', '"XX"'))
        second = decide.method_sha256(self.root)
        self.assertNotEqual(second, first)
        self.own_method_file("partition/registry.json", lambda text: text + " ")
        self.assertNotEqual(decide.method_sha256(self.root), second)

    def test_a_change_of_the_data_does_not_end_the_signature(self):
        # DECISIONS D-29: the signed method is what judges the data
        self.sign()
        self.rewrite("evidence", lambda row: row.update(high="22.5") if row["id"] == MEN_A else None)
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["signoff"]["reviewer"]), ("selected", "Invented Reviewer R"))
        self.rewrite("evidence", lambda row: row.update(status="contested", reasons=["NUMBER_NOT_AT_LOCATOR"]) if row["id"] == MEN_A else None)
        self.assertEqual(self.decisions()["marker-b.ri.eu.male.general"]["state"], "insufficient_evidence")

    def test_a_rejection_is_kept_and_selects_nothing(self):
        self.sign(verdict="rejected", note="invented note")
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["pending_state"]), ("machine_candidate", "selected"))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "METHOD_REJECTED"])
        self.assertEqual(after["signoff"]["verdict"], "rejected")

    def test_a_rejection_wins_over_an_approval_of_the_same_method(self):
        self.sign(verdict="rejected")
        self.sign(day="2000-01-09")
        self.assertEqual(decide.method_review(self.root)["state"], "rejected")
        self.assertNotIn("selected", self.states())

    def test_a_person_who_is_not_listed_cannot_sign(self):
        self.sign(reviewer="Invented Person Q")
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["signoff"]), ("machine_candidate", None))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "METHOD_NOT_SIGNED", "REVIEWER_NOT_LISTED"])

    def test_a_signature_that_is_not_whole_stops_the_engine(self):
        (self.root / "method" / "signoffs.jsonl").write_text(json.dumps({"reviewer": "Invented Reviewer R", "verdict": "approved"}) + "\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            decide.decide(self.data)

    def audit(self, evidence_id, status, revision=1, place=None, reason=None):
        path = self.data / "audits" / "invented.jsonl"
        line = {"evidence_id": evidence_id, "revision": revision, "finding": "none" if status == "no_finding" else "invented remark on the sex of the row",
                "field": None if status == "no_finding" else "sex", "status": status, "reason": reason, "place": place}
        self.assertEqual(brlib.errors(line, "audit"), [])
        brlib.write_jsonl(path, brlib.read_jsonl(path) + [line], "audit")

    def provenance(self, evidence_id, decision_id="marker-b.ri.eu.male.general"):
        found = candidate(self.decisions()[decision_id], evidence_id)
        return found["gates"]["PROVENANCE"], found["disposition"], found["reasons"]

    def test_an_open_remark_of_the_second_reading_stops_the_row(self):
        # DECISIONS D-29
        self.assertEqual(self.provenance(MEN_A)[:2], ("pass", "selected"))
        self.audit(MEN_A, "open")
        answer, disposition, reasons = self.provenance(MEN_A)
        self.assertEqual((answer, disposition), ("unknown", "excluded"))
        self.assertIn("AUDIT_REMARK_OPEN", reasons)
        decision = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((decision["state"], decision["reasons"]), ("insufficient_evidence", ["AUDIT_REMARK_OPEN"]))

    def test_a_confirmed_error_stops_the_row_until_a_new_revision(self):
        self.audit(MEN_A, "confirmed_error", reason="invented reason", place="page 3 (invented)")
        answer, disposition, reasons = self.provenance(MEN_A)
        self.assertEqual((answer, disposition), ("fail", "excluded"))
        self.assertIn("AUDIT_ERROR_CONFIRMED", reasons)
        self.rewrite("evidence", lambda row: row.update(revision=2, supersedes=1, sex="male") if row["id"] == MEN_A else None)
        self.assertEqual(self.provenance(MEN_A)[:2], ("pass", "selected"))

    def test_a_dismissed_remark_needs_the_place_that_was_read_again(self):
        self.audit(MEN_A, "dismissed", reason="invented reason")
        self.assertEqual(self.provenance(MEN_A)[0], "unknown")
        (self.data / "audits" / "invented.jsonl").unlink()
        self.audit(MEN_A, "dismissed", reason="invented reason", place="page 3 (invented)")
        self.assertEqual(self.provenance(MEN_A)[:2], ("pass", "selected"))

    def test_a_remark_on_an_older_revision_does_not_stop_the_newer_one(self):
        self.audit(MEN_A, "open")
        self.rewrite("evidence", lambda row: row.update(revision=2, supersedes=1) if row["id"] == MEN_A else None)
        self.assertEqual(self.provenance(MEN_A)[:2], ("pass", "selected"))

    def test_a_second_reading_without_a_remark_changes_nothing(self):
        before = decide.decide(self.data)
        self.audit(MEN_A, "no_finding")
        self.assertEqual(decide.decide(self.data), before)

    def test_a_second_reading_can_only_stop_and_never_admit(self):
        before = {d["id"]: d for d in decide.decide(self.data)}
        rows = brlib.current(brlib.load("evidence", self.data))
        for status, extra in (("dismissed", {"reason": "invented reason", "place": "page 3 (invented)"}), ("no_finding", {}), ("open", {}),
                              ("confirmed_error", {"reason": "invented reason"})):
            path = self.data / "audits" / "invented.jsonl"
            if path.exists():
                path.unlink()
            for row in rows:
                self.audit(row["id"], status, **extra)
            for decision in decide.decide(self.data):
                was = {c["evidence_id"]: c for c in before[decision["id"]]["candidates"]}
                for found in decision["candidates"]:
                    old = was[found["evidence_id"]]
                    if old["disposition"] == "excluded":
                        self.assertEqual(found["disposition"], "excluded", (status, found["evidence_id"]))
                    for gate, answer in old["gates"].items():
                        if answer in ("fail", "unknown"):
                            self.assertIn(found["gates"][gate], ("fail", "unknown"), (status, gate, found["evidence_id"]))
                self.assertLessEqual(set(decision["selected_evidence_ids"]), set(before[decision["id"]]["selected_evidence_ids"]))
        self.assertFalse(any(d["selected_evidence_ids"] for d in decide.decide(self.data)))

    def test_a_remark_must_name_a_row_and_say_how_it_was_settled(self):
        import validate
        self.assertEqual(validate.validate(self.data), [])
        self.audit("marker-b.invented-row", "open")
        self.audit(MEN_A, "dismissed")
        self.audit(MEN_A, "confirmed_error", revision=7)
        text = "\n".join(validate.validate(self.data))
        for words in ("evidence_id and revision name no evidence row", "status dismissed without a reason", "status dismissed without the place"):
            self.assertIn(words, text)
        self.assertEqual(text.count("name no evidence row"), 2)

    def test_an_approved_method_stops_the_engine(self):
        # FR-22: rules 2.0 have no approved method, and do not say how a run would settle a difference
        (self.root / "method" / "partition").mkdir()
        registry = self.root / "method" / "partition" / "registry.json"
        registry.write_text(json.dumps([{"id": "invented-method", "approved": False}]), encoding="utf-8")
        self.assertEqual(len(decide.decide(self.data)), 64)
        registry.write_text(json.dumps([{"id": "invented-method", "approved": True}]), encoding="utf-8")
        with self.assertRaises(SystemExit):
            decide.decide(self.data)


class Repository(unittest.TestCase):
    """What package E owns in the repository itself."""

    def test_no_method_of_the_registry_is_approved(self):
        # FR-22; passes on a registry that is not written yet, fails on the first approved method
        path = ROOT / "method" / "partition" / "registry.json"
        registry = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        methods = registry.get("methods", list(registry.values())) if isinstance(registry, dict) else registry
        self.assertEqual([m["id"] for m in methods if isinstance(m, dict) and m.get("approved")], [])

    def test_every_reason_code_of_the_rules_has_a_plain_sentence(self):
        known = json.loads((ROOT / "method" / "reason-codes.json").read_text(encoding="utf-8"))
        for gate in rules()["gates"]:
            for codes in gate["reason_codes"].values():
                for code in codes:
                    self.assertIn(code, known)
        for code, sentence in known.items():
            self.assertRegex(code, r"^[A-Z][A-Z0-9_]*$")
            self.assertTrue(sentence.endswith(".") and len(sentence) > 20, code)

    def test_every_code_that_the_engine_can_write_is_listed(self):
        known = json.loads((ROOT / "method" / "reason-codes.json").read_text(encoding="utf-8"))
        written = set()
        for name in ("gates.py", "decide.py"):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            written |= {word.strip('"') for word in __import__("re").findall(r'"[A-Z][A-Z0-9]*_[A-Z0-9_]+"', text)} - {"SAME_UNIT", "SECOND_SCALE"}
        self.assertGreater(len(written), 30)
        self.assertEqual(sorted(written - set(known)), [])

    def test_nobody_may_sign_until_the_owner_names_a_reviewer(self):
        # REQUIREMENTS section 10, question 2: the list starts empty. Change this test in the commit that names the first reviewer.
        self.assertEqual(json.loads((ROOT / "method" / "reviewers.json").read_text(encoding="utf-8")), [])

    def test_the_units_table_is_read_without_loading_a_network_module(self):
        table = gates.units_table()
        self.assertEqual(set(table), {"COMMON", "SCALE", "WORDS", "SAME_UNIT", "SECOND_SCALE"})
        self.assertNotIn("units", sys.modules)
        measure = {"id": "marker-b", "unit": "mg/dL", "ucum": "mg/dL"}
        self.assertTrue(gates.unit_known("mg/dL", measure, {"units": table}))
        self.assertTrue(gates.unit_known("g/L", measure, {"units": table}))
        self.assertFalse(gates.unit_known("mmol/L", measure, {"units": table}))


if __name__ == "__main__":
    unittest.main()
