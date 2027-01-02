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
NO_AGE = {"state": "not_reported", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}


def put(record, path, value):
    """Set a field by a dotted path, as the cases of cases.json write it."""
    keys = path.split(".")
    for key in keys[:-1]:
        record = record[key]
    record[keys[-1]] = value


def fresh_context():
    ctx = gates.context(FIXTURE / "data")
    ctx["units"] = {**ctx["units"], "COMMON": {"marker-b": ("mg/dL", None)}}
    return ctx


def rules():
    path = ROOT / "method" / "rules-v2.json"
    return {**json.loads(path.read_text(encoding="utf-8")), "sha256": brlib.sha256_file(path)}


class World:
    """The invented data in memory, to change and decide without writing a file."""

    def __init__(self):
        self.ctx = fresh_context()
        self.runs = []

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
        decision["content_sha256"] = decide.content_sha256(decision, self.ctx)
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

    def test_insufficient_says_first_what_stops_the_row_that_comes_closest(self):
        self.world.drop(WOMEN_A, WOMEN_C, "marker-b.laboratory-e-0000.ri.women-18-65")
        self.world.source_of("marker-b.standard-f-0000.ri.women-18-65")["status"] = "unknown"
        for n in range(3):
            self.world.add("marker-b.compilation-k-0000.ri.age-missing", f"marker-b.compilation-k-0000.ri.age-missing-{n}")
        reasons = self.world.decide()["reasons"]
        self.assertEqual(reasons[0], "REGION_NOT_COVERED")
        self.assertIn("ORIGINAL_NOT_READ", reasons)
        self.assertNotIn("CURRENTNESS_UNKNOWN", reasons)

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
        self.assertEqual(decision["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "REVIEW_MISSING"])
        self.assertEqual((decision["selected_evidence_ids"], decision["selected_source_ids"]), ([MEN_A], ["standard-a-0000"]))
        self.assertEqual(candidate(decision, MEN_A)["disposition"], "selected")
        self.assertEqual(decision["age_coverage"], [{"from": "18", "to": "65"}])
        self.assertEqual(decision["caveats"], ["AGE_COVERAGE_PARTIAL"])

    def test_independent_sources_that_agree_give_one_candidate(self):
        self.world.row(WOMEN_C).update(low="10", high="20.00")
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "selected"))
        self.assertEqual(decision["reasons"], ["SOURCES_AGREE", "REVIEW_MISSING"])
        self.assertEqual(decision["selected_source_ids"], ["standard-a-0000"])
        self.assertEqual(candidate(decision, WOMEN_C)["disposition"], "alternative")

    def test_sources_with_their_own_stated_countries_are_pending_multiple_contextual(self):
        self.world.cohort_of(WOMEN_A)["countries"] = ["DK", "SE"]
        self.world.cohort_of(WOMEN_C)["countries"] = ["FR", "IT"]
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["pending_state"]), ("machine_candidate", "multiple_contextual"))
        self.assertEqual(decision["reasons"], ["DIFFERENT_STATED_CONTEXT", "REVIEW_MISSING"])
        self.assertEqual(decision["selected_source_ids"], ["standard-a-0000", "standard-c-0000"])

    def test_countries_stated_by_one_source_only_stay_a_conflict(self):
        self.world.cohort_of(WOMEN_A)["countries"] = ["DK", "SE"]
        self.assertEqual(self.world.decide()["state"], "conflict")

    def test_sources_that_share_a_country_stay_a_conflict(self):
        self.world.cohort_of(WOMEN_A)["countries"] = ["DK", "SE"]
        self.world.cohort_of(WOMEN_C)["countries"] = ["SE", "FR"]
        self.assertEqual(self.world.decide()["state"], "conflict")

    def test_an_older_version_is_used_only_when_nothing_is_in_force(self):
        self.world.source_of(WOMEN_C)["status"] = "superseded"
        decision = self.world.decide()
        self.assertEqual((decision["state"], decision["selected_source_ids"], decision["caveats"]), ("machine_candidate", ["standard-a-0000"], ["AGE_COVERAGE_PARTIAL"]))
        self.assertEqual(candidate(decision, WOMEN_C)["disposition"], "excluded")
        self.assertIn("SOURCE_SUPERSEDED", candidate(decision, WOMEN_C)["reasons"])
        self.world.drop(WOMEN_A)
        older = self.world.decide()
        self.assertEqual((older["state"], older["selected_source_ids"]), ("machine_candidate", ["standard-c-0000"]))
        self.assertIn("OLDER_VERSION", older["caveats"])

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
        self.assertEqual(decision["state"], "insufficient_evidence")
        self.assertEqual(candidate(decision, WOMEN_A)["gates"]["PARTITION"], "unknown")
        self.assertIn("SET_NOT_WHOLE", candidate(decision, WOMEN_A)["reasons"])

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


