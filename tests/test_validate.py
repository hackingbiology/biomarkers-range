# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""FR-3: the checks X1 to X12. Each test breaks one thing in a copy of the invented dataset."""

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
import validate  # noqa: E402

CORE = ROOT / "tests" / "fixtures" / "core"
EVIDENCE = "evidence/invented/marker-b.jsonl"
WOMEN = "marker-b.standard-a-0000.ri.women-18-65"
MEN = "marker-b.standard-a-0000.ri.men-18-65"
SCHEMAS = {"measures": "measure", "sources": "source", "artifacts": "artifact", "cohorts": "cohort",
           "evidence": "evidence", "searches": "search", "scopes": "scope", "audits": "audit"}


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for part in ("data", "method", "measures", "build"):
            shutil.copytree(CORE / part, self.root / part)
        self.data = self.root / "data"

    def change(self, file, ident, edit, revision=None):
        """Edit one record of a file and write the file again in canonical form."""
        path = self.data / file
        records = brlib.read_jsonl(path)
        hits = [r for r in records if ident in (r.get("id"), r.get("measure_id"))
                and (revision is None or r.get("revision") == revision)]
        self.assertEqual(len(hits), 1, f"{ident} in {file}")
        edit(hits[0])
        brlib.write_jsonl(path, records, SCHEMAS[file.split("/")[0].split(".")[0]])

    def add(self, file, record):
        path = self.data / file
        brlib.write_jsonl(path, brlib.read_jsonl(path) + [record], SCHEMAS[file.split("/")[0].split(".")[0]])

    def row(self, ident, revision=None):
        return next(dict(r) for r in brlib.load("evidence", self.data)
                    if r["id"] == ident and revision in (None, r["revision"]))

    def problems(self):
        return [line.split("\t") for line in validate.validate(self.data)]

    def assert_only(self, check, ident, words=""):
        """The dataset now has problems of this check only, and one names this id and these words."""
        found = self.problems()
        self.assertEqual({p[2] for p in found}, {check}, found)
        self.assertTrue(any(p[1] == ident and words in p[3] for p in found), found)


class Sound(Case):
    def test_the_invented_dataset_has_no_problem(self):
        self.assertEqual(self.problems(), [])

    def test_an_empty_data_folder_has_no_problem(self):
        shutil.rmtree(self.data)
        self.data.mkdir()
        self.assertEqual(self.problems(), [])

    def test_a_partly_filled_data_folder_has_no_problem(self):
        for name in ("evidence", "artifacts", "cohorts", "scopes.jsonl", "searches.jsonl"):
            target = self.data / name
            shutil.rmtree(target) if target.is_dir() else target.unlink()
        shutil.rmtree(self.root / "build")
        self.assertEqual(self.problems(), [])

    def test_the_program_prints_file_id_check_words_and_exits_1(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(low="24.0", high="12.0"))
        command = [sys.executable, str(ROOT / "scripts" / "validate.py"), "--data", str(self.data)]
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.strip().split("\t"),
                         ["data/evidence/invented/marker-b.jsonl", f"{MEN}@1", "X3", "low 24.0 is not below high 12.0"])
        shutil.copy(CORE / "data" / EVIDENCE, self.data / EVIDENCE)
        self.assertEqual(subprocess.run(command, capture_output=True, check=False).returncode, 0)


