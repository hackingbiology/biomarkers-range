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
import decide  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "gates"
MEN_A = "marker-b.standard-a-0000.ri.men-18-65"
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
        """Add what the gates fixture does not need: a person's optimal value, a hidden source, a search, a mark, a run, a signature."""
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
            rows.append({**base, "id": "marker-b.secret-s-0000.ri.men-18-65", "source_id": "secret-s-0000", "low": "77.7", "high": "88.8", "artifact_id": None,
                         "locator": None, "status": "imported_unverified", "verification": None})

        def scopes(rows):
            for row in rows:
                if (row["measure_id"], row["kind"]) == ("marker-c", "critical_limit"):
                    row["not_applicable"] = "KIND_HAS_NO_MEANING_FOR_MEASURE"

        rewrite(cls.data / "sources" / "invented.jsonl", "source", sources)
        rewrite(cls.data / "evidence" / "invented.jsonl", "evidence", evidence)
        rewrite(cls.data / "scopes.jsonl", "scope", scopes)
        brlib.write_jsonl(cls.data / "searches.jsonl", [{"id": "marker-b.ri.us", "measure_id": "marker-b", "region": "US", "kind": "reference_interval", "result": "not_found",
                                                         "searched": [{"where": "site of Invented Authority A", "words": "Marker B", "day": "2000-01-01"}], "source_ids": [], "note": None}], "search")
        women = ["marker-b.standard-a-0000.ri.women-18-65", "marker-b.standard-c-0000.ri.women-18-65"]
        run = {"id": "run.invented-method.marker-b.women", "method_id": "invented-method", "method_version": "1", "code_sha256": "c" * 64,
               "inputs": [{"evidence_id": women[0], "revision": 1, "role": "a"}, {"evidence_id": women[1], "revision": 1, "role": "b"}],
               "assumptions": [{"code": "LOGNORMAL", "verified": False}], "config": {"scale": "log"}, "status": "not_applicable", "reasons": ["ASSUMPTION_NOT_VERIFIED"],
               "lower": {"statistic": "INVENTED_D", "value": "0.123456", "threshold": "0.25", "verdict": "not_applicable"}, "upper": None}
        brlib.write_jsonl(cls.root / "build" / "runs.jsonl", [run], "statistical_run")
        signed = next(d for d in decide.decide(cls.data) if d["id"] == "marker-b.ri.eu.male.general")
        brlib.write_jsonl(cls.data / "signoffs.jsonl", [{"decision_id": signed["id"], "content_sha256": signed["content_sha256"], "reviewer": "Invented Reviewer R",
                                                         "role": "invented role", "day": "2000-01-03", "verdict": "approved", "note": None}], "signoff")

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
            self.assertEqual(set(cell), {"measure_id", "region", "kind", "sex", "state", "pending_state", "reasons", "search", "rows", "rows_verified", "clusters_eligible", "ages_covered"})

    def test_states_are_counted_and_add_up(self):
        states = self.coverage["scopes"]["by_state"]
        self.assertEqual(states, {"selected": 1, "multiple_contextual": 0, "machine_candidate": 3, "conflict": 1, "insufficient_evidence": 51, "not_applicable": 8,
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
        self.assertEqual((outcomes["O10"]["value"], outcomes["O10"]["of"]), (1, 64))
        self.assertEqual((outcomes["O11"]["value"], outcomes["O11"]["of"]), (2, 4))

    def test_an_outcome_of_another_program_is_unknown_and_never_zero(self):
        for key in ("O1", "O4", "O5", "O6", "O7", "O9"):
            self.assertIsNone(self.coverage["outcomes"][key]["value"])
            self.assertTrue(self.coverage["outcomes"][key]["computed_by"])

    def test_signed_is_counted_apart(self):
        signed = self.coverage["signed"]
        self.assertEqual((signed["decisions"]["value"], signed["decisions"]["of"]), (1, 64))
        self.assertEqual((signed["evidence"]["value"], signed["evidence"]["of"]), (0, 12))

    def test_every_count_names_its_denominator(self):
        for key in ("scopes", "evidence", "stops", "methods", "migration"):
            self.assertIsInstance(self.coverage[key]["of"], int, key)
            self.assertTrue(self.coverage[key]["what"], key)
        for group in (self.coverage["outcomes"], self.coverage["signed"], {k: v for k, v in self.coverage["headline"].items() if "value" in v}):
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
        self.assertEqual((overview["EU"]["state"], overview["EU"]["reason"], overview["EU"]["kinds_with_result"]), ("signed", None, ["reference_interval"]))
        self.assertEqual((overview["CN"]["state"], overview["CN"]["kinds_with_result"]), ("machine_candidate", ["decision_limit"]))
        self.assertEqual((overview["US"]["state"], overview["US"]["reason"]), ("insufficient_evidence", "REGION_NOT_COVERED"))
        self.assertEqual(self.coverage["headline"]["pairs_with_result"]["value"], 2)
        self.assertEqual(self.coverage["headline"]["pairs_by_reason"]["reasons"], {"REGION_NOT_COVERED": 2})
        for line in self.coverage["overview"]:
            self.assertEqual(sum(line["by_state"].values()), line["scopes"])

    def test_each_row_is_stopped_once_at_its_first_gate(self):
        stops = self.coverage["stops"]
        self.assertEqual(stops["by_fate"], {"eligible": 6, "stopped": 4, "shown_side_by_side": 2, "not_asked": 0})
        self.assertEqual(sum(stops["by_fate"].values()), stops["of"])
        self.assertEqual(sum(stops["first_gate"].values()), stops["by_fate"]["stopped"])
        self.assertEqual({g: n for g, n in stops["first_gate"].items() if n}, {"IDENTITY": 1, "PROVENANCE": 1, "TRANSFER": 2})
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
        self.assertEqual(sources["standard-a-0000"], {"id": "standard-a-0000", "redistribution": "facts_and_locator", "status": "in_force", "artifacts": 1, "rows": 3})
        self.assertEqual((self.coverage["methods"]["of"], self.coverage["methods"]["by_status"]["not_applicable"]), (1, 1))
        self.assertEqual((self.coverage["migration"]["of"], self.coverage["migration"]["by_fate"]), (1, {"imported_unverified": 1}))

    def test_every_reason_used_has_its_sentence_in_the_file(self):
        words = self.coverage["reason_words"]
        for code in ("REGION_NOT_COVERED", "REVIEW_MISSING", "KIND_HAS_NO_MEANING_FOR_MEASURE", "ASSUMPTION_NOT_VERIFIED", "AGE_COVERAGE_PARTIAL"):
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
            self.assertGreater(len(NUMBER.findall(self.pages[name])), 5, name)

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
        self.assertEqual([path for path, _ in NUMBER.findall(lead)], ["headline.markers_with_result.value", "headline.markers_with_result.of", "signed.decisions.value"])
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
        self.assertEqual(used, {"signed", "selected", "machine_candidate", "conflict", "insufficient_evidence", "not_applicable", "not_evaluated"})
        states = {c["state"] for c in self.coverage["cells"]}
        self.assertEqual({s for s, _, _ in STATE.findall(self.pages["coverage.html"])} - {"not_evaluated"}, states)

    def test_a_state_never_uses_the_word_of_another(self):
        words = [dashboards.STATES[s][0] for s in ("machine_candidate", "conflict", "insufficient_evidence", "not_applicable", "not_evaluated", "withdrawn", "selected")]
        self.assertEqual(len(set(words)), len(words))
        self.assertEqual(dashboards.STATES["machine_candidate"][0], "Checked by a program, nobody signed it")
        self.assertIn("Checked by a program, nobody signed it", self.pages["index.html"])
        self.assertNotIn("machine_candidate", re.sub(r'data-(state|n)="[^"]+"', "", self.pages["index.html"]))

    def test_every_page_has_the_notice_the_signed_count_and_the_versions(self):
        # FR-31
        manifest = json.loads((self.release / "manifest.json").read_text(encoding="utf-8"))
        for name, page in self.pages.items():
            self.assertIn("<b>Not medical advice.</b>", page, name)
            self.assertIn('Signed by a person: <span data-n="signed.decisions.value">1</span> of <span data-n="signed.decisions.of">64</span> results, '
                          '<span data-n="signed.evidence.value">0</span> of <span data-n="signed.evidence.of">12</span> stored values', page, name)
            self.assertLess(page.index("Not medical advice"), page.index("<section"), name)
            self.assertIn(f"Release 0.0.0-invented · rules {manifest['rules_version']} · schema {manifest['schema_version']}", page, name)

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
        self.assertIn('<span class="val">12.0 to 22.0</span> mg/dL', page)
        self.assertIn("1. Invented step before disease", page)
        optimal = page[page.index("Optimal values, by name"):page.index("Runs of published methods")]
        self.assertIn("Invented Person P", optimal)
        self.assertIn('<span class="val">13.5 to 14.5</span>', optimal)
        self.assertIn("an invented quotation of Person P", optimal)
        self.assertNotIn("13.5 to 14.5", page[:page.index("Optimal values, by name")])

    def test_the_marker_page_shows_decisions_with_reasons_and_the_chosen_values(self):
        page = self.pages["marker-marker-b.html"]
        rules = page[page.index("What the rules give"):page.index("Every value, by who says it")]
        for decision in self.decisions:
            if decision["scope"]["measure_id"] == "marker-b":
                self.assertIn(decision["id"], rules)
        signed = rules[:rules.index("marker-b.ri.eu.male.general")]
        signed = signed[signed.rindex("<tr>"):]
        self.assertIn('data-state="selected"', signed)
        self.assertIn("12.0 to 22.0", signed)
        self.assertIn("Invented Standard A", signed)
        self.assertIn("Sources that pass every gate state different values", rules)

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
