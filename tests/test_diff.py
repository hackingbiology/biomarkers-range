# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""FR-7: the diff of two invented releases finds what changed, and nothing else."""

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
import diff  # noqa: E402

CORE = ROOT / "tests" / "fixtures" / "core"
MEN = "marker-b.standard-a-0000.ri.men-18-65"


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for part in ("data", "method", "build"):
            shutil.copytree(CORE / part, self.root / part)
        self.old, self.new = self.root / "old", self.root / "new"
        build_db.build(self.root / "data", self.old, "0.0.1-invented")

    def edit(self, file, schema_name, change):
        path = self.root / file
        records = brlib.read_jsonl(path)
        change(records)
        brlib.write_jsonl(path, records, schema_name)

    def correct_a_bound(self):
        """A correction is a new revision; the old one stays, superseded."""
        def change(rows):
            old = next(r for r in rows if r["id"] == MEN)
            rows.append({**old, "revision": 2, "supersedes": 1, "high": "25.0"})
            old["status"] = "superseded"
        self.edit("data/evidence/invented/marker-b.jsonl", "evidence", change)

    def withdraw_a_source(self):
        self.edit("data/sources/invented.jsonl", "source",
                  lambda rows: next(r for r in rows if r["id"] == "standard-h-0000").update(status="retracted"))

    def change_a_rule(self):
        path = self.root / "method" / "rules-v2.json"
        rules = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps({**rules, "version": "0.1-invented"}), encoding="utf-8")

    def changes(self):
        build_db.build(self.root / "data", self.new, "0.0.2-invented")
        return diff.changes(self.old, self.new)


class Diff(Case):
    def test_the_same_release_twice_gives_no_line(self):
        self.assertEqual(self.changes(), [])

    def test_a_corrected_bound_a_withdrawn_source_and_a_changed_rule_and_nothing_else(self):
        self.correct_a_bound()
        self.withdraw_a_source()
        self.change_a_rule()
        found = self.changes()
        self.assertEqual([(c["subject_type"], c["subject_id"], c["change_type"], c["fields"], c["severity"]) for c in found], [
            ("source", "standard-h-0000", "source_withdrawn", ["status"], "label"),
            ("evidence", MEN, "correction", ["high"], "bound"),
            ("rules", "method/rules-v2.json", "policy", ["rules_version", "rules_sha256"], "none"),
        ])
        self.assertEqual((found[1]["before"], found[1]["after"]), ({"high": "24.0"}, {"high": "25.0"}))
        self.assertEqual((found[0]["before"], found[0]["after"]), ({"status": "in_force"}, {"status": "retracted"}))
        self.assertEqual(found[2]["after"]["rules_version"], "0.1-invented")
        for change in found:
            self.assertEqual(brlib.errors(change, "change"), [])
            self.assertEqual((change["release_old"], change["release_new"]), ("0.0.1-invented", "0.0.2-invented"))

    def test_a_decision_that_says_the_same_gives_no_line_when_only_its_hashes_change(self):
        self.change_a_rule()
        self.edit("build/decisions.jsonl", "decision",
                  lambda rows: [r.update(rules_version="0.1-invented", rules_sha256="2" * 64, content_sha256="3" * 64) for r in rows])
        self.assertEqual([c["subject_type"] for c in self.changes()], ["rules"])

    def test_a_decision_that_a_new_rule_changes_is_a_policy_change(self):
        self.change_a_rule()
        ident = "marker-b.ri.eu.male.general"
        def change(rows):
            row = next(r for r in rows if r["id"] == ident)
            row.update(state="insufficient_evidence", pending_state=None, selected_evidence_ids=[], selected_source_ids=[])
        self.edit("build/decisions.jsonl", "decision", change)
        found = {(c["subject_type"], c["subject_id"]): c for c in self.changes()}
        self.assertEqual(sorted(found), [("decision", ident), ("rules", "method/rules-v2.json")])
        decision = found["decision", ident]
        self.assertEqual((decision["change_type"], decision["severity"]), ("policy", "state"))
        self.assertEqual(decision["before"]["state"], "machine_candidate")
        self.assertEqual(found["rules", "method/rules-v2.json"]["severity"], "state")

    def test_a_signoff_is_a_review(self):
        ident = "marker-b.ri.eu.male.general"
        signoff = {"decision_id": ident, "content_sha256": "e" * 64, "reviewer": "Invented Reviewer R",
                   "role": "invented role", "day": "2000-01-03", "verdict": "approved", "note": None}
        self.edit("build/decisions.jsonl", "decision",
                  lambda rows: next(r for r in rows if r["id"] == ident).update(state="selected", pending_state=None, signoff=signoff))
        found = self.changes()
        self.assertEqual([(c["subject_id"], c["change_type"], c["severity"]) for c in found], [(ident, "review", "state")])

    def test_added_and_removed_records(self):
        def change(rows):
            rows[:] = [r for r in rows if r["id"] != "marker-b.survey-d-0000.pp.women-18-65"]
            rows.append({**next(r for r in rows if r["id"] == MEN), "id": "marker-b.standard-a-0000.ri.men-65-99"})
        self.edit("data/evidence/invented/marker-b.jsonl", "evidence", change)
        self.edit("build/decisions.jsonl", "decision", lambda rows: [
            r.update(candidates=[c for c in r["candidates"] if "survey-d" not in c["evidence_id"]]) for r in rows])
        found = [(c["subject_type"], c["subject_id"], c["change_type"]) for c in self.changes()]
        self.assertIn(("evidence", "marker-b.standard-a-0000.ri.men-65-99", "added"), found)
        self.assertIn(("evidence", "marker-b.survey-d-0000.pp.women-18-65", "removed"), found)
        self.assertEqual({c[2] for c in found if c[0] == "decision"}, {"new_evidence"})
        self.assertEqual(len([c for c in found if c[0] == "decision"]), 8)  # the eight scopes of marker-b

    def run_diff(self, *more):
        command = [sys.executable, str(ROOT / "scripts" / "diff.py"), str(self.old), str(self.new), "--out", str(self.new), *more]
        return subprocess.run(command, capture_output=True, text=True, check=False)

    def test_the_program_writes_both_files_and_check_sees_an_old_one(self):
        self.correct_a_bound()
        build_db.build(self.root / "data", self.new, "0.0.2-invented")
        self.assertEqual(self.run_diff("--check").returncode, 1)
        self.assertFalse((self.new / "changes.jsonl").exists())
        self.assertEqual(self.run_diff().returncode, 0)
        lines = brlib.read_jsonl(self.new / "changes.jsonl")
        self.assertEqual([(c["subject_id"], c["change_type"]) for c in lines], [(MEN, "correction")])
        text = (self.new / "changes.md").read_text(encoding="utf-8")
        self.assertIn("# Changes from release 0.0.1-invented to release 0.0.2-invented", text)
        self.assertIn(f"- **correction**, evidence `{MEN}`: `high` from \"24.0\" to \"25.0\". A reader notices: bound.", text)
        self.assertEqual(self.run_diff("--check").returncode, 0)
        (self.new / "changes.md").write_text(text + "an invented line\n", encoding="utf-8")
        self.assertEqual(self.run_diff("--check").returncode, 1)


if __name__ == "__main__":
    unittest.main()
