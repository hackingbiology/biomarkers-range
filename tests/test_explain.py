# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""FR-8: explain.py answers one exact question from the release only."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import explain  # noqa: E402

RELEASE = ROOT / "tests" / "fixtures" / "core" / "release"
RI = "reference_interval"


def text(measure, kind, region, sex, years=None, release=RELEASE):
    lines, code = explain.explain(release, measure, kind, region, sex, "general", years)
    return "\n".join(lines), code


def part(whole, start, end):
    """The text from one heading to the next."""
    return whole[whole.index(start):whole.index(end)]


class Explain(unittest.TestCase):
    def test_a_candidate_shows_state_set_source_place_gates_and_review(self):
        out, code = text("marker-b", RI, "EU", "male")
        self.assertEqual(code, 0)
        self.assertIn("Release 0.0.0-invented, rules 0.0-invented.", out)
        self.assertIn("Not medical advice.", out)
        self.assertIn("State: machine_candidate (becomes selected when a person signs the method)", out)
        self.assertIn("Reasons: ONLY_ELIGIBLE_CLUSTER, REVIEW_MISSING", out)
        self.assertIn("Caveats: AGE_GAP_ABOVE_65", out)
        self.assertIn("the document uses it for: reference", out)
        self.assertIn("Review: found and checked by a program in the original document. People review the method, not each value. "
                      "This version of the method is not signed by a person yet.", out)
        chosen = part(out, "Chosen set: 1", "Alternatives")
        self.assertIn("marker-b.standard-a-0000.ri.men-18-65, revision 1: from 12.0 (included), to 24.0 (included), mg/dL", chosen)
        self.assertIn("age from 18 (included) to 65 (not included) years", chosen)
        self.assertIn("Invented Standard A: reference intervals of Marker B [standard-a-0000], national_standard, voice official", chosen)
        self.assertIn('page 3, Table 1 (invented), row "Marker B, men-18-65", column "reference interval"', chosen)
        self.assertIn("SHA-256 " + "a" * 64, chosen)
        self.assertIn("gates: KIND pass, IDENTITY pass, PROVENANCE pass, CURRENT pass, SCOPE pass, TRANSFER pass, PARTITION pass", chosen)
        self.assertNotIn("standard-c-0000", chosen)

    def test_every_other_candidate_has_its_reason_codes(self):
        out, _ = text("marker-b", RI, "EU", "male")
        others = part(out, "Other candidates, not used: 7", "Runs of published methods")
        for ident, reasons in (("marker-b.standard-c-0000.ri.men-18-65", "REGION_NOT_COVERED"),
                               ("marker-b.standard-a-0000.ri.women-18-65, revision 2", "SEX_OTHER"),
                               ("marker-b.survey-d-0000.pp.women-18-65", "KIND_OTHER"),
                               ("marker-b.list-f-0000.so.all", "KIND_OTHER, SOURCE_NOT_ACCOUNTABLE")):
            with self.subTest(ident):
                block = others[others.index(ident):]
                self.assertIn(f"reasons: {reasons}\n", block[:block.index("gates:")])
        self.assertNotIn("revision 1: from 10.0 (included), to 21.0", out)  # the superseded revision is not a candidate

    def test_a_conflict_shows_the_alternatives_and_the_run(self):
        out, _ = text("marker-b", RI, "EU", "female")
        self.assertIn("State: conflict", out)
        self.assertIn("Chosen set: 0 (none)", out)
        alternatives = part(out, "Alternatives, shown side by side: 2", "Other candidates")
        self.assertIn("to 20.0 (included)", alternatives)
        self.assertIn("to 22.0 (included)", alternatives)
        self.assertIn("run.method-m-0000.marker-b.standard-a-vs-standard-h.women: method method-m-0000, "
                      "status not_applicable, reasons ASSUMPTION_NOT_VERIFIED", out)

    def test_not_enough_evidence_and_not_applicable_are_states_with_reasons(self):
        out, _ = text("marker-b", RI, "US", "female")
        self.assertIn("State: insufficient_evidence\nReasons: NO_ELIGIBLE_EVIDENCE", out)
        self.assertIn("Chosen set: 0 (none)", out)
        out, _ = text("marker-c", RI, "EU", "female")
        self.assertIn("State: not_applicable\nReasons: KIND_WITHOUT_MEANING", out)

    def test_a_missing_bound_is_said_and_never_a_zero(self):
        out, _ = text("marker-c", "decision_limit", "WORLD", "male")
        self.assertIn('no lower bound stated, to 5.0 (not included), mmol/L; step "Invented step 1"', out)
        self.assertIn("for: sex all; age all;", out)

    def test_a_question_without_a_decision_is_not_evaluated(self):
        out, code = text("marker-c", RI, "CN", "male")
        self.assertEqual(code, 0)
        self.assertIn("State: not_evaluated.", out)

    def test_a_side_by_side_kind_shows_who_states_each_row_and_chooses_nothing(self):
        out, _ = text("marker-b", "stated_optimal", "EU", "female")
        self.assertIn("No decision is made for this kind.", out)
        self.assertNotIn("State:", out)
        self.assertIn("stated by Invented Person E (invented author)", out)
        self.assertIn("voice commercial; stated by Invented Company F", out)
        self.assertIn("from 15 (inclusion not stated), no upper bound stated, mg/dL", out)

    def test_an_age_is_compared_with_each_row_of_the_chosen_set(self):
        for years, answer in (("18", "holds"), ("64.9", "holds"), ("65", "does not hold"), ("17", "does not hold")):
            with self.subTest(years):
                out, _ = text("marker-b", RI, "EU", "male", Decimal(years))
                self.assertIn(f"age {years} years: this row {answer} that age", out)
        out, _ = text("marker-c", "decision_limit", "WORLD", "male", Decimal("70"))
        self.assertIn("age 70 years: this row holds that age", out)

    def test_an_unknown_measure_exits_1(self):
        out, code = text("marker-z", RI, "EU", "male")
        self.assertEqual((out, code), ("marker-z is not a measure of release 0.0.0-invented.", 1))

    def test_the_release_folder_alone_is_enough(self):
        with tempfile.TemporaryDirectory() as folder:
            alone = Path(folder) / "release"
            shutil.copytree(RELEASE, alone)
            command = [sys.executable, str(ROOT / "scripts" / "explain.py"), "marker-b", "--kind", RI, "--region", "EU",
                       "--sex", "male", "--age", "30", "--release", str(alone)]
            done = subprocess.run(command, capture_output=True, text=True, check=False, cwd=folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout, text("marker-b", RI, "EU", "male", Decimal("30"))[0] + "\n")
            (alone / "reference.sqlite").unlink()
            self.assertNotEqual(subprocess.run(command, capture_output=True, check=False, cwd=folder).returncode, 0)


if __name__ == "__main__":
    unittest.main()
