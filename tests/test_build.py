# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""FR-4, FR-5, FR-6: the release is complete, says what it was built from, and is the same twice."""

import ast
import csv
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import brlib  # noqa: E402
import build_db  # noqa: E402

CORE = ROOT / "tests" / "fixtures" / "core"
RELEASE = CORE / "release"
FORBIDDEN = {"datetime", "time", "random", "urllib", "socket"}
BUILD_MODULES = ("brlib.py", "validate.py", "methods.py", "compare.py", "gates.py", "decide.py", "coverage.py",
                 "build_db.py", "diff.py", "explain.py")
AGAIN = ("python3 scripts/build_db.py --data tests/fixtures/core/data --out tests/fixtures/core/release "
         "--release 0.0.0-invented")


def forbidden_imports(path):
    """The modules of FORBIDDEN that a Python file imports, at any depth."""
    found = set()
    for node in ast.walk(ast.parse(Path(path).read_text(encoding="utf-8"))):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
        if isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        found |= {n.split(".")[0] for n in names} & FORBIDDEN
    return found


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for part in ("data", "method", "build"):
            shutil.copytree(CORE / part, self.root / part)
        self.data, self.out = self.root / "data", self.root / "out"

    def build(self, release="0.0.0-invented"):
        return build_db.build(self.data, self.out, release)

    def query(self, sql, folder=None):
        db = sqlite3.connect((folder or self.out) / "reference.sqlite")
        self.addCleanup(db.close)
        return db.execute(sql).fetchall()

    def correct_a_bound(self):
        path = self.data / "evidence" / "invented" / "marker-b.jsonl"
        rows = brlib.read_jsonl(path)
        next(r for r in rows if r["id"].endswith("standard-a-0000.ri.men-18-65"))["high"] = "25.0"
        brlib.write_jsonl(path, rows, "evidence")