class ElevenFaults(Case):
    """The faults listed in REQUIREMENTS FR-3, each with its check."""

    def test_01_swapped_bounds(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(low="24.0", high="12.0"))
        self.assert_only("X3", f"{MEN}@1", "not below")

    def test_02_greater_than_against_greater_or_equal(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(low_included=None))
        self.assert_only("X3", f"{MEN}@1", "BOUND_INCLUSION_UNKNOWN")

    def test_03_truncated_source(self):
        # the file that was read is not the whole artifact: its hash is another one
        self.change(EVIDENCE, MEN, lambda r: r["verification"].update(artifact_sha256="f" * 64))
        self.assert_only("X4", f"{MEN}@1", "not the hash of the artifact")

    def test_04_stale_hash(self):
        # the file changed at the source and the record was edited in place: an artifact never changes
        self.change("artifacts/invented.jsonl", "survey-d-0000@dddddddddddd", lambda r: r.update(sha256="5" * 64))
        self.assert_only("X4", "survey-d-0000@dddddddddddd", "first 12 characters")

    def test_05_missing_age(self):
        self.change(EVIDENCE, MEN, lambda r: r["age"].update({"from": None, "from_included": None, "to": None, "to_included": None}))
        self.assert_only("X10", f"{MEN}@1", "without from or to")

    def test_06_unknown_specimen(self):
        # a specimen that is not known is the word unknown, never an empty field
        self.change("measures.jsonl", "marker-b-molar", lambda r: r.update(specimen=""))
        self.assert_only("schema", "marker-b-molar", "specimen")

    def test_07_conflicting_units(self):
        molar = self.row(MEN)
        molar.update(id="marker-b-molar.standard-a-0000.ri.men-18-65", measure_id="marker-b-molar", unit="nmol/L",
                     derivation={"type": "unit_conversion", "parents": [MEN], "factor": "2.5", "factor_source": "invented"})
        self.add(EVIDENCE, molar)
        self.assert_only("X9", f"{molar['id']}@1", "never converted")

    def test_08_duplicate_publication(self):
        self.change("sources/invented.jsonl", "standard-a-0000", lambda r: r.update(doi="10.0000/invented"))
        self.change("sources/invented.jsonl", "standard-h-0000", lambda r: r.update(doi="10.0000/INVENTED"))
        self.assert_only("X1", "standard-h-0000", "same doi as standard-a-0000")

    def test_09_wrong_source_type(self):
        self.change(EVIDENCE, "marker-b.survey-d-0000.pp.women-18-65", lambda r: r.update(kind="reference_interval"))
        self.assert_only("X7", "marker-b.survey-d-0000.pp.women-18-65@1", "survey")

    def test_10_no_lower_bound(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(low=None, low_included=None))
        self.assert_only("X3", f"{MEN}@1", "low must be set")

    def test_11_a_pattern_that_would_take_the_number_of_the_next_cell(self):
        numbers_only = "(?P<low>[0-9.]+)\\s+-\\s+(?P<high>[0-9.]+)"
        self.change(EVIDENCE, MEN, lambda r: r["locator"].update(pattern=numbers_only))
        self.assert_only("X4", f"{MEN}@1", "a word of the row or column")