class Files(unittest.TestCase):
    """decide.py on a copy of the fixture folder: scopes, signoffs, the whole output."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(FIXTURE / "data", self.root / "data")
        shutil.copytree(FIXTURE / "method", self.root / "method")
        self.data = self.root / "data"

    def decisions(self):
        return {d["id"]: d for d in decide.decide(self.data)}

    def rewrite(self, kind, change):
        path = brlib.files(kind, self.data)[0]
        rows = brlib.read_jsonl(path)
        for row in rows:
            change(row)
        brlib.write_jsonl(path, rows, brlib.KINDS[kind][0])

    def sign(self, decision, **changes):
        line = {"decision_id": decision["id"], "content_sha256": decision["content_sha256"], "reviewer": "Invented Reviewer R", "role": "invented role",
                "day": "2000-01-03", "verdict": "approved", "note": None, **changes}
        brlib.write_jsonl(self.data / "signoffs.jsonl", brlib.read_jsonl(self.data / "signoffs.jsonl") + [line], brlib.KINDS["signoffs"][0])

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
        for words in ("has no reason", "INVENTED_CODE is not in", "without a signoff"):
            self.assertIn(words, text)

    def test_no_ai_vote(self):
        # FR-27, invariant NO_AI_VOTE; invariant DESCRIPTORS
        before = decide.decide(self.data)
        self.rewrite("evidence", lambda row: row.update(ai_review={"consensus": "disagreement", "run_ids": ["invented-run-9"]} if row["ai_review"] else None))
        self.rewrite("cohorts", lambda cohort: cohort.update(population_descriptors=[]))
        self.assertEqual(decide.decide(self.data), before)
        self.rewrite("evidence", lambda row: row.update(status="contested", reasons=["NUMBER_NOT_AT_LOCATOR"]) if row["id"] == MEN_A else None)
        self.assertNotEqual(decide.decide(self.data), before)

    def test_a_missing_age_is_never_selected(self):
        # FR-14, invariant NO_MISSING_INFERENCE: make the row with no age the only, verified, row of a standard
        def only_the_row_without_age(row):
            if row["id"] == "marker-b.compilation-k-0000.ri.age-missing":
                donor = brlib.index(brlib.read_jsonl(FIXTURE / "data" / "evidence" / "invented.jsonl"))[WOMEN_C]
                row.update({k: donor[k] for k in ("source_id", "artifact_id", "cohort_id", "through", "locator", "status", "verification")})
            elif row["id"] in (WOMEN_A, WOMEN_C):
                row["status"] = "withdrawn"
        self.rewrite("evidence", only_the_row_without_age)
        decision = self.decisions()["marker-b.ri.eu.female.general"]
        found = candidate(decision, "marker-b.compilation-k-0000.ri.age-missing")
        self.assertEqual({g: a for g, a in found["gates"].items() if a != "pass"}, {"SCOPE": "unknown", "PARTITION": "not_applicable"})
        self.assertEqual((decision["state"], found["disposition"]), ("insufficient_evidence", "excluded"))
        for d in self.decisions().values():
            for c in d["candidates"]:
                if "AGE_NOT_REPORTED" in c["reasons"]:
                    self.assertEqual(c["disposition"], "excluded")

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

    def test_without_a_signoff_nothing_is_selected(self):
        # FR-24
        states = {d["state"] for d in self.decisions().values()}
        self.assertFalse(states & {"selected", "multiple_contextual"})
        self.assertTrue(all(d["signoff"] is None for d in self.decisions().values()))

    def test_a_signoff_on_the_same_content_selects(self):
        before = self.decisions()["marker-b.ri.eu.male.general"]
        self.sign(before)
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["pending_state"]), ("selected", None))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER"])
        self.assertEqual(after["signoff"]["reviewer"], "Invented Reviewer R")
        self.assertEqual(after["content_sha256"], before["content_sha256"])
        self.assertEqual(decide.content_sha256(after, gates.context(self.data)), before["content_sha256"])
        self.assertEqual(brlib.errors(after, "decision"), [])
        self.assertEqual(sum(d["state"] == "selected" for d in self.decisions().values()), 1)

    def test_a_signoff_on_an_older_content_is_outdated(self):
        # D-3
        self.sign(self.decisions()["marker-b.ri.eu.male.general"])
        self.rewrite("evidence", lambda row: row.update(revision=2, supersedes=1) if row["id"] == MEN_A else None)
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["signoff"]), ("machine_candidate", None))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "REVIEW_MISSING", "SIGNOFF_OUTDATED"])

    def test_a_rejection_is_kept_and_selects_nothing(self):
        self.sign(self.decisions()["marker-b.ri.eu.male.general"], verdict="rejected", note="invented note")
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["pending_state"]), ("machine_candidate", "selected"))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "REVIEW_REJECTED"])
        self.assertEqual(after["signoff"]["verdict"], "rejected")

    def test_a_rejection_wins_over_an_approval_of_the_same_content(self):
        decision = self.decisions()["marker-b.ri.eu.male.general"]
        self.sign(decision, verdict="rejected")
        self.sign(decision, day="2000-01-09")
        self.assertEqual(self.decisions()["marker-b.ri.eu.male.general"]["state"], "machine_candidate")

    def test_a_person_who_is_not_listed_cannot_sign(self):
        self.sign(self.decisions()["marker-b.ri.eu.male.general"], reviewer="Invented Person Q")
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["signoff"]), ("machine_candidate", None))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "REVIEW_MISSING", "REVIEWER_NOT_LISTED"])

    def test_a_signature_cannot_turn_a_conflict_into_a_choice(self):
        self.sign(self.decisions()["marker-b.ri.eu.female.general"])
        after = self.decisions()["marker-b.ri.eu.female.general"]
        self.assertEqual((after["state"], after["signoff"]), ("conflict", None))

    def test_the_hash_changes_with_the_rules_and_not_with_the_order_of_keys(self):
        decision = self.decisions()["marker-b.ri.eu.male.general"]
        ctx = gates.context(self.data)
        self.assertEqual(decide.content_sha256(dict(reversed(list(decision.items()))), ctx), decision["content_sha256"])
        self.assertNotEqual(decide.content_sha256({**decision, "rules_sha256": "0" * 64}, ctx), decision["content_sha256"])
        self.assertNotEqual(decide.content_sha256({**decision, "caveats": []}, ctx), decision["content_sha256"])

    def test_a_bound_edited_without_a_new_revision_ends_the_signature(self):
        # D-3: the hash binds the values, not only the revision number
        self.sign(self.decisions()["marker-b.ri.eu.male.general"])
        self.assertEqual(self.decisions()["marker-b.ri.eu.male.general"]["state"], "selected")
        self.rewrite("evidence", lambda row: row.update(high="22.5") if row["id"] == MEN_A else None)
        after = self.decisions()["marker-b.ri.eu.male.general"]
        self.assertEqual((after["state"], after["signoff"]), ("machine_candidate", None))
        self.assertEqual(after["reasons"], ["ONLY_ELIGIBLE_CLUSTER", "REVIEW_MISSING", "SIGNOFF_OUTDATED"])

    def test_the_signature_binds_each_value_of_a_candidate_and_the_file_it_was_found_in(self):
        ctx = gates.context(self.data)
        row = ctx["evidence"][MEN_A]
        first = decide.evidence_digest(row, ctx["artifacts"])
        for field, value in (("low", "12.1"), ("high_included", False), ("unit", "g/L"), ("sex", "all"), ("age", {**row["age"], "to": "70"}),
                             ("context", [{"type": "state", "code": "invented-state", "words": "invented state", "negated": False}])):
            self.assertNotEqual(decide.evidence_digest({**row, field: value}, ctx["artifacts"]), first, field)
        ctx["artifacts"][row["artifact_id"]]["sha256"] = "0" * 64
        self.assertNotEqual(decide.evidence_digest(row, ctx["artifacts"]), first)
        self.assertEqual(decide.evidence_digest({**row, "ai_review": None, "quote": "invented words"}, gates.context(self.data)["artifacts"]), first)

    def test_a_bound_of_a_row_that_was_not_chosen_ends_the_signature_too(self):
        self.sign(self.decisions()["marker-b.ri.eu.male.general"])
        self.rewrite("evidence", lambda row: row.update(low="9.9") if row["id"] == "marker-b.standard-c-0000.ri.women-18-65" else None)
        self.assertIn("SIGNOFF_OUTDATED", self.decisions()["marker-b.ri.eu.male.general"]["reasons"])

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
            written |= {word.strip('"') for word in __import__("re").findall(r'"[A-Z][A-Z0-9]*_[A-Z0-9_]+"', text)}
        self.assertGreater(len(written), 30)
        self.assertEqual(sorted(written - set(known)), [])

    def test_nobody_may_sign_until_the_owner_names_a_reviewer(self):
        # REQUIREMENTS section 10, question 2: the list starts empty. Change this test in the commit that names the first reviewer.
        self.assertEqual(json.loads((ROOT / "method" / "reviewers.json").read_text(encoding="utf-8")), [])

    def test_the_units_table_is_read_without_loading_a_network_module(self):
        table = gates.units_table()
        self.assertEqual(set(table), {"COMMON", "SCALE", "WORDS"})
        self.assertNotIn("units", sys.modules)
        measure = {"id": "marker-b", "unit": "mg/dL", "ucum": "mg/dL"}
        self.assertTrue(gates.unit_known("mg/dL", measure, table))
        self.assertFalse(gates.unit_known("g/L", measure, table))


if __name__ == "__main__":
    unittest.main()