class Release(Case):
    def test_the_stored_release_is_the_build_of_the_stored_data(self):
        self.build()
        self.assertEqual(build_db.differences(RELEASE, self.out), [], f"build it again: {AGAIN}")

    def test_the_files_of_the_release(self):
        self.build()
        self.assertEqual(sorted(p.name for p in self.out.iterdir()),
                         ["coverage.json", "decisions.csv", "decisions.jsonl", "evidence.csv", "manifest.json",
                          "reference.sqlite", "runs.jsonl"])
        self.assertEqual((self.out / "coverage.json").read_bytes(), (self.root / "build" / "coverage.json").read_bytes())
        self.assertEqual(brlib.read_jsonl(self.out / "decisions.jsonl"), brlib.read_jsonl(self.root / "build" / "decisions.jsonl"))
        self.assertEqual(len(brlib.read_jsonl(self.out / "runs.jsonl")), 1)

    def test_tables_and_rows_in_the_order_of_load(self):
        manifest = self.build()
        rows = {t["name"]: t["rows"] for t in manifest["tables"]}
        self.assertEqual(list(rows), ["measure", "source", "artifact", "cohort", "stratum", "evidence", "search",
                                      "decision", "candidate", "run", "manifest"])
        evidence = brlib.load("evidence", self.data)
        self.assertEqual(rows["evidence"], len(evidence))
        self.assertEqual(rows["stratum"], sum(len(c["strata"]) for c in brlib.load("cohorts", self.data)))
        self.assertEqual(self.query("SELECT id, revision FROM evidence ORDER BY rowid"),
                         [(r["id"], r["revision"]) for r in evidence])
        self.assertEqual(rows["candidate"], self.query("SELECT sum(json_array_length(candidates)) FROM decision")[0][0])

    def test_a_column_for_each_scalar_field_and_json_text_for_the_rest(self):
        self.build()
        names = [r[1] for r in self.query("PRAGMA table_info(evidence)")]
        fields = brlib.schema("evidence")["required"]
        age = ["age_state", "age_from", "age_from_included", "age_to", "age_to_included", "age_unit"]
        at = fields.index("age")
        self.assertEqual(names, fields[:at] + age + fields[at + 1:])
        row = self.query("SELECT low, low_included, revision, age_from, age_to_included, locator, context, human_review, "
                         "typeof(low), typeof(revision) FROM evidence WHERE id LIKE '%standard-a-0000.ri.men-18-65'")[0]
        self.assertEqual(row[:5], ("12.0", 1, 1, "18", 0))
        self.assertEqual(json.loads(row[5])["page"], 3)
        self.assertEqual((row[6], row[7], row[8], row[9]), ("[]", None, "text", "integer"))
        self.assertEqual(self.query("SELECT cohort_id, id, sex, age_unit, n FROM stratum WHERE cohort_id LIKE 'survey%'"),
                         [("survey-d-0000:reference-people", "women-18-65", "female", "years", 500)])

    def test_the_csv_files_have_the_columns_and_rows_of_the_tables(self):
        self.build()
        for name, table in (("evidence.csv", "evidence"), ("decisions.csv", "decision")):
            with self.subTest(name), open(self.out / name, encoding="utf-8", newline="") as f:
                lines = list(csv.reader(f))
                self.assertEqual(lines[0], [r[1] for r in self.query(f"PRAGMA table_info({table})")])
                stored = self.query(f"SELECT * FROM {table} ORDER BY rowid")
                self.assertEqual(lines[1:], [["" if v is None else str(v) for v in row] for row in stored])
                self.assertGreater(len(stored), 0)

    def test_views(self):
        self.build()
        first = self.query("SELECT evidence_id, revision, status, source_title FROM v_first_set")
        current = [r for r in brlib.current(brlib.load("evidence", self.data)) if r["measure_id"] != "marker-b-molar"]
        self.assertEqual(len(first), len(current))
        self.assertIn(("marker-b.standard-a-0000.ri.women-18-65", 2, "machine_verified",
                       "Invented Standard A: reference intervals of Marker B"), first)
        chosen = self.query("SELECT region, sex, state, evidence_id, low, high, unit FROM v_decision "
                            "WHERE measure_id = 'marker-b' AND region IN ('EU', 'US') ORDER BY decision_id")
        self.assertEqual(chosen, [
            ("EU", "female", "conflict", None, None, None, None),
            ("EU", "male", "machine_candidate", "marker-b.standard-a-0000.ri.men-18-65", "12.0", "24.0", "mg/dL"),
            ("US", "female", "insufficient_evidence", None, None, None, None),
            ("US", "male", "insufficient_evidence", None, None, None, None)])

    def test_foreign_keys_are_on(self):
        path = self.data / "evidence" / "invented" / "marker-c.jsonl"
        rows = brlib.read_jsonl(path)
        rows[0]["source_id"] = "guideline-z-0000"
        brlib.write_jsonl(path, rows, "evidence")
        with self.assertRaises(sqlite3.IntegrityError):
            self.build()

    def test_an_empty_data_folder_gives_an_empty_release(self):
        shutil.rmtree(self.data)
        shutil.rmtree(self.root / "build")
        self.data.mkdir()
        manifest = self.build()
        self.assertEqual({t["rows"] for t in manifest["tables"] if t["name"] != "manifest"}, {0})
        self.assertEqual((self.out / "coverage.json").read_text(encoding="utf-8"), "{}\n")
        self.assertEqual((self.out / "decisions.jsonl").read_bytes(), b"")


