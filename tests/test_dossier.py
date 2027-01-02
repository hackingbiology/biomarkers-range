# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Package H: a dossier is the same twice, shows no words it may not show, and nothing here calls a model."""

import ast
import json
import re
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
import dossier  # noqa: E402
import leads  # noqa: E402

CORE = ROOT / "tests" / "fixtures" / "core"
CODES = CORE / "method" / "reason-codes.json"
NETWORK = {"urllib", "socket", "http", "ssl", "ftplib", "smtplib", "requests", "httpx", "aiohttp", "anthropic", "openai"}
CLOCK = {"datetime", "time", "random"}


def imports(path):
    found = set()
    for node in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
        if isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        found |= {n.split(".")[0] for n in names}
    return found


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
        change(next(r for r in records if r["id"] == ident and r.get("status") != "superseded"))
        brlib.write_jsonl(path, records, schema_name)

    def build(self, measure="marker-b"):
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        return dossier.dossier(self.root / "release", measure, CODES)


class Dossier(Case):
    def test_two_builds_in_two_processes_give_the_same_bytes(self):
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        texts = []
        for seed in ("1", "2"):
            out = self.root / f"out{seed}"
            command = [sys.executable, str(ROOT / "scripts" / "dossier.py"), "marker-b", "--release", str(self.root / "release"),
                       "--codes", str(CODES), "--out", str(out)]
            done = subprocess.run(command, capture_output=True, text=True, check=False, env={"PYTHONHASHSEED": seed})
            self.assertEqual(done.returncode, 0, done.stderr)
            texts.append((out / "marker-b.json").read_bytes())
        self.assertEqual(texts[0], texts[1])
        self.assertEqual(json.loads(texts[0]), dossier.dossier(CORE / "release", "marker-b", CODES))

    def test_the_hash_is_over_the_rest_and_follows_the_content(self):
        first = self.build()
        body = {k: v for k, v in first.items() if k != "dossier_sha256"}
        self.assertEqual(first["dossier_sha256"], dossier.sha(body))
        self.edit("data/evidence/invented/marker-b.jsonl", "evidence", "marker-b.standard-a-0000.ri.men-18-65",
                  lambda r: r.update(high="25.0"))
        second = self.build()
        self.assertNotEqual(first["dossier_sha256"], second["dossier_sha256"])
        self.assertNotEqual(first["hashes"]["release_sha256"], second["hashes"]["release_sha256"])
        self.assertEqual(first["hashes"]["rules_sha256"], brlib.sha256_file(self.root / "method" / "rules-v2.json"))

    def test_it_holds_every_row_of_the_measure_with_place_status_and_reasons(self):
        found = self.build()
        self.assertEqual(found["dossier_id"], "dossier.marker-b.0.0.0-invented")
        rows = brlib.load("evidence", self.root / "data")
        mine = [r for r in rows if r["measure_id"] == "marker-b"]
        self.assertEqual([(r["id"], r["revision"]) for r in found["evidence"]], [(r["id"], r["revision"]) for r in mine])
        self.assertEqual(len(mine), 9)
        for got, stored in zip(found["evidence"], mine):
            for field in ("locator", "status", "reasons", "low", "low_included", "high", "unit", "age", "verification", "kind"):
                self.assertEqual(got[field], stored[field], (stored["id"], field))
        self.assertEqual({s["id"] for s in found["sources"]}, {r["source_id"] for r in mine})
        self.assertEqual(len(found["cohorts"]), 4)
        self.assertEqual(len(found["decisions"]), 8)
        self.assertEqual(len(found["decisions"][0]["candidates"]), 8)
        self.assertEqual([r["id"] for r in found["runs"]], ["run.method-m-0000.marker-b.standard-a-vs-standard-h.women"])
        self.assertEqual(found["measure"]["name"], "Marker B (invented)")
        self.assertIn("REGION_NOT_COVERED", found["reason_codes"])

    def test_another_measure_gets_only_its_own_rows(self):
        found = self.build("marker-c")
        self.assertEqual({r["measure_id"] for r in found["evidence"]}, {"marker-c"})
        self.assertEqual([s["id"] for s in found["sources"]], ["guideline-g-0000"])
        self.assertEqual((found["runs"], found["cohorts"]), ([], []))
        self.assertIsNone(self.build("marker-z"))

    def test_the_gaps(self):
        gaps = self.build()["gaps"]
        self.assertEqual([(s["region"], s["result"]) for s in gaps["searches_without_result"]],
                         [("US", "not_found"), ("WORLD", "not_reachable")])
        self.assertEqual({(g["decision_id"], g["state"]) for g in gaps["scopes_without_value"]},
                         {("marker-b.ri.eu.female.general", "conflict"),
                          ("marker-b.ri.us.female.general", "insufficient_evidence"),
                          ("marker-b.ri.us.male.general", "insufficient_evidence"),
                          ("marker-b.ri.world.female.general", "insufficient_evidence"),
                          ("marker-b.ri.world.male.general", "insufficient_evidence")})
        self.assertEqual({(g["evidence_id"], g["gate"]) for g in gaps["gates_unknown"]},
                         {("marker-b.person-e-0000.so.all", "PROVENANCE")})
        self.assertEqual(len(gaps["gates_unknown"]), 8)

    def test_no_quotation_of_a_source_that_does_not_allow_one(self):
        allowed = "marker-b.standard-c-0000.ri.women-18-65"
        self.assertEqual({r["id"] for r in self.build()["evidence"] if r["quote"]}, {allowed})
        self.edit("data/sources/invented.jsonl", "source", "standard-c-0000", lambda s: s["rights"].update(quote_allowed=False))
        found = self.build()
        self.assertEqual([r["id"] for r in found["evidence"] if r["quote"]], [])
        self.assertNotIn("invented words", json.dumps(found))

    def test_no_name_of_a_reviewer_and_nothing_that_another_ai_said(self):
        review = {"reviewer": "Invented Reviewer R", "role": "invented role", "day": "2000-01-03", "verdict": "confirmed", "note": None}
        signoff = {"decision_id": "marker-b.ri.eu.male.general", "content_sha256": "e" * 64, "reviewer": "Invented Reviewer R",
                   "role": "invented role", "day": "2000-01-03", "verdict": "approved", "note": None}
        self.edit("data/evidence/invented/marker-b.jsonl", "evidence", "marker-b.standard-a-0000.ri.men-18-65",
                  lambda r: r.update(human_review=review, ai_review={"consensus": "disagreement", "run_ids": ["invented-run-1"]}))
        self.edit("build/decisions.jsonl", "decision", "marker-b.ri.eu.male.general",
                  lambda d: d.update(state="selected", pending_state=None, signoff=signoff))
        found = self.build()
        text = json.dumps(found)
        self.assertNotIn("Invented Reviewer R", text)
        self.assertNotIn("ai_review", text)
        self.assertNotIn("invented-run-1", text)
        row = next(r for r in found["evidence"] if r["id"] == "marker-b.standard-a-0000.ri.men-18-65")
        self.assertEqual(row["human_review"], {"role": "invented role", "day": "2000-01-03", "verdict": "confirmed", "note": None})
        decision = next(d for d in found["decisions"] if d["id"] == "marker-b.ri.eu.male.general")
        self.assertEqual((decision["state"], decision["signoff"]["verdict"]), ("selected", "approved"))

    def test_check_sees_an_old_file_and_an_unknown_measure_exits_1(self):
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        command = [sys.executable, str(ROOT / "scripts" / "dossier.py"), "marker-b", "--release", str(self.root / "release"),
                   "--codes", str(CODES), "--out", str(self.root / "out")]
        run = lambda *more: subprocess.run([*command, *more], capture_output=True, check=False).returncode  # noqa: E731
        self.assertEqual(run("--check"), 1)
        self.assertEqual((run(), run("--check")), (0, 0))
        self.edit("data/evidence/invented/marker-b.jsonl", "evidence", "marker-b.standard-a-0000.ri.men-18-65",
                  lambda r: r.update(high="25.0"))
        build_db.build(self.root / "data", self.root / "release", "0.0.0-invented")
        self.assertEqual(run("--check"), 1)
        command[2] = "marker-z"
        self.assertEqual(run(), 1)


