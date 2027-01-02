# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Package F: coverage.json and the dashboards, on an invented release (FR-18, FR-29 to FR-31).

The release is built in a temporary folder from the invented data of tests/fixtures/gates, with the real
programs: decide, coverage, build_db. Nothing is written into the repository.
"""

import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import brlib  # noqa: E402
import build_db  # noqa: E402
import coverage  # noqa: E402
import dashboards  # noqa: E402
import roadmap  # noqa: E402
import decide  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "gates"
MEN_A = "marker-b.standard-a-0000.ri.men-18-65"
GROUPS = {"1": {"Invented group": ["marker-b", "marker-c"]}, "2": {}}
PANELS = {"lipids": {"name": "Invented lipid panel", "always": ["marker-z", "marker-b", "marker-c"], "rule": "Invented rule."}}
NUMBER = re.compile(r'<span data-n="([^"]+)">([^<]*)</span>')
STATE = re.compile(r'<span class="st" data-state="([a-z_]+)"><svg class="mk-([a-z]+)"[^>]*>.*?</svg><span>([^<]+)')


def run_quiet(main, *argv):
    """A program's main() with these arguments; gives back (exit code, what it printed)."""
    old, out = sys.argv, io.StringIO()
    sys.argv = ["program", *argv]
    try:
        with contextlib.redirect_stdout(out):
            return main(), out.getvalue()
    finally:
        sys.argv = old


def rewrite(path, schema, change):
    rows = brlib.read_jsonl(path)
    change(rows)
    brlib.write_jsonl(path, rows, schema)


class Release(unittest.TestCase):
    """An invented release with every state that the pages must show, built once."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        for name in ("data", "method"):
            shutil.copytree(FIXTURE / name, cls.root / name)
        cls.data = cls.root / "data"
        (cls.root / "measures").mkdir()
        (cls.root / "measures" / "panels.json").write_text(json.dumps(PANELS), encoding="utf-8")
        cls.invent()
        cls.build()

    @classmethod
    def invent(cls):
        """Add what the gates fixture does not need: a person's optimal value, a hidden source, a search, a mark, a run, three lines of the second reading."""
        def sources(rows):
            base = next(r for r in rows if r["id"] == "standard-a-0000")
            rows.append({**base, "id": "person-p-0000", "title": "Invented Person P on Marker B", "issuer": "Invented Person P", "type": "named_person", "voice": "opinion",
                         "independence_cluster": "person-p"})
            rows.append({**base, "id": "secret-s-0000", "title": "Invented Secret Source S", "independence_cluster": "secret-s",
                         "rights": {**base["rights"], "redistribution": "not_published"}})

        def evidence(rows):
            base = next(r for r in rows if r["id"] == MEN_A)
            rows.append({**base, "id": "marker-b.person-p-0000.so.men", "source_id": "person-p-0000", "kind": "stated_optimal", "kind_source_label": "optimal",
                         "low": "13.5", "high": "14.5", "stated_by": {"name": "Invented Person P", "role": "invented role"}, "artifact_id": None, "cohort_id": None,
                         "locator": None, "status": "imported_unverified", "verification": None, "quote": "an invented quotation of Person P"})
            # the guideline does not say whether the upper end of its first step is inside: its answer is conditional (D-32)
            next(r for r in rows if r["id"] == "marker-b.guideline-h-0000.dl.step-1").update(reasons=["BOUND_INCLUSION_UNKNOWN", "SEX_NOT_SPLIT_BY_SOURCE"], high_included=None, purpose="classification")
            rows.append({**base, "id": "marker-b.secret-s-0000.ri.men-18-65", "source_id": "secret-s-0000", "low": "77.7", "high": "88.8", "artifact_id": None,
                         "locator": None, "status": "imported_unverified", "verification": None})

        def cohorts(rows):
            next(r for r in rows if r["id"] == "guideline-h-0000:reference-people")["specimen"] = "not_reported"

        def scopes(rows):
            for row in rows:
                if (row["measure_id"], row["kind"]) == ("marker-c", "critical_limit"):
                    row["not_applicable"] = "KIND_HAS_NO_MEANING_FOR_MEASURE"

        rewrite(cls.data / "sources" / "invented.jsonl", "source", sources)
        rewrite(cls.data / "evidence" / "invented.jsonl", "evidence", evidence)
        rewrite(cls.data / "cohorts" / "invented.jsonl", "cohort", cohorts)
        rewrite(cls.data / "scopes.jsonl", "scope", scopes)
        brlib.write_jsonl(cls.data / "searches.jsonl", [{"id": "marker-b.ri.us", "measure_id": "marker-b", "region": "US", "kind": "reference_interval", "result": "not_found",
                                                         "searched": [{"where": "site of Invented Authority A", "words": "Marker B", "day": "2000-01-01"}], "source_ids": [], "note": None}], "search")
        women = ["marker-b.standard-a-0000.ri.women-18-65", "marker-b.standard-c-0000.ri.women-18-65"]
        run = {"id": "run.invented-method.marker-b.women", "method_id": "invented-method", "method_version": "1", "code_sha256": "c" * 64,
               "inputs": [{"evidence_id": women[0], "revision": 1, "role": "a"}, {"evidence_id": women[1], "revision": 1, "role": "b"}],
               "assumptions": [{"code": "LOGNORMAL", "verified": False}], "config": {"scale": "log"}, "status": "not_applicable", "reasons": ["ASSUMPTION_NOT_VERIFIED"],
               "lower": {"statistic": "INVENTED_D", "value": "0.123456", "threshold": "0.25", "verdict": "not_applicable"}, "upper": None}
        brlib.write_jsonl(cls.root / "build" / "runs.jsonl", [run], "statistical_run")
        audit = {"evidence_id": MEN_A, "revision": 1, "finding": "none", "field": None, "status": "no_finding", "reason": None, "place": None}
        brlib.write_jsonl(cls.data / "audits" / "invented.jsonl", [
            audit,
            {**audit, "evidence_id": women[0], "finding": "invented remark on the age", "field": "age", "status": "dismissed", "reason": "invented reason", "place": "page 3 (invented)"},
            {**audit, "evidence_id": "marker-c.standard-a-0000.ri.women-18-65", "finding": "invented remark on the unit", "field": "unit", "status": "open"},
            {**audit, "evidence_id": "marker-b.compilation-k-0000.ri.age-missing", "finding": "invented remark on a row that no program found", "field": "kind", "status": "open"},
        ], "audit")

    @classmethod
    def build(cls):
        cls.decisions = decide.decide(cls.data)
        brlib.write_jsonl(cls.root / "build" / "decisions.jsonl", cls.decisions, "decision")
        cls.coverage = coverage.coverage(cls.data)
        (cls.root / "build" / "coverage.json").write_text(coverage.text(cls.coverage), encoding="utf-8")
        cls.release = cls.root / "build" / "release"
        build_db.build(cls.data, cls.release, "0.0.0-invented")
        cls.pages = dashboards.pages(dashboards.read_release(cls.release))