class OtherChecks(Case):
    def test_x1_an_id_used_twice(self):
        self.add("sources/invented.jsonl", brlib.index(brlib.load("sources", self.data))["survey-d-0000"])
        self.assert_only("X1", "survey-d-0000", "used twice")

    def test_x1_a_revision_used_twice(self):
        self.add(EVIDENCE, self.row(MEN))
        self.assert_only("X1", f"{MEN}@1", "used twice")

    def test_x1_references_that_do_not_resolve(self):
        cases = [
            (EVIDENCE, MEN, lambda r: r.update(measure_id="marker-z"), f"{MEN}@1", "is not a measure"),
            (EVIDENCE, MEN, lambda r: r.update(source_id="standard-z-0000"), f"{MEN}@1", "is not a source"),
            (EVIDENCE, "marker-b.survey-d-0000.pp.women-18-65", lambda r: r.update(stratum_id="men-18-65"),
             "marker-b.survey-d-0000.pp.women-18-65@1", "not a stratum of its cohort"),
            ("cohorts/invented.jsonl", "survey-d-0000:reference-people", lambda r: r.update(source_id="survey-z-0000"),
             "survey-d-0000:reference-people", "is not a source"),
            ("scopes.jsonl", "marker-c", None, "marker-z.decision_limit.WORLD.male.general", "is not a measure"),
            ("searches.jsonl", "marker-b.ri.us", lambda r: r.update(source_ids=["standard-z-0000"]), "marker-b.ri.us", "is not a source"),
        ]
        for file, ident, edit, named, words in cases:
            with self.subTest(words=words, file=file):
                self.setUp()
                if edit is None:  # the scope of marker-c for men, moved to a measure that is not there
                    scopes = brlib.read_jsonl(self.data / file)
                    next(s for s in scopes if s["measure_id"] == ident and s["sex"] == "male")["measure_id"] = "marker-z"
                    brlib.write_jsonl(self.data / file, scopes, "scope")
                else:
                    self.change(file, ident, edit)
                self.assert_only("X1", named, words)

    def audit(self, evidence_id, **changes):
        return {"evidence_id": evidence_id, "revision": 1, "finding": "invented remark", "field": "sex", "status": "open", "reason": None, "place": None, **changes}

    def test_x1_a_remark_of_the_second_reading_names_a_row_and_says_how_it_was_settled(self):
        self.add("audits/invented.jsonl", self.audit(MEN))
        self.add("audits/invented.jsonl", self.audit(MEN, field="age", status="dismissed", reason="invented reason", place="page 3 (invented)"))
        self.assertEqual(self.problems(), [])
        self.add("audits/invented.jsonl", self.audit("marker-z.invented-row"))
        self.assert_only("X1", "marker-z.invented-row@1", "name no evidence row")

    def test_x1_a_summary_or_a_copy_names_a_source(self):
        # DECISIONS D-31
        self.change("sources/invented.jsonl", "standard-a-0000", lambda r: r.update(relations=[{"type": "copy_of", "target": "standard-a-0000"}]))
        self.assertEqual(self.problems(), [])
        self.change("sources/invented.jsonl", "standard-a-0000", lambda r: r.update(relations=[{"type": "summary_of", "target": "invented-original-0000"}]))
        self.assert_only("X1", "standard-a-0000", "'invented-original-0000' is not a source")

    def test_x4_a_verified_row_says_what_the_limit_is_for(self):
        # DECISIONS D-36
        self.change(EVIDENCE, MEN, lambda r: r.update(purpose=None))
        self.assert_only("X4", f"{MEN}@1", "without a purpose")

    def test_x13_words_are_positive_and_a_note_that_limits_says_of_what(self):
        # DECISIONS D-36, D-39
        place = {"type": "pdf_text", "page": 3, "table": None, "row": "invented note", "column": None, "pattern": "invented note"}
        self.change(EVIDENCE, MEN, lambda r: r.update(context=[{"type": "pregnancy", "code": "pregnant", "words": "pregnant", "negated": True}],
                                                      use_notes=[{"type": "not_for", "of": "people", "words": "children", "place": place}]))
        self.assertEqual(self.problems(), [])
        for context in ("nonpregnant", "not pregnant", "without pregnancy"):
            self.change(EVIDENCE, MEN, lambda r: r.update(context=[{"type": "pregnancy", "code": "pregnant", "words": context, "negated": True}]))
            self.assert_only("X13", f"{MEN}@1", "hold a negation")
        # a superseded revision is history and is not checked
        self.change(EVIDENCE, MEN, lambda r: r.update(status="superseded"))
        self.assertNotIn("X13", {p[2] for p in self.problems()})
        self.change(EVIDENCE, MEN, lambda r: r.update(status="machine_verified"))
        self.change(EVIDENCE, MEN, lambda r: r.update(context=[], use_notes=[{"type": "only_for", "of": None, "words": "invented group", "place": place}]))
        self.assert_only("X13", f"{MEN}@1", "does not say of what")
        self.change(EVIDENCE, MEN, lambda r: r.update(use_notes=[{"type": "not_for", "of": "people", "words": "people who are not invented", "place": place}]))
        self.assert_only("X13", f"{MEN}@1", "the type not_for says no")

    def test_x1_bodies_of_two_regions_name_their_regions(self):
        # DECISIONS D-38
        self.change("sources/invented.jsonl", "standard-a-0000", lambda r: r.update(issuer_region="JOINT", jurisdiction=["US", "EU"]))
        self.assertEqual(self.problems(), [])
        self.change("sources/invented.jsonl", "standard-a-0000", lambda r: r.update(jurisdiction=[]))
        self.assert_only("X1", "standard-a-0000", "JOINT without the regions")

    def test_x1_a_dismissed_remark_needs_its_place(self):
        self.add("audits/invented.jsonl", self.audit(MEN, status="dismissed", reason="invented reason"))
        self.assert_only("X1", f"{MEN}@1", "without the place")

    def test_x2_a_file_that_is_not_canonical(self):
        path = self.data / "searches.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        for name, text in (("order of lines", "\n".join(reversed(lines)) + "\n"),
                           ("order of keys", json.dumps(dict(reversed(json.loads(lines[0]).items()))) + "\n"),
                           ("no line feed at the end", "\n".join(lines)),
                           ("escaped letters", "\n".join(lines).replace("invented", "invent\\u00e8d") + "\n")):
            with self.subTest(name):
                path.write_text(text, encoding="utf-8")
                found = self.problems()
                self.assertIn(["data/searches.jsonl", "-", "X2"], [p[:3] for p in found])

    def test_x3_a_bound_that_the_form_forbids(self):
        self.change("evidence/invented/marker-c.jsonl", "marker-c.guideline-g-0000.dl.step-1",
                    lambda r: r.update(low="1.0", low_included=True))
        self.assert_only("X3", "marker-c.guideline-g-0000.dl.step-1@1", "low must be null")

    def test_x3_the_reason_allows_an_unknown_inclusion(self):
        self.change(EVIDENCE, "marker-b.person-e-0000.so.all", lambda r: r.update(reasons=[]))
        self.assert_only("X3", "marker-b.person-e-0000.so.all@1", "BOUND_INCLUSION_UNKNOWN")

    def test_x4_verified_without_a_proof(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(verification=None))
        self.assert_only("X4", f"{MEN}@1", "without verification")

    def test_no_row_is_reviewed_by_a_person(self):
        # DECISIONS D-29: the status and the field are gone from the schema
        self.change(EVIDENCE, MEN, lambda r: r.update(status="human_reviewed"))
        self.assert_only("schema", f"{MEN}@1", "'human_reviewed' is not one of the allowed values")
        self.change(EVIDENCE, MEN, lambda r: r.update(status="machine_verified", human_review={"reviewer": "Invented Reviewer R"}))
        self.assert_only("schema", f"{MEN}@1", "human_review: is not null")

    def test_x5_contested_needs_a_reason(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(status="contested"))
        self.assert_only("X5", f"{MEN}@1", "without a reason")

    def test_x6_a_named_person_gives_only_stated_optimal(self):
        self.change(EVIDENCE, "marker-b.person-e-0000.so.all", lambda r: r.update(kind="reference_interval"))
        self.assert_only("X6", "marker-b.person-e-0000.so.all@1", "named person")

    def test_x6_stated_optimal_names_who_states_it(self):
        self.change(EVIDENCE, "marker-b.list-f-0000.so.all", lambda r: r.update(stated_by=None))
        self.assert_only("X6", "marker-b.list-f-0000.so.all@1", "without stated_by")

    def test_x7_a_commercial_list_has_the_voice_commercial(self):
        self.change("sources/invented.jsonl", "list-f-0000", lambda r: r.update(voice="research"))
        self.assert_only("X7", "list-f-0000", "commercial")

    def test_x8_a_quotation_needs_the_right(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(quote="Marker B, men: invented words"))
        self.assert_only("X8", f"{MEN}@1", "do not allow a quotation")

    def test_x8_a_committed_file_needs_open_rights(self):
        self.change("artifacts/invented.jsonl", "standard-a-0000@aaaaaaaaaaaa", lambda r: r.update(committed=True))
        self.assert_only("X8", "standard-a-0000@aaaaaaaaaaaa", "not open")

    def test_x9_a_derived_row_has_one_parent_and_a_factor(self):
        derived = "marker-c.guideline-g-0000.dl.step-1-mgdl"
        for name, edit in (("two parents", lambda r: r["derivation"]["parents"].append(MEN)),
                           ("no factor", lambda r: r["derivation"].update(factor=None)),
                           ("no parent", lambda r: r["derivation"].update(parents=[])),
                           ("parent not there", lambda r: r["derivation"].update(parents=["marker-c.invented.dl.none"]))):
            with self.subTest(name):
                self.setUp()
                self.change("evidence/invented/marker-c.jsonl", derived, edit)
                self.assert_only("X9", f"{derived}@1")

    def test_x10_an_age_that_is_not_stated_has_no_numbers(self):
        self.change(EVIDENCE, "marker-b.person-e-0000.so.all", lambda r: r["age"].update({"from": "18"}))
        self.assert_only("X10", "marker-b.person-e-0000.so.all@1", "not_reported")

    def test_x10_holds_for_a_stratum_too(self):
        self.change("cohorts/invented.jsonl", "survey-d-0000:reference-people",
                    lambda r: r["strata"][0]["age"].update(unit=None))
        self.assert_only("X10", "survey-d-0000:reference-people/women-18-65", "without a unit")

    def write(self, name, value):
        (self.root / "measures" / name).write_text(json.dumps(value), encoding="utf-8")

    def test_x11_panels_and_first_set(self):
        panel = {"panel-a": {"name": "Invented panel A", "always": ["marker-b", "marker-c"]}}
        cases = [
            ("panels.json", {"panel-a": {"always": ["marker-b", "marker-c", "marker-z"]}}, "panel-a", "marker-z is not a measure"),
            ("panels.json", {"panel-a": {"always": ["marker-b", "marker-c", "marker-b-molar"]}}, "panel-a", "does not carry the panel"),
            ("panels.json", {}, "marker-b", "is not in measures/panels.json"),
            ("panels.json", {**panel, "lipids": {"always": ["lipoprotein-a"]}}, "lipids", "does not hold apob"),
            ("priorities.json", {"first_set": ["marker-b"]}, "marker-c", "not in the list"),
            ("priorities.json", {"first_set": ["marker-b", "marker-c", "marker-b-molar"]}, "marker-b-molar", "not marked first_set"),
        ]
        for name, value, ident, words in cases:
            with self.subTest(words):
                self.setUp()
                self.write(name, value)
                found = self.problems()
                self.assertTrue(any(p[1] == ident and p[2] == "X11" and words in p[3] for p in found), found)

    def test_x12_a_reason_code_that_is_not_listed(self):
        self.change(EVIDENCE, MEN, lambda r: r.update(reasons=["INVENTED_CODE_NOT_LISTED"]))
        self.assert_only("X12", f"{MEN}@1", "INVENTED_CODE_NOT_LISTED")

    def test_x12_reads_the_build_files_too(self):
        path = self.root / "build" / "runs.jsonl"
        runs = brlib.read_jsonl(path)
        runs[0]["reasons"] = ["INVENTED_CODE_NOT_LISTED"]
        brlib.write_jsonl(path, runs, "statistical_run")
        self.assert_only("X12", runs[0]["id"], "INVENTED_CODE_NOT_LISTED")

    def test_x12_without_the_list_no_code_can_be_checked(self):
        (self.root / "method" / "reason-codes.json").unlink()
        self.assert_only("X12", "-", "the file is missing")

    def test_x12_no_id_under_tests_is_an_id_of_data(self):
        tests = self.root / "tests" / "fixtures" / "invented"
        brlib.write_jsonl(tests / "measures.jsonl", [{"id": "marker-y"}])
        self.assertEqual(self.problems(), [])
        brlib.write_jsonl(tests / "measures.jsonl", [{"id": "marker-c"}])
        self.assert_only("X12", "marker-c", "an id under tests/")


if __name__ == "__main__":
    unittest.main()