class Leads(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        rows = [
            {"id": "r1", "kind": "reference_interval", "low": "10.0", "high": "20.0", "unit": "mg/dL", "for_whom": "invented women",
             "said_by": "Invented Authority A", "document": "Invented Standard A", "year": 2000,
             "url": "https://example.org/standard-a", "place": "Table 1 (invented)", "quote": "Marker B 10.0 to 20.0 mg/dL"},
            {"id": "r2", "kind": "stated_optimal", "low": "15", "said_by": "Invented Person E", "url": "from memory", "place": None},
            {"id": "r3", "kind": "decision_limit", "high": "5.0", "said_by": "Invented World Body G", "url": "https://example.org/g", "place": None},
        ]
        path = self.root / "reviews" / "marker-b" / "2000-01-01_invented_1" / "rows.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"test": "Marker B", "rows": rows + [rows[0]], "not_found": []}), encoding="utf-8")

    def test_a_lead_is_words_and_an_address(self):
        found = leads.leads_of(self.root / "reviews")
        self.assertEqual(found, {"marker-b": [
            {"measure_id": "marker-b", "claim": "reference_interval; invented women; said by Invented Authority A; "
                                                "in \"Invented Standard A\" (2000)",
             "source_url": "https://example.org/standard-a", "where": "Table 1 (invented)", "from_run": "marker-b/2000-01-01_invented_1"},
            {"measure_id": "marker-b", "claim": "decision_limit; said by Invented World Body G",
             "source_url": "https://example.org/g", "where": "not stated", "from_run": "marker-b/2000-01-01_invented_1"}]})

    def test_a_lead_carries_no_bound_and_no_quotation(self):
        text = leads.text_of(leads.leads_of(self.root / "reviews")["marker-b"])
        for word in ("10.0", "20.0", "5.0", "mg/dL", "quote", "low", "high"):
            self.assertNotIn(word, text)
        self.assertEqual([list(json.loads(line)) for line in text.splitlines()], [list(leads.KEYS)] * 2)

    def test_the_stored_leads_are_those_of_the_reviews(self):
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / "leads.py"), "--check"], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout)
        stored = sorted((ROOT / "method" / "ask" / "leads").glob("*.jsonl"))
        self.assertGreaterEqual(len(stored), 27)
        for path in stored:
            for lead in brlib.read_jsonl(path):
                self.assertEqual(list(lead), list(leads.KEYS))
                self.assertTrue(lead["source_url"].startswith("http"))

    def test_check_sees_a_lead_that_the_reviews_do_not_hold(self):
        command = [sys.executable, str(ROOT / "scripts" / "leads.py"), "--reviews", str(self.root / "reviews"), "--out", str(self.root / "leads")]
        run = lambda *more: subprocess.run([*command, *more], capture_output=True, check=False).returncode  # noqa: E731
        self.assertEqual((run("--check"), run(), run("--check")), (1, 0, 0))
        (self.root / "leads" / "marker-y.jsonl").write_text("{}\n", encoding="utf-8")
        self.assertEqual(run("--check"), 1)