class Coverage(Release):
    """coverage.py: the counts, each with its denominator."""

    def test_one_cell_for_each_scope_with_the_state_of_its_decision(self):
        cells = self.coverage["cells"]
        self.assertEqual(len(cells), 64)
        by_id = {(d["scope"]["measure_id"], d["scope"]["kind"], d["scope"]["region"], d["scope"]["sex"]): d for d in self.decisions}
        for cell in cells:
            decision = by_id[(cell["measure_id"], cell["kind"], cell["region"], cell["sex"])]
            self.assertEqual((cell["state"], cell["pending_state"], cell["reasons"], cell["ages_covered"]),
                             (decision["state"], decision["pending_state"], decision["reasons"], decision["age_coverage"]))
            self.assertEqual(set(cell), {"measure_id", "region", "kind", "sex", "state", "pending_state", "reasons", "search", "rows", "rows_verified", "clusters_eligible", "ages_covered", "caveats"})
            self.assertEqual(cell["caveats"], decision["caveats"])

    def test_states_are_counted_and_add_up(self):
        states = self.coverage["scopes"]["by_state"]
        self.assertEqual(states, {"selected": 0, "multiple_contextual": 0, "conditional": 0, "machine_candidate": 1, "conditional_candidate": 2, "conflict": 1, "insufficient_evidence": 52, "not_applicable": 8,
                                  "not_evaluated": 0, "withdrawn": 0})
        self.assertEqual(sum(states.values()), self.coverage["scopes"]["of"])

    def test_cells_count_rows_of_the_kind_and_sex_and_the_search(self):
        cell = next(c for c in self.coverage["cells"] if (c["measure_id"], c["kind"], c["region"], c["sex"]) == ("marker-b", "reference_interval", "EU", "female"))
        self.assertEqual((cell["rows"], cell["rows_verified"], cell["clusters_eligible"], cell["search"]), (5, 4, 2, "not_searched"))
        us = next(c for c in self.coverage["cells"] if (c["measure_id"], c["kind"], c["region"], c["sex"]) == ("marker-b", "reference_interval", "US", "male"))
        self.assertEqual((us["search"], us["clusters_eligible"]), ("not_found", 0))

    def test_outcomes(self):
        outcomes = self.coverage["outcomes"]
        self.assertEqual(list(outcomes), [f"O{n}" for n in range(1, 12)])
        self.assertEqual((outcomes["O2"]["value"], outcomes["O2"]["of"]), (64, 64))
        self.assertEqual((outcomes["O3"]["value"], outcomes["O3"]["of"]), (9, 12))
        self.assertEqual(outcomes["O8"]["value"], outcomes["O8"]["of"])
        self.assertEqual((outcomes["O8"]["value"], outcomes["O8"]["of"]), decide.explained(self.decisions))
        self.assertEqual((outcomes["O10"]["value"], outcomes["O10"]["of"], outcomes["O10"]["signed_by"]), (0, 1, None))
        self.assertIn(f"rules {self.coverage['rules_version']}", outcomes["O10"]["what"])
        self.assertEqual((outcomes["O11"]["value"], outcomes["O11"]["of"]), (2, 4))

    def test_an_outcome_of_another_program_is_unknown_and_never_zero(self):
        for key in ("O1", "O4", "O5", "O6", "O7", "O9"):
            self.assertIsNone(self.coverage["outcomes"][key]["value"])
            self.assertTrue(self.coverage["outcomes"][key]["computed_by"])

    def test_the_method_is_not_signed_and_says_which_version(self):
        # O10, DECISIONS D-29
        method = self.coverage["method"]
        self.assertEqual((method["signed"], method["state"], method["reviewer"], method["day"]), (False, "not_signed", None, None))
        self.assertEqual(method["method_sha256"], decide.method_sha256(self.root))
        self.assertEqual(method["files"], ["method/rules-v2.json", "method/partition/registry.json", "method/search/countries.json"])
        self.assertNotIn("signed", self.coverage)

    def test_the_second_reading_is_counted_on_the_rows_that_a_program_found(self):
        audits = self.coverage["audits"]
        self.assertEqual((audits["of"], audits["rows_read"], audits["rows_stopped"]), (9, 3, 1))
        self.assertEqual(audits["remarks"], {"open": 1, "confirmed_error": 0, "dismissed": 1, "no_finding": 1})
        cell = next(c for c in self.coverage["cells"] if (c["measure_id"], c["kind"], c["region"], c["sex"]) == ("marker-c", "reference_interval", "EU", "female"))
        self.assertEqual((cell["state"], cell["reasons"]), ("insufficient_evidence", ["AUDIT_REMARK_OPEN"]))

    def test_every_count_names_its_denominator(self):
        for key in ("scopes", "evidence", "stops", "methods", "migration", "audits"):
            self.assertIsInstance(self.coverage[key]["of"], int, key)
            self.assertTrue(self.coverage[key]["what"], key)
        for group in (self.coverage["outcomes"], {k: v for k, v in self.coverage["headline"].items() if "value" in v}):
            for key, item in group.items():
                self.assertEqual({"value", "of", "what"} - set(item), set(), key)
        for gate, answers in self.coverage["gates"].items():
            self.assertEqual(sum(answers[a] for a in ("pass", "fail", "unknown", "not_applicable")), answers["of"], gate)

    def test_measures_that_must_not_be_converted_are_one_marker(self):
        self.assertEqual(self.coverage["markers"], [{"id": "marker-b", "measure_ids": ["marker-b", "marker-c"]}])
        self.assertEqual(self.coverage["headline"]["markers_with_result"]["of"], 1)

    def test_overview_gives_the_most_advanced_state_and_the_reason_when_there_is_none(self):
        overview = {o["region"]: o for o in self.coverage["overview"]}
        self.assertEqual([o["region"] for o in self.coverage["overview"]], ["WORLD", "EU", "US", "CN"])
        self.assertEqual((overview["EU"]["state"], overview["EU"]["reason"], overview["EU"]["kinds_with_result"]), ("machine_candidate", None, ["reference_interval"]))
        self.assertEqual((overview["CN"]["state"], overview["CN"]["kinds_with_result"]), ("conditional", ["decision_limit"]))
        self.assertEqual(overview["CN"]["conditions"], ["BOUND_INCLUSION_UNKNOWN"])
        self.assertEqual(overview["CN"]["kinds"], {"decision_limit": ["conditional"]})
        self.assertEqual(overview["EU"]["conditions"], [])
        self.assertEqual((overview["US"]["state"], overview["US"]["reason"]), ("insufficient_evidence", "REGION_NOT_COVERED"))
        self.assertEqual(self.coverage["headline"]["pairs_with_result"]["value"], 2)
        self.assertEqual(self.coverage["headline"]["pairs_by_reason"]["reasons"], {"REGION_NOT_COVERED": 2})
        for line in self.coverage["overview"]:
            self.assertEqual(sum(line["by_state"].values()), line["scopes"])

    def test_each_row_is_stopped_once_at_its_first_gate(self):
        stops = self.coverage["stops"]
        self.assertEqual(stops["by_fate"], {"eligible": 4, "conditional": 1, "stopped": 5, "shown_side_by_side": 2, "not_asked": 0})
        self.assertEqual(sum(stops["by_fate"].values()), stops["of"])
        self.assertEqual(sum(stops["first_gate"].values()), stops["by_fate"]["stopped"])
        self.assertEqual({g: n for g, n in stops["first_gate"].items() if n}, {"IDENTITY": 1, "PROVENANCE": 2, "TRANSFER": 2})
        self.assertNotIn("SEX_OTHER", stops["by_reason"])

    def test_evidence_by_status_kind_and_origin(self):
        evidence = self.coverage["evidence"]
        self.assertEqual(evidence["by_status"], {"imported_unverified": 3, "machine_verified": 9})
        self.assertEqual(evidence["by_kind"]["reference_interval"], {"rows": 8, "verified": 6})
        self.assertEqual(evidence["by_through"]["lifefrom-ri"], {"rows": 1, "verified": 0})
        self.assertEqual(sum(v["rows"] for v in evidence["by_kind"].values()), evidence["of"])
        self.assertEqual(sum(evidence["by_voice"].values()), evidence["of"])

    def test_sources_methods_and_old_rows(self):
        sources = {s["id"]: s for s in self.coverage["sources"]}
        self.assertEqual(sources["standard-a-0000"], {"id": "standard-a-0000", "redistribution": "facts_and_locator", "status": "in_force", "artifacts": 1, "rows": 3, "rows_verified": 3})
        self.assertEqual((self.coverage["methods"]["of"], self.coverage["methods"]["by_status"]["not_applicable"]), (1, 1))
        self.assertEqual((self.coverage["migration"]["of"], self.coverage["migration"]["by_fate"]), (1, {"imported_unverified": 1}))

    def test_every_reason_used_has_its_sentence_in_the_file(self):
        words = self.coverage["reason_words"]
        for code in ("REGION_NOT_COVERED", "METHOD_NOT_SIGNED", "AUDIT_REMARK_OPEN", "KIND_HAS_NO_MEANING_FOR_MEASURE", "ASSUMPTION_NOT_VERIFIED", "AGE_COVERAGE_PARTIAL"):
            self.assertTrue(words[code], code)

    def test_check_fails_on_an_old_file(self):
        target = self.root / "build" / "coverage.json"
        self.assertEqual(run_quiet(coverage.main, "--data", str(self.data), "--check")[0], 0)
        old = target.read_text(encoding="utf-8")
        target.write_text(old.replace('"value": 64', '"value": 63', 1), encoding="utf-8")
        self.addCleanup(target.write_text, old, encoding="utf-8")
        self.assertEqual(run_quiet(coverage.main, "--data", str(self.data), "--check")[0], 1)

    def test_two_runs_give_the_same_bytes(self):
        self.assertEqual(coverage.text(coverage.coverage(self.data)), coverage.text(self.coverage))