class Manifest(Case):
    def test_it_holds_what_fr5_lists_and_no_time_and_no_own_hash(self):
        manifest = self.build("9.9.9-invented")
        self.assertEqual(list(manifest), ["release", "schema_version", "rules_version", "rules_sha256", "inputs",
                                          "tables", "files", "tools"])
        self.assertEqual(manifest, json.loads((self.out / "manifest.json").read_text(encoding="utf-8")))
        self.assertEqual((manifest["release"], manifest["rules_version"]), ("9.9.9-invented", "0.0-invented"))
        self.assertEqual(sorted(manifest["tools"]), ["pdftotext", "python", "sqlite"])
        self.assertEqual(manifest["tools"]["sqlite"], sqlite3.sqlite_version)
        self.assertNotIn("manifest.json", [f["name"] for f in manifest["files"]])

    def test_every_hash_can_be_computed_again(self):
        manifest = self.build()
        self.assertEqual(manifest["tables"], build_db.digests(self.out / "reference.sqlite"))
        self.assertEqual(manifest["rules_sha256"], brlib.sha256_file(self.root / "method" / "rules-v2.json"))
        for item in manifest["files"]:
            self.assertEqual(item["sha256"], brlib.sha256_file(self.out / item["name"]), item["name"])
        paths = [i["path"] for i in manifest["inputs"]]
        for item in manifest["inputs"]:
            base = ROOT if item["path"].startswith("schema/") else self.root
            self.assertEqual(item["sha256"], brlib.sha256_file(base / item["path"]), item["path"])
        on_disk = [p.relative_to(self.root).as_posix() for p in self.root.rglob("*")
                   if p.is_file() and self.out not in p.parents and p.name != "reviewers.json" and p.name != "reason-codes.json"]
        schemas = [f"schema/{p.name}" for p in (ROOT / "schema").glob("*.schema.json")]
        self.assertEqual(sorted(paths), sorted(on_disk + schemas))

    def test_a_table_digest_follows_the_rows(self):
        before = {t["name"]: t["digest"] for t in self.build()["tables"]}
        self.correct_a_bound()
        after = {t["name"]: t["digest"] for t in self.build()["tables"]}
        changed = {name for name in before if before[name] != after[name]}
        self.assertEqual(changed, {"evidence", "manifest"})  # manifest: the hash of the input file


class Twice(Case):
    def test_two_builds_in_two_processes_are_equal(self):
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_db.py"), "--data", str(self.data), "--check-twice"],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("two builds give equal tables, JSONL and CSV files", done.stdout)
        self.assertIn("the bytes of reference.sqlite are", done.stdout)

    def test_two_builds_of_different_data_are_seen_as_different(self):
        self.build()
        first = self.out
        self.correct_a_bound()
        self.out = self.root / "second"
        self.build()
        found = build_db.differences(first, self.out)
        self.assertIn("evidence.csv differs", found)
        self.assertTrue(any(line.startswith("table evidence:") for line in found), found)
        self.assertNotIn("decisions.csv differs", found)

    def test_the_versions_of_the_tools_do_not_make_two_builds_differ(self):
        self.build()
        manifest = json.loads((self.out / "manifest.json").read_text(encoding="utf-8"))
        manifest["tools"]["sqlite"] = "0.0.0-invented"
        other = self.root / "other"
        shutil.copytree(self.out, other)
        (other / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.assertEqual(build_db.differences(self.out, other), [])
        manifest["release"] = "9.9.9-invented"
        (other / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        self.assertEqual(build_db.differences(self.out, other), ["manifest.json differs"])

    def test_check_writes_nothing_and_fails_on_an_old_release(self):
        self.build()
        command = [sys.executable, str(ROOT / "scripts" / "build_db.py"), "--data", str(self.data), "--out", str(self.out), "--check"]
        self.assertEqual(subprocess.run(command, capture_output=True, check=False).returncode, 0)
        self.correct_a_bound()
        before = {p.name: p.read_bytes() for p in self.out.iterdir()}
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 1)
        self.assertIn("the release is old", done.stdout)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.out.iterdir()})


class NoClockNoNetwork(unittest.TestCase):
    def test_no_build_module_imports_a_clock_a_die_or_the_network(self):
        present = [ROOT / "scripts" / name for name in BUILD_MODULES if (ROOT / "scripts" / name).exists()]
        self.assertGreaterEqual(len(present), 5)
        for path in present:
            with self.subTest(path.name):
                self.assertEqual(forbidden_imports(path), set())

    def test_the_test_sees_such_an_import(self):
        self.assertEqual(forbidden_imports(CORE / "imports_clock.py"), {"time", "urllib"})


if __name__ == "__main__":
    unittest.main()