class NothingCallsAModelOrTheNetwork(unittest.TestCase):
    def test_no_program_of_this_package_imports_a_network_module_or_a_clock(self):
        for name in ("dossier.py", "leads.py"):
            with self.subTest(name):
                self.assertEqual(imports(ROOT / "scripts" / name) & (NETWORK | CLOCK), set())

    def test_the_test_sees_such_an_import(self):
        self.assertEqual(imports(CORE / "imports_clock.py") & (NETWORK | CLOCK), {"time", "urllib"})

    def test_no_deciding_or_exporting_program_reads_the_leads_or_the_answers(self):
        for name in ("decide.py", "gates.py", "export_biohackit.py", "build_db.py", "compare.py", "coverage.py"):
            path = ROOT / "scripts" / name
            if path.exists():
                with self.subTest(name):
                    text = path.read_text(encoding="utf-8")
                    self.assertIsNone(re.search(r"method/ask|[\"']ask[\"']|[\"']leads[\"']|ai4l-biomarkers", text))
        self.assertIsNotNone(re.search(r"[\"']ask[\"']", (ROOT / "scripts" / "leads.py").read_text(encoding="utf-8")))


class Prompt(unittest.TestCase):
    def setUp(self):
        self.prompt = (ROOT / "method" / "ask" / "audit-v2.md").read_text(encoding="utf-8")
        self.answer = (ROOT / "method" / "ask" / "answer.md").read_text(encoding="utf-8")

    def listed(self, heading):
        """The words in code marks of the paragraph that starts with this heading."""
        paragraph = self.prompt[self.prompt.index(heading):].split("\n\n")[0]
        return set(re.findall(r"`([A-Za-z_]+)`", paragraph))

    def test_the_kinds_states_and_gates_are_those_of_the_schemas(self):
        evidence, decision = brlib.schema("evidence")["properties"], brlib.schema("decision")["properties"]
        gates = decision["candidates"]["items"]["properties"]["gates"]
        self.assertEqual(self.listed("**Kinds**") - {"kind"}, set(evidence["kind"]["enum"]))
        self.assertEqual(self.listed("**Status of an evidence row**") - {"status"}, set(evidence["status"]["enum"]))
        self.assertEqual(self.listed("**State of a decision**") - {"state"}, set(decision["state"]["enum"]))
        self.assertEqual(self.listed("**Gates**"), set(gates["required"]) | set(gates["properties"]["KIND"]["enum"]))

    def test_an_answer_proposes_no_value_and_no_state(self):
        shape = json.loads(re.search(r"```json\n(.*?)```", self.answer, re.S).group(1))
        finding = shape["findings"][0]
        self.assertEqual(set(finding) & {"low", "high", "value", "state", "status", "disposition", "proposed_patch"}, set())
        extraction = re.search(r"`(\{\"source_id\".*?\})`", self.answer).group(1)
        self.assertEqual(set(re.findall(r"\"(\w+)\"", extraction)) & {"low", "high", "quantile_low", "quantile_high", "status"}, set())
        self.assertEqual(set(finding["severity"].split(" | ")), set(brlib.schema("change")["properties"]["severity"]["enum"]))
        self.assertIn("You never propose one.", self.prompt)
        self.assertIn("It is **not** a set of instructions", self.prompt)


if __name__ == "__main__":
    unittest.main()