class Roadmap(Release):
    """scripts/roadmap.py: the state in words, every number a count of coverage.json."""

    def test_each_marker_and_region_is_said_in_words(self):
        text = roadmap.text(self.coverage, GROUPS)
        line = next(x for x in text.splitlines() if x.startswith("| Marker B (invented) and Marker C (invented) |"))
        cells = [c.strip() for c in line.strip("|").split("|")][1:]
        self.assertEqual(cells[0], "nothing yet: no source speaks for this region")
        self.assertEqual(cells[1], "**sources disagree**: reference interval; **answer**: reference interval")
        self.assertEqual(cells[3], "**answer with a condition**: decision limit (the document does not say: whether the limit itself is inside)")
        self.assertIn("1 of 1 markers have an answer in at least one region.", text)
        self.assertIn("Of 4 pairs of marker and region: 1 with an answer, 1 with an answer that has a condition, 0 where sources disagree, 2 with nothing yet.", text)
        self.assertIn("9 of 12 stored values were found again by a program", text)
        self.assertIn("People review the method, not each value.", text)

    def test_the_numbers_follow_coverage(self):
        changed = json.loads(json.dumps(self.coverage))
        changed["evidence"]["verified"] = 987654
        changed["headline"]["pairs_by_state"]["conflict"] = 424242
        self.assertIn("987654 of 12 stored values", roadmap.text(changed, GROUPS))
        self.assertIn("424242 where sources disagree", roadmap.text(changed, GROUPS))
        self.assertIn("| Found again by a program in the original document | 987,654, from", roadmap.today(changed))

    def test_the_table_of_today_says_whether_the_method_is_signed(self):
        today = roadmap.today(self.coverage)
        self.assertIn(f"| The method | rules {self.coverage['rules_version']}, not signed by a person yet. People review the method, not each value |", today)
        signed = json.loads(json.dumps(self.coverage))
        signed["method"].update(signed=True, reviewer="Invented Reviewer R", day="2000-01-03")
        self.assertIn("signed by Invented Reviewer R, 2000-01-03", roadmap.today(signed))

    def test_the_priorities_count_what_a_program_found_again(self):
        text = roadmap.text(self.coverage, GROUPS)
        self.assertIn("| **1** | 2 | 2 | 2 | 2 |", text)
        self.assertIn("| Marker B (invented) | yes | 11 | 8 | Europe, China |", text)
        self.assertIn("| Marker C (invented) | yes | 1 | 1 | none yet |", text)

    def test_only_the_part_between_the_marks_is_written(self):
        page = self.root / "page.md"
        page.write_text("before\n<!-- a -->\nold\n<!-- b -->\nafter\n", encoding="utf-8")
        new, old = roadmap.written(page, "<!-- a -->", "<!-- b -->", "new")
        self.assertEqual(new, "before\n<!-- a -->\nnew\n<!-- b -->\nafter\n")
        self.assertEqual(old, "before\n<!-- a -->\nold\n<!-- b -->\nafter\n")
        page.write_text("no marks here\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            roadmap.written(page, "<!-- a -->", "<!-- b -->", "new")


class Pages(Release):
    """dashboards.py: what FR-29 to FR-31 ask of every page."""

    def test_the_pages_of_the_plan_are_written(self):
        self.assertEqual(sorted(self.pages), ["coverage.html", "evidence.html", "gates.html", "index.html", "marker-marker-b.html", "marker-marker-c.html",
                                              "methods.html", "migration.html", "sources.html"])

    def test_every_number_on_a_page_equals_the_number_in_coverage_json(self):
        # FR-30
        stored = json.loads((self.release / "coverage.json").read_text(encoding="utf-8"))
        seen = 0
        for name, page in self.pages.items():
            for path, shown in NUMBER.findall(page):
                value = dashboards.lookup(stored, path)
                self.assertEqual(shown, "unknown" if value is None else f"{value:,}", f"{name}: {path}")
                seen += 1
        self.assertGreater(seen, 200)
        for name in ("index.html", "coverage.html", "evidence.html", "gates.html", "sources.html", "methods.html", "migration.html"):
            self.assertGreater(len(NUMBER.findall(self.pages[name])), 2, name)

    def test_a_number_changed_in_coverage_json_changes_on_the_page(self):
        copy = self.root / "release-changed"
        shutil.copytree(self.release, copy)
        self.addCleanup(shutil.rmtree, copy)
        changed = json.loads((copy / "coverage.json").read_text(encoding="utf-8"))
        changed["evidence"]["verified"] = 987654
        changed["headline"]["pairs_with_result"]["value"] = 123456
        changed["stops"]["first_gate"]["TRANSFER"] = 424242
        (copy / "coverage.json").write_text(json.dumps(changed), encoding="utf-8")
        pages = dashboards.pages(dashboards.read_release(copy))
        self.assertIn("987,654", pages["index.html"])
        self.assertIn("123,456", pages["index.html"])
        self.assertIn("424,242", pages["gates.html"])
        self.assertNotIn("987,654", self.pages["index.html"])

    def test_the_counts_in_the_first_sentences_carry_their_place(self):
        index = self.pages["index.html"]
        lead = index[index.index('<p class="lead">'):index.index("</p>", index.index('<p class="lead">'))]
        self.assertEqual([path for path, _ in NUMBER.findall(lead)], ["headline.markers_with_result.value", "headline.markers_with_result.of"])
        self.assertNotRegex(re.sub(r"<[^>]+>", "", NUMBER.sub("", lead)), r"\d")
        for tile in re.findall(r'<div class="tile">.*?</div>', index):
            self.assertNotRegex(re.sub(r"<[^>]+>", "", NUMBER.sub("", tile)), r"\d")

    def test_each_state_is_a_word_beside_its_mark(self):
        # FR-31
        used = set()
        for name, page in self.pages.items():
            found = STATE.findall(page)
            self.assertEqual(len(found), page.count('class="st" data-state='), name)
            for state, mark, words in found:
                self.assertEqual((words, mark), dashboards.STATES[state][:2], name)
                used.add(state)
            # no mark stands alone: every mark is followed by a word in the same element
            self.assertEqual(len(re.findall(r'<svg class="mk-[a-z]+"', page)), len(re.findall(r'<svg class="mk-[a-z]+"[^>]*>.*?</svg><span>[A-Z][a-z]', page)), name)
        self.assertEqual(used, {"selected", "machine_candidate", "conditional_candidate", "conflict", "insufficient_evidence", "not_applicable", "not_evaluated"})
        states = {c["state"] for c in self.coverage["cells"]}
        self.assertEqual({s for s, _, _ in STATE.findall(self.pages["coverage.html"])} - {"not_evaluated"}, states)

    def test_a_state_never_uses_the_word_of_another(self):
        words = [dashboards.STATES[s][0] for s in ("machine_candidate", "conflict", "insufficient_evidence", "not_applicable", "not_evaluated", "withdrawn", "selected")]
        self.assertEqual(len(set(words)), len(words))
        self.assertEqual(dashboards.STATES["machine_candidate"][0], "Result by a program, method not signed yet")
        self.assertIn("Result by a program, method not signed yet", self.pages["index.html"])
        self.assertNotIn("machine_candidate", re.sub(r'data-(state|n)="[^"]+"', "", self.pages["index.html"]))

    def test_every_page_has_the_notice_the_sentence_of_the_method_and_the_versions(self):
        # FR-31, DECISIONS D-29
        manifest = json.loads((self.release / "manifest.json").read_text(encoding="utf-8"))
        sentence = "Found and checked by a program in the original document. People review the method, not each value."
        self.assertEqual(json.loads((ROOT / "method" / "rules-v2.json").read_text(encoding="utf-8"))["notice"], sentence)
        for name, page in self.pages.items():
            self.assertIn("<b>Not medical advice.</b>", page, name)
            self.assertIn(f"{sentence} This version of the method (rules {manifest['rules_version']}) is not signed by a person yet.", page, name)
            self.assertLess(page.index(sentence), page.index("<section"), name)
            self.assertIn(f"Release 0.0.0-invented · rules {manifest['rules_version']} · schema {manifest['schema_version']}", page, name)
            text = re.sub(r"<[^>]+>", " ", page).lower()
            for gone in ("nobody signed", "signed by a person:", "reviewed by a person", "read and confirmed by a person", "human"):
                self.assertNotIn(gone, text, name)

    def test_a_signed_method_is_named_with_who_signed_and_which_version(self):
        # O10: build the same data again with one signature on the method
        copy = self.root / "signed"
        for name in ("data", "method", "measures"):
            shutil.copytree(self.root / name, copy / name)
        self.addCleanup(shutil.rmtree, copy)
        (copy / "build").mkdir()
        shutil.copy(self.root / "build" / "runs.jsonl", copy / "build" / "runs.jsonl")
        brlib.write_jsonl(copy / "method" / "signoffs.jsonl", [{"reviewer": "Invented Reviewer R", "role": "invented role", "day": "2000-01-03", "rules_version": "0.0-invented",
                                                                "method_sha256": decide.method_sha256(copy), "verdict": "approved", "note": None}], "signoff")
        brlib.write_jsonl(copy / "build" / "decisions.jsonl", decide.decide(copy / "data"), "decision")
        found = coverage.coverage(copy / "data")
        (copy / "build" / "coverage.json").write_text(coverage.text(found), encoding="utf-8")
        build_db.build(copy / "data", copy / "build" / "release", "0.0.0-invented")
        pages = dashboards.pages(dashboards.read_release(copy / "build" / "release"))
        self.assertEqual((found["outcomes"]["O10"]["value"], found["outcomes"]["O10"]["signed_by"]), (1, "Invented Reviewer R"))
        self.assertEqual((found["method"]["state"], found["method"]["day"]), ("signed", "2000-01-03"))
        self.assertEqual((found["scopes"]["by_state"]["selected"], found["scopes"]["by_state"]["conditional"]), (1, 2))
        self.assertEqual((found["scopes"]["by_state"]["machine_candidate"], found["scopes"]["by_state"]["conditional_candidate"]), (0, 0))
        self.assertIn("Result with a condition, method signed", pages["coverage.html"])
        self.assertEqual(next(o for o in found["overview"] if o["region"] == "EU")["state"], "signed")
        for name, page in pages.items():
            self.assertIn("is signed by Invented Reviewer R, invented role, on 2000-01-03.", page, name)
            self.assertNotIn("not signed by a person yet", page[:page.index("<section")], name)
        self.assertIn('<span class="v">Signed</span>', pages["index.html"])
        self.assertIn('<span class="v">Not signed</span>', self.pages["index.html"])
        row = pages["marker-marker-b.html"]
        row = row[:row.index("marker-b.ri.eu.male.general")]
        self.assertIn('data-state="selected"', row[row.rindex("<article"):])
        self.assertIn("Result by a program, method signed", pages["coverage.html"])
        self.assertNotIn("Result by a program, method signed", self.pages["coverage.html"])

    def test_the_second_reading_is_on_the_first_page_and_on_the_page_of_evidence(self):
        self.assertIn('<span data-n="audits.rows_read">3</span> <small>of <span data-n="audits.of">9</span></small>', self.pages["index.html"])
        self.assertIn("read a second time by an independent AI", self.pages["index.html"])
        page = self.pages["evidence.html"]
        self.assertIn('<span data-n="audits.rows_stopped">1</span> are stopped by a remark', page)
        self.assertIn("It can only stop a value, never admit one".replace("It can", "Its remark can"), page)
        self.assertIn("A second, independent reading made a remark on this value", self.pages["marker-marker-c.html"])

    def test_the_panel_rows_hold_every_member_also_without_a_value(self):
        # FR-18: a page that shows a lipid shows the whole panel, also a member with no question
        page = self.pages["coverage.html"]
        panel = page[page.index('<section data-panel="lipids">'):]
        panel = panel[:panel.index("</section>")]
        self.assertEqual(re.findall(r'<h3 id="([^"]+)"', panel), ["marker-z", "marker-b", "marker-c"])
        self.assertIn("not in the first set yet", panel[panel.index('id="marker-z"'):panel.index('id="marker-b"')])
        self.assertNotIn("<h2>Other markers</h2>", page)

    def test_the_panel_of_the_repository_holds_apob_and_lp_a(self):
        panels = json.loads((ROOT / "measures" / "panels.json").read_text(encoding="utf-8"))
        self.assertLessEqual({"apob", "lipoprotein-a"}, set(panels["lipids"]["always"]))

    def test_the_marker_page_shows_values_in_the_order_of_voices(self):
        page = self.pages["marker-marker-b.html"]
        order = [page.index(f"<h3>{words}</h3>") for words in ("Official bodies", "Research", "Laboratories")]
        self.assertEqual(order, sorted(order))
        self.assertIn('from <span class="val">12.0</span> to <span class="val">22.0</span> mg/dL', page)
        self.assertIn("1. Invented step before disease", page)
        optimal = page[page.index("Optimal values, by name"):page.index("Runs of published methods")]
        self.assertIn("Invented Person P", optimal)
        self.assertIn('from <span class="val">13.5</span> to <span class="val">14.5</span>', optimal)
        self.assertIn("an invented quotation of Person P", optimal)
        self.assertNotIn('<span class="val">13.5</span>', page[:page.index("Optimal values, by name")])

    def test_the_marker_page_shows_decisions_with_reasons_and_the_chosen_values(self):
        page = self.pages["marker-marker-b.html"]
        rules = page[page.index("What the rules give"):page.index("Every value, by who says it")]
        for decision in self.decisions:
            if decision["scope"]["measure_id"] == "marker-b":
                self.assertIn(decision["id"], rules)
        chosen = rules[:rules.index("marker-b.ri.eu.male.general")]
        chosen = chosen[chosen.rindex("<article"):]
        self.assertIn('data-state="machine_candidate"', chosen)
        self.assertIn('from <span class="val">12.0</span> to <span class="val">22.0</span> mg/dL', chosen)
        self.assertIn("Invented Standard A", chosen)
        self.assertIn("Sources that pass every gate state different values", rules)

    def test_caveats_stand_beside_the_value_on_the_marker_page_and_on_coverage(self):
        # DECISIONS D-26, D-27: the fixture's guideline does not state the specimen, and one step names its people without a sex
        decision = next(d for d in self.decisions if d["id"] == "marker-b.dl.cn.female.general")
        self.assertEqual(decision["caveats"], ["BOUND_INCLUSION_UNKNOWN", "SEX_NOT_SPLIT_BY_SOURCE", "SPECIMEN_NOT_STATED_BY_GUIDELINE"])
        page = self.pages["marker-marker-b.html"]
        row = page[:page.index("marker-b.dl.cn.female.general")]
        row = row[row.rindex("<article"):]
        self.assertIn("To know beside the value:", row)
        self.assertIn("The source names its people without a sex", row)
        self.assertIn("The guideline names the test and not the material measured", row)
        self.assertIn('from <span class="val">20.0</span> to <span class="val">30.0</span> mg/dL <span class="soft">(an end inside or not: unknown)</span>', row)
        signed = page[:page.index("marker-b.ri.eu.male.general")]
        self.assertNotIn("The guideline names the test", signed[signed.rindex("<article"):])
        coverage_page = self.pages["coverage.html"]
        self.assertEqual(coverage_page.count("the guideline does not state the material measured"), 1)
        self.assertEqual(coverage_page.count("not every age is covered"), 1)

    def test_the_range_of_a_limit_is_never_shown_as_a_band(self):
        row = {"low": "29", "high": "33", "unit": "IU/L", "form": "two_sided", "low_included": None, "high_included": None, "reasons": ["RANGE_OF_A_LIMIT"]}
        words = re.sub(r"<[^>]+>", "", dashboards.value_words(row))
        self.assertEqual(words, "the limit lies between 29 and 33 IU/L (the range in which the source puts the limit, not a band of normal values)")
        self.assertEqual(re.sub(r"<[^>]+>", "", dashboards.value_words({**row, "reasons": []})), "from 29 to 33 IU/L (an end inside or not: unknown)")

    def test_an_end_that_is_not_inside_is_written_so(self):
        # DECISIONS D-39: "from 3.4 to below 4.1", never "3.4 to 4.1"
        row = {"low": "3.4", "high": "4.1", "unit": "mmol/L", "form": "two_sided", "low_included": True, "high_included": False, "reasons": []}
        plain = lambda r: re.sub(r"<[^>]+>", "", dashboards.value_words(r))  # noqa: E731
        self.assertEqual(plain(row), "from 3.4 to below 4.1 mmol/L")
        self.assertEqual(plain({**row, "low_included": False, "high_included": True}), "above 3.4 to 4.1 mmol/L")
        self.assertEqual(plain({**row, "high_included": True}), "from 3.4 to 4.1 mmol/L")
        self.assertEqual(plain({**row, "form": "upper_only", "low": None, "low_included": None}), "below 4.1 mmol/L")
        self.assertEqual(plain({**row, "form": "lower_only", "high": None, "high_included": None}), "3.4 mmol/L or above")

    def test_not_pregnant_is_written_in_positive_words_once(self):
        row = {"sex": "female", "age_state": "all", "context": [{"type": "pregnancy", "code": "pregnant", "words": "pregnant", "negated": True},
                                                                 {"type": "fasting", "code": "fasting", "words": "fasting", "negated": True},
                                                                 {"type": "condition", "code": "invented-disease", "words": "invented disease", "negated": False}]}
        words = dashboards.who_words(row)
        self.assertEqual(words, "women, all ages; not pregnant; not fasting; with invented disease")
        self.assertNotIn("without", words)

    @staticmethod
    def invented(ident, **changes):
        """An invented row as the release stores it."""
        row = {"id": ident, "source_id": "standard-a-0000", "low": "10", "high": "20", "unit": "mg/dL", "form": "two_sided", "low_included": 1, "high_included": 1, "reasons": [],
               "sex": "all", "age_state": "stated", "age_from": "18", "age_to": None, "age_from_included": 1, "age_to_included": None, "age_unit": "years", "context": [], "stage": None,
               "use_notes": [], "status": "machine_verified", "purpose": "reference", "kind": "reference_interval"}
        return {**row, **changes}

    def test_values_are_in_order_adults_first_and_steps_from_the_lowest(self):
        step = lambda order, name: {"name": name, "order": order, "stage_kind": "band_of_a_scale"}  # noqa: E731
        rows = [self.invented("z-child", age_from="5", age_to="10"), self.invented("c-high", low="30", high=None, form="lower_only", stage=step(3, "Invented high")),
                self.invented("a-low", low=None, high="20", form="upper_only", high_included=0, stage=step(1, "Invented low")),
                self.invented("b-middle", low="20", high="30", stage=step(2, "Invented middle")), self.invented("y-baby", age_from="6", age_to="23", age_unit="months"),
                self.invented("d-printed-adults", age_state="adults", age_from=None, low="1", high="2"),
                self.invented("e-from-15", age_from="15", age_to="65", age_unit="completed_years", low="2", high="3"), self.invented("x-teen", age_from="10", age_to="20", age_to_included=0)]
        want = ["d-printed-adults", "e-from-15", "a-low", "b-middle", "c-high", "y-baby", "z-child", "x-teen"]
        self.assertEqual([row["id"] for row in dashboards.in_order(rows)], want)
        self.assertEqual([row["id"] for row in dashboards.in_order(rows[::-1])], want)

    def test_a_note_of_every_value_is_written_once_and_a_remark_of_ours_is_not_the_document_s(self):
        shared = {"type": "warning", "of": None, "words": "Invented warning of the document", "place": {}}
        own = {"type": "remark", "of": None, "words": "Invented remark on two wordings", "place": {}}
        rows = [self.invented("a", use_notes=[shared, own]), self.invented("b", low="20", high="30", use_notes=[shared])]
        words = dashboards.values_words(rows)
        self.assertEqual(words.count("Invented warning of the document"), 1)
        self.assertIn('<b>For all of these values:</b></span><span class="why note"><b>The document warns:</b> Invented warning of the document', words)
        self.assertIn("<b>Our remark:</b> Invented remark on two wordings", words)
        self.assertNotIn("The document warns:</b> Invented remark", words)
        # a note of two steps out of three: once, with the names of the steps
        step = lambda order, name: {"name": name, "order": order, "stage_kind": "band_of_a_scale"}  # noqa: E731
        partial = {"type": "warning", "of": None, "words": "Invented note of two steps", "place": {}}
        scale = [self.invented("s1", stage=step(1, "Invented none")), self.invented("s2", low="20", high="30", stage=step(2, "Invented mild"), use_notes=[partial]),
                 self.invented("s3", low="30", high="40", stage=step(3, "Invented severe"), use_notes=[partial])]
        some = dashboards.values_words(scale)
        self.assertEqual(some.count("Invented note of two steps"), 1)
        self.assertIn("<b>For the steps Invented mild, Invented severe:</b>", some)
        # one value alone keeps its notes beside it
        alone = dashboards.values_words(rows[:1])
        self.assertNotIn("For all of these values", alone)
        self.assertIn("Invented warning of the document", alone)

    def not_a_goal(self, **flag):
        row = self.invented("marker-b.standard-a-0000.ri.all")
        goal = self.invented("marker-b.guideline-h-0000.tt.goal", source_id="guideline-h-0000", low=None, high="15", form="upper_only", high_included=0, **{"purpose": "goal", "kind": "therapeutic_target", **flag})
        candidate = {"evidence_id": goal["id"], "gates": {"KIND": "pass"}, "reasons": ["ONLY_FOR_A_DISEASE"], "disposition": "excluded"}
        scope = {"region": "EU", "kind": "reference_interval"}
        decision = {"scope": scope, "caveats": ["REFERENCE_INTERVAL_NOT_A_GOAL", "CURRENTNESS_UNKNOWN"], "candidates": []}
        other = {"scope": {"region": "EU", "kind": "therapeutic_target"}, "caveats": [], "candidates": [candidate]}
        release = {"sources": {"guideline-h-0000": {"title": "Invented Guideline H"}}}
        return release, decision, other, {row["id"]: row, goal["id"]: goal}, candidate

    def test_a_reference_interval_that_is_not_a_goal_says_so_and_shows_the_goals_of_the_region(self):
        release, decision, other, by_id, candidate = self.not_a_goal()
        words = dashboards.beside_a_reference(release, decision, [decision, other], by_id)
        for part in ("Flags and goals stated for Europe", 'below <span class="val">15</span> mg/dL', "<b>A goal of treatment</b>, not an answer to this question", "Invented Guideline H"):
            self.assertIn(part, words)
        # the sentence is in the size of the text: its class has no smaller font
        self.assertRegex(dashboards.TEMPLATE.read_text(encoding="utf-8"), r"\.plain\{[^}]*font-weight")
        self.assertNotRegex(dashboards.TEMPLATE.read_text(encoding="utf-8"), r"\.plain\{[^}]*font-size")
        # a goal of another region, of a replaced source, or a value that nobody found again is not shown as one of the region
        for reason in ("REGION_NOT_COVERED", "SOURCE_SUPERSEDED"):
            candidate["reasons"] = [reason]
            self.assertIn("No flag and no goal", dashboards.beside_a_reference(release, decision, [decision, other], by_id))
        for change in ({"status": "imported_unverified"}, {"purpose": "diagnosis"}, {"purpose": None}):
            release, decision, other, by_id, _ = self.not_a_goal(**change)
            self.assertIn("No flag and no goal", dashboards.beside_a_reference(release, decision, [decision, other], by_id), change)
        release, decision, other, by_id, _ = self.not_a_goal(purpose="laboratory_flag")
        self.assertIn("<b>A flag of the laboratory", dashboards.beside_a_reference(release, decision, [decision, other], by_id))
        other["scope"]["region"] = "US"
        release, decision, _, by_id, _ = self.not_a_goal()
        self.assertIn("No flag and no goal", dashboards.beside_a_reference(release, decision, [decision, other], by_id))

    def test_a_group_of_all_the_values_is_named_once(self):
        group = {"type": "only_for", "of": "risk_group", "words": "People at invented low risk.", "place": {}}
        rows = [self.invented("a", use_notes=[group]), self.invented("b", low="20", high="30", use_notes=[group])]
        words = dashboards.values_words(rows)
        self.assertEqual(words.count("eople at invented low risk"), 1)
        self.assertTrue(words.startswith('<div class="group"><b>For people at invented low risk:</b> </div>'))
        # a level of risk named before the value is not said again after it; a name in capitals keeps them
        level = {"type": "risk_group", "code": "invented-level", "words": "Invented level", "negated": False}
        other = {"type": "risk_group", "code": "abc-level", "words": "ABC level", "negated": False}
        words = dashboards.values_words([self.invented("a", context=[level]), self.invented("b", context=[other])])
        self.assertEqual((words.count("nvented level"), words.count("ABC level")), (1, 1))
        self.assertIn("<b>For invented level:</b>", words)
        self.assertIn("<b>For ABC level:</b>", words)

    def test_not_a_goal_stands_directly_under_the_numbers_before_any_note(self):
        note = {"type": "warning", "of": None, "words": "Invented warning of the document", "place": {}}
        rows = [self.invented("a", use_notes=[note]), self.invented("b", low="20", high="30", use_notes=[note])]
        words = dashboards.values_words(rows, "<span>UNDER</span>")
        self.assertLess(words.rindex('<span class="val">'), words.index("UNDER"))
        self.assertLess(words.index("UNDER"), words.index("Invented warning of the document"))
        # on the page: the sentence is there for the measures of the rule and for no other
        rules = json.loads((ROOT / "method" / "rules-v2.json").read_text(encoding="utf-8"))
        self.assertEqual(rules["reference_interval_is_not_a_goal"], ["ldl-cholesterol", "total-cholesterol", "triglycerides"])
        self.assertNotIn(dashboards.NOT_A_GOAL + "</span>", self.pages["marker-marker-b.html"])
        release = dashboards.read_release(self.release)
        marked = [d for d in release["decisions"] if d["scope"]["measure_id"] == "marker-b" and d["selected_evidence_ids"]]
        self.assertTrue(marked)
        for decision in marked:
            decision["caveats"] = ["REFERENCE_INTERVAL_NOT_A_GOAL"] + decision["caveats"]
        page = dashboards.page_marker(release, "marker-b")[2]
        self.assertGreaterEqual(page.count(f'<span class="plain">{dashboards.NOT_A_GOAL}</span>'), 1)
        self.assertRegex(page, r'</span></div><span class="plain">This is where people of that group fall\. It is not a goal\.</span>')
        self.assertIn("to read beside it", page)

    def test_a_conflict_shows_the_notes_of_each_side(self):
        note = lambda words: {"type": "warning", "of": None, "words": words, "place": {}}  # noqa: E731
        rows = {"a": self.invented("a", use_notes=[note("Invented note of standard A")]),
                "c": self.invented("c", source_id="standard-c-0000", low="11", high="21", use_notes=[note("Invented note of standard C")])}
        decision = {"state": "conflict", "candidates": [{"evidence_id": i, "disposition": "alternative", "reasons": ["SOURCES_DIFFER_NO_APPROVED_METHOD"]} for i in rows]}
        release = {"sources": {"standard-a-0000": {"title": "Invented Standard A"}, "standard-c-0000": {"title": "Invented Standard C"}}}
        words = dashboards.beside_words(release, decision, rows)
        self.assertLess(words.index("Invented Standard A"), words.index("Invented note of standard A"))
        self.assertLess(words.index("Invented note of standard A"), words.index("Invented Standard C"))
        self.assertIn("Invented note of standard C", words)
        # a source that is only listed beside an answer shows its values and keeps its notes in its own table
        self.assertNotIn("Invented note", dashboards.beside_words(release, {**decision, "state": "machine_candidate"}, rows))

    def test_answers_are_cards_and_come_first_and_the_rest_is_one_list_by_region(self):
        page = self.pages["marker-marker-b.html"]
        section = page[page.index("<h2>What the rules give</h2>"):page.index("<h2>Every value, by who says it</h2>")]
        # no table here: nothing can be cut or scrolled sideways on a phone
        self.assertNotIn("<table", section)
        cards = section.split('<article class="answer"')[1:]
        self.assertGreaterEqual(len(cards), 2)
        self.assertLess(section.rindex('<article class="answer"'), section.index("<h3>No result yet</h3>"))
        for card in cards:
            card = card[:card.index("</article>")]
            self.assertNotIn('data-state="insufficient_evidence"', card)
            folded = card[card.index('<details class="more"><summary>Why this answer</summary>'):]
            # question, state, values and source are in sight; ids and the words of the rules are folded away
            self.assertRegex(folded, r'<span class="why id">marker-b\.')
            self.assertNotIn('class="why id"', card[:card.index("<details")])
            self.assertRegex(card[:card.index("<details")], r'<header><h3>[^<]+<span class="why">[^<]+</span></h3><span class="st"')
            if 'data-state="conflict"' not in card[:40]:
                self.assertRegex(card[:card.index("<details")], r'<p class="src"><b>Source:</b> <a href="https?://[^"]+">')
        # the questions without a result: regions in the order of every page, each with a reason, ids folded away
        rest = section[section.index("<h3>No result yet</h3>"):]
        listed = re.findall(r"<dt>([^<]+)</dt>", rest)
        self.assertEqual(listed, [name for name in dashboards.REGIONS.values() if name in listed])
        self.assertGreaterEqual(len(listed), 2)
        self.assertRegex(rest, r"<dd><b>[^<]+</b>[^<]*: [A-Za-z]")
        self.assertNotIn('class="why id"', rest[:rest.index("<details")])
        self.assertIn("<summary>Why, for each question</summary>", rest)
        # every question of the measure is in one of the two places, once
        release = dashboards.read_release(self.release)
        for decision in release["decisions"]:
            if decision["scope"]["measure_id"] == "marker-b":
                self.assertEqual(section.count(f'>{decision["id"]}<'), 1, decision["id"])

    def test_a_table_of_values_becomes_cards_on_a_narrow_screen(self):
        page = self.pages["marker-marker-b.html"]
        for caption in ("values stated by official bodies", "steps, by source"):
            box = page[:page.index(caption)]
            box = box[box.rindex('<div class="'):]
            self.assertIn('class="box cards stack"', box, caption)
        self.assertIn('<td data-label="For whom">', page)
        self.assertIn('<td data-label="State of the row">', page)
        self.assertIn('class="box cards stack"', self.pages["evidence.html"])
        css = dashboards.TEMPLATE.read_text(encoding="utf-8")
        narrow = css[css.index("@media (max-width:799px){"):css.index("/* an answer is a card")]
        for rule in (".cards table,.cards tbody,.cards tr,.cards th,.cards td,.cards caption{display:block}", ".cards table.wide,.cards table.wide td,.cards table.wide th,.cards table.wide td:last-child{min-width:0}",
                     ".stack td{display:block"):
            self.assertIn(rule, narrow)
        self.assertRegex(css, r"details\.more>summary\{min-height:44px")

    def test_the_first_page_says_in_one_line_what_was_read_twice_and_what_not(self):
        page = self.pages["index.html"]
        line = page[page.index('<p id="second-reading">'):]
        line = line[:line.index("</p>")]
        found = dict(NUMBER.findall(line))
        self.assertEqual(set(found), {"audits.of", "audits.rows_read", "audits.rows_changed_since", "audits.rows_never_read"})
        self.assertEqual(int(found["audits.of"]), int(found["audits.rows_read"]) + int(found["audits.rows_changed_since"]) + int(found["audits.rows_never_read"]))
        audits = dashboards.read_release(self.release)["coverage"]["audits"]
        self.assertEqual(audits["rows_never_read"], sum(1 for row in dashboards.read_release(self.release)["evidence"] if row["status"] == "machine_verified" and row["id"] not in audits["rows"]))

    def test_no_page_says_in_which_unit_the_values_are_shown(self):
        # each source prints its own unit: a page that names one unit for all says something false
        for name, page in self.pages.items():
            if name.startswith("marker-"):
                self.assertNotRegex(page, r"\), shown in |, shown in [^ ]+\. Every", name)
                self.assertIn("Each value is shown in the unit that its source prints", page, name)

    def test_ages_in_completed_years_say_until_which_birthday(self):
        row = {"age_state": "stated", "age_from": "12", "age_to": "14", "age_to_included": 1, "age_unit": "completed_years"}
        self.assertEqual(dashboards.age_words(row), "12 to 14 years (completed years: until the 15th birthday)")
        self.assertEqual(dashboards.age_words({**row, "age_to": "20"}), "12 to 20 years (completed years: until the 21st birthday)")
        self.assertEqual(dashboards.age_words({**row, "age_unit": "years"}), "12 to 14 years")
        # DECISIONS D-39: a last age that is not inside, beside the band that starts there
        self.assertEqual(dashboards.age_words({**row, "age_from": "10", "age_to": "20", "age_to_included": 0, "age_unit": "years"}), "10 to below 20 years")
        self.assertEqual(dashboards.age_words({**row, "age_from": "20", "age_to": "59", "age_unit": "years"}), "20 to 59 years")

    def test_flags_stored_as_zero_and_one_are_read_as_no_and_yes(self):
        # the release stores a flag as 0 or 1: "not inside" must not be lost on the way to the page
        row = {"low": "3.4", "high": "4.1", "unit": "mmol/L", "form": "two_sided", "low_included": 1, "high_included": 0, "reasons": []}
        self.assertEqual(re.sub(r"<[^>]+>", "", dashboards.value_words(row)), "from 3.4 to below 4.1 mmol/L")
        self.assertEqual(re.sub(r"<[^>]+>", "", dashboards.value_words({**row, "low_included": 0, "high_included": 1})), "above 3.4 to 4.1 mmol/L")

    def test_an_analyser_named_in_another_script_shows_its_latin_name_and_a_group_its_own_name(self):
        method = {"type": "method", "code": "invented", "words": "发明分析系统 (发明 INVENTED i2000 化学发光免疫分析仪)", "negated": False}
        self.assertEqual(dashboards.context_words(method), "with the analyser INVENTED i2000 (发明分析系统 (发明 INVENTED i2000 化学发光免疫分析仪))")
        note = {"type": "only_for", "of": "risk_group", "words": "The goal is for the risk level of the row", "place": {}}
        context = [{"type": "risk_group", "code": "invented-very-high-risk", "words": "invented very high risk", "negated": False}]
        self.assertEqual(dashboards.group_words({"use_notes": [note], "context": context}), "<b>For invented very high risk:</b> ")
        # for a disease the note says who; the words of the context can be a heading of the document
        disease = {"type": "only_for", "of": "disease", "words": "Most adults with invented condition", "place": {}}
        heading = {"type": "condition", "code": "invented-condition", "words": "Management of invented condition", "negated": False}
        self.assertEqual(dashboards.group_words({"use_notes": [disease], "context": [heading]}), "<b>For most adults with invented condition:</b> ")
        self.assertEqual(dashboards.group_words({"use_notes": [], "context": [heading]}), "<b>For management of invented condition:</b> ")
        self.assertEqual(dashboards.context_words({"type": "state", "code": "invented", "words": "with invented state", "negated": False}), "with invented state")

    def test_each_value_says_what_it_is_for_and_whether_it_was_read_a_second_time(self):
        # DECISIONS D-36
        page = self.pages["marker-marker-b.html"]
        self.assertIn("<b>What the document uses it for:</b> to say where a reference population falls", page)
        self.assertIn("<b>What the document uses it for:</b> a band of a scale, not a disease by itself", page)
        self.assertIn("<b>What the document uses it for:</b> not read yet", page)
        self.assertIn("Read a second time by an independent AI: no remark is open", page)
        self.assertIn("Not yet read a second time", page)
        self.assertIn("Read a second time by an independent AI: a remark is open", self.pages["marker-marker-c.html"])
        self.assertEqual(self.coverage["audits"]["rows"], {MEN_A: "read", "marker-b.standard-a-0000.ri.women-18-65": "read", "marker-c.standard-a-0000.ri.women-18-65": "remark"})

    def test_a_row_changed_since_its_second_reading_says_so(self):
        release = dashboards.read_release(self.release)
        row = next(r for r in release["evidence"] if r["id"] == MEN_A)
        release["coverage"]["audits"]["rows"][MEN_A] = "older_revision"
        self.assertIn("Changed since the second reading: this revision is not yet read a second time", dashboards.second_reading_words(release, row))

    def test_the_conditions_around_a_number_travel_with_it(self):
        note = {"type": "confirm_with", "of": None, "words": "a second test on another day", "place": {}}
        words = dashboards.notes_words({"use_notes": [note, {**note, "type": "not_for", "words": "children"}]})
        self.assertEqual(re.sub(r"<[^>]+>", "", words), "To be confirmed with: a second test on another dayNot for: children")
        self.assertEqual(words.count('class="why note"'), 2)
        self.assertEqual(dashboards.notes_words({"use_notes": []}), "")

    def test_the_group_of_an_answer_by_situation_is_named_first(self):
        note = {"type": "only_for", "of": "disease", "words": "people with invented disease", "place": {}}
        self.assertEqual(dashboards.group_words({"use_notes": [note], "context": []}), "<b>For people with invented disease:</b> ")
        context = [{"type": "risk_group", "code": "invented-group", "words": "invented low risk", "negated": False}]
        self.assertEqual(dashboards.group_words({"use_notes": [], "context": context}), "<b>For invented low risk:</b> ")
        self.assertEqual(dashboards.group_words({"use_notes": [{**note, "type": "warning", "of": None}], "context": []}), "")

    def test_an_age_printed_as_a_word_is_shown_as_that_word(self):
        row = {"age_state": "adults", "age_from": None, "age_to": None, "age_unit": None}
        self.assertEqual(dashboards.age_words(row), "adults (as printed, no age in numbers)")
        self.assertNotRegex(dashboards.age_words(row), r"\d")
        self.assertEqual(dashboards.age_words({**row, "age_state": "not_reported"}), "age not reported")

    def test_a_summary_a_copy_and_a_superseded_source_say_so_beside_their_name(self):
        release = dashboards.read_release(self.release)
        source = release["sources"]["standard-a-0000"]
        plain = dashboards.source_words(release, "standard-a-0000")
        self.assertNotIn('class="tag"', plain)
        source["relations"] = [{"type": "summary_of", "target": "standard-a-0000"}]
        self.assertIn('<span class="tag">A summary, not the original document</span>', dashboards.source_words(release, "standard-a-0000"))
        source["relations"] = [{"type": "copy_of", "target": "standard-a-0000"}]
        source["status"] = "superseded"
        words = dashboards.source_words(release, "standard-a-0000")
        self.assertIn("A copy on another site, not compared with the official file", words)
        self.assertIn('<span class="tag">Replaced by a later version</span>', words)

    def test_a_result_with_a_condition_has_its_own_word_and_mark_and_says_the_condition_on_the_first_page(self):
        # DECISIONS D-32: the fourth word
        self.assertEqual(dashboards.STATES["conditional_candidate"][:2], ("Result with a condition", "conditional"))
        self.assertNotEqual(dashboards.MARKS["conditional"], dashboards.MARKS["candidate"])
        index = self.pages["index.html"]
        cell = index[index.index('<td data-label="China">'):]
        cell = cell[:cell.index("</td>")]
        self.assertIn('data-state="conditional_candidate"><svg class="mk-conditional"', cell)
        self.assertIn("Result with a condition", cell)
        self.assertIn("decision limit (with a condition); the document does not say: whether the limit itself is inside", cell)
        europe = index[index.index('<td data-label="Europe">'):]
        self.assertNotIn("the document does not say", europe[:europe.index("</td>")])
        self.assertIn("--conditional:", index)
        marker = self.pages["marker-marker-b.html"]
        row = marker[:marker.index("marker-b.dl.cn.female.general")]
        row = row[row.rindex("<article"):]
        self.assertIn('data-state="conditional_candidate"', row)
        self.assertIn("We do not know whether the limit itself is inside the interval", row)
        self.assertIn("step: Invented step before disease", row)

    def test_the_sources_that_disagree_are_shown_with_their_values(self):
        # DECISIONS D-35, D-37: a conflict is shown with both; no eligible source vanishes from the page
        page = self.pages["marker-marker-b.html"]
        row = page[:page.index("marker-b.ri.eu.female.general")]
        row = row[row.rindex("<article"):]
        self.assertEqual(row.count("One of the sources that disagree:"), 2)
        for words in ("Invented Standard A: reference intervals of Marker B: states other values", "Invented Standard C: reference intervals of Marker B: states other values",
                      'from <span class="val">10.0</span> to <span class="val">20.0</span> mg/dL', 'from <span class="val">11.0</span> to <span class="val">21.0</span> mg/dL'):
            self.assertIn(words, row)

    def test_a_run_that_does_not_count_still_shows_its_figure_and_says_so(self):
        for name in ("methods.html", "marker-marker-b.html"):
            page = self.pages[name]
            self.assertIn("run.invented-method.marker-b.women", page, name)
            self.assertIn("Does not count", page, name)
            self.assertIn('INVENTED_D: <span class="val">0.123456</span> against 0.25', page, name)
        self.assertIn("the figure is there to be read, and it is not a finding", self.pages["methods.html"])
        self.assertNotIn("run.invented-method", self.pages["marker-marker-c.html"])

    def test_a_source_that_may_not_be_published_is_on_no_page(self):
        # gate RIGHTS
        for name, page in self.pages.items():
            self.assertNotIn("Invented Secret Source S", page, name)
            self.assertNotIn("77.7", page, name)
        self.assertIn("1 more are not shown", self.pages["sources.html"])
        self.assertIn("Invented Standard A", self.pages["sources.html"])

    def test_pages_work_without_a_script_and_load_none_from_another_site(self):
        # FR-29
        for name, page in self.pages.items():
            self.assertNotRegex(page, r"<script[^>]+src=", name)
            self.assertEqual(re.findall(r'(?:src|href)="(https?://[^"]+)"', page.split("<main>")[0]),
                             ["https://fonts.googleapis.com/css2?family=Jost:wght@400;500;600&display=swap", "https://biohack.it/", "https://biohack.it/log/",
                              "https://github.com/hackingbiology/biomarkers-range"], name)
            for box in re.findall(r"<div[^>]*data-filter[^>]*>", page):
                self.assertIn(" hidden", box, name)

    def test_every_table_scrolls_in_its_own_box_and_has_a_caption(self):
        # FR-31: works from 320 px
        for name, page in self.pages.items():
            self.assertEqual(page.count("<table"), len(re.findall(r'<div class="box[^"]*" tabindex="0" role="region" aria-label="[^"]+"><table', page)), name)
            self.assertEqual(page.count("<table"), page.count("<caption>"), name)
            self.assertIn('<meta name="viewport" content="width=device-width, initial-scale=1">', page, name)
            self.assertIn("prefers-color-scheme:dark", page, name)

    def test_words_of_the_data_are_escaped(self):
        copy = self.root / "release-escaped"
        shutil.copytree(self.release, copy)
        self.addCleanup(shutil.rmtree, copy)
        import sqlite3
        db = sqlite3.connect(copy / "reference.sqlite")
        db.execute("UPDATE source SET title = 'Invented <b>Standard</b> A & co' WHERE id = 'standard-a-0000'")
        db.commit()
        db.close()
        page = dashboards.pages(dashboards.read_release(copy))["sources.html"]
        self.assertIn("Invented &lt;b&gt;Standard&lt;/b&gt; A &amp; co", page)
        self.assertNotIn("<b>Standard</b>", page)

    def test_check_fails_on_an_old_page_and_on_a_page_left_over(self):
        # FR-29
        out = self.root / "dash"
        arguments = ("--release", str(self.release), "--out", str(out))
        self.assertEqual(run_quiet(dashboards.main, *arguments, "--check")[0], 1)
        self.assertEqual(run_quiet(dashboards.main, *arguments)[0], 0)
        self.assertEqual(run_quiet(dashboards.main, *arguments, "--check")[0], 0)
        self.assertEqual({p.name: p.read_text(encoding="utf-8") for p in out.glob("*.html")}, self.pages)
        index = out / "index.html"
        index.write_text(index.read_text(encoding="utf-8").replace("Where we are", "Where we were"), encoding="utf-8")
        code, printed = run_quiet(dashboards.main, *arguments, "--check")
        self.assertEqual(code, 1)
        self.assertIn("index.html is not up to date", printed)
        run_quiet(dashboards.main, *arguments)
        (out / "marker-marker-gone.html").write_text("old", encoding="utf-8")
        self.assertEqual(run_quiet(dashboards.main, *arguments, "--check")[0], 1)
        run_quiet(dashboards.main, *arguments)
        self.assertFalse((out / "marker-marker-gone.html").exists())

    def test_two_runs_give_the_same_pages(self):
        self.assertEqual(dashboards.pages(dashboards.read_release(self.release)), self.pages)

    def test_no_page_reads_a_clock_or_a_network(self):
        for name in ("coverage.py", "dashboards.py"):
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"^\s*(?:import|from)\s+(datetime|time|random|urllib|socket|http)\b", text, re.M), [], name)


if __name__ == "__main__":
    unittest.main()
