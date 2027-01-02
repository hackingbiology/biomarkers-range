# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Package B, FR-9, FR-10, FR-14, FR-16, O9: the migration of the old catalog and of LifeFrom.

The first part runs on invented rows ("Marker B", "Standard A", `0000-0`): each rule has a row that obeys it and a
row or a changed copy that breaks it. The second part reads the real files of the repository.
"""

import copy
import hashlib
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import brlib  # noqa: E402
import migrate  # noqa: E402

HEAD = ("row_id,source_id,lab,country,organisation_type,analyte_printed,marker_slug,marker_name,specimen,sex,age_printed,age_min_years,age_max_years,"
        "range_as_printed,low,high,unit_printed,unit_normalised,method_or_platform,interval_kind,kind_note,unit_common,low_common,high_common,"
        "conversion_factor,conversion_basis,applies_at_age_40,source_url,source_location,document_title,document_version,accessed,archive_path,archive_sha256,wayback_url")


def lab_row(row_id, slug, sex, age_printed, age_min, age_max, printed, low, high, kind="reference_interval", note=""):
    """One invented line in the shape of LifeFrom lab-reference-ranges."""
    cells = [row_id, "lab_a", "Invented Laboratory A", "Germany", "hospital laboratory", "Marker (invented)", slug, f"{slug} (invented)", "serum", sex, age_printed, age_min,
             age_max, printed, low, high, "mg/dL", "mg/dL", "", kind, note, "mg/dL", low, high, "1", "same unit", "yes", "https://example.org/lab-a.pdf", "page 1",
             "Invented handbook A", "version 0", "2000-01-01", "_raw/a.pdf", "a" * 64, ""]
    return ",".join(f'"{c}"' for c in cells)


LAB = "\n".join([HEAD,
                 lab_row("lab-a-001", "marker-b", "F", "adult", "18", "", "10 - 20", "10", "20"),
                 lab_row("lab-a-002", "marker-z", "all", "18 - 65 years", "18", "65", "≤40", "", "40"),
                 lab_row("lab-a-003", "marker-b", "M", "< 50 years", "", "49", "30", "5", "30", "target", "invented goal"),
                 lab_row("lab-a-004", "marker-b", "M", "adult", "", "", "20 - 10", "20", "10"),
                 ]) + "\n"


def imported(measure="marker-b", kind="optimal", layer="research", basis="longevity", low="1", high="2", sex="any", age=(None, None), said="Invented Study A et al. 0000",
             in_quote=True, label=None):
    return {"measure": measure, "sex": sex, "age_from": age[0], "age_to": age[1], "ancestry": "all", "unit": "mg/dL", "kind": kind, "basis": basis, "label": label, "low": low,
            "high": high, "said_by": said, "urls": ["https://example.org/a"], "quote": "invented words 1 to 2", "read_on": "2000-01-01", "note": None,
            "bounds_in_quote": in_quote, "layer": layer, "region": None, "countries": [], "url": "https://example.org/a", "through": "longevity-ranges",
            "state": "imported" if in_quote else "imported, bound derived from the quotation", "rules": [], "rules_version": "0"}


def own(ident, sex, quote, low="10", high="20", how="text"):
    return {"id": ident, "kind": "reference_interval", "source": "standard-a-0000", "sex": sex, "age_from": 18, "age_to": None, "applies_when": [], "low": low, "high": high,
            "unit": "mg/dL", "meaning": None, "quote": quote, "where": "table 1 (invented)", "note": None, "checked_on": "2000-01-02", "checked_how": "invented",
            "status": "draft", "low_included": True, "high_included": True, "measure": "marker-b",
            "evidence": {"how": how, "pattern": "Marker B (?P<low>\\d+) (?P<high>\\d+)"} if how == "text" else {"how": "image", "page": 2, "pattern": None},
            "layer": "official", "region": "EU", "countries": [], "said_by": "Invented Authority A, 2000", "url": "https://example.org/standard-a.pdf", "through": "own",
            "state": "draft", "rules": [], "rules_version": "0"}


def survey(low="1.0", high="9.0"):
    return {"measure": "marker-b", "kind": "population_percentiles", "sex": "female", "age_from": 30, "age_to": 39, "low": low, "middle": "5.0", "high": high, "unit": "mg/dL",
            "people": 100, "cycles": "0000-0001", "flags": "", "layer": "research", "region": "US", "countries": [], "said_by": "Invented survey", "url": "https://example.org/s",
            "through": "nhanes-lab-percentiles", "state": "imported", "rules": [], "rules_version": "0"}


def invented():
    """Inputs in the shape that migrate.read_inputs gives, all invented."""
    measure = {"name": "Marker B (invented)", "domain": "blood", "group": "invented", "loinc": "0000-0", "unit": "mg/dL", "comparable": "invented", "wave": 1}
    pin = {"title": "Invented Dataset", "by": "Invented Project", "home": "https://example.org/dataset", "commit": "0" * 40, "date": "2000-01-01", "path": "data/a.csv",
           "licence": "CC BY 4.0", "gives": "invented", "sha256": "0" * 64}
    rows = [
        own("marker-b-standard-a-0000-reference-interval-all", "any", "Marker B men and women 10 20"),
        own("marker-b-standard-a-0000-reference-interval-unsaid", "any", "Marker B 10 20"),
        own("marker-b-standard-a-0000-reference-interval-scan", "female", "Marker B women 10 20", how="image"),
        imported(layer="research"),
        imported(layer="official", said="Invented Guideline A (guideline) 0000", low="3", high="4"),
        imported(layer="commercial", basis="functional", said="Invented Clinic A", low="4", high="5"),
        imported(layer="laboratory", said="Invented Laboratory B", low="5", high="6"),
        imported(layer="opinion", said="Invented Person A", low="6", high="7", sex="male", age=(40, 49)),
        imported(layer="research", low="7", high="8", in_quote=False),
        imported(kind="decision_limit", layer="official", basis="guideline", said="Invented Guideline A (guideline) 0000", low=None, high="9", label="lt"),
        imported(kind="reference_interval", layer="laboratory", basis="lab-reference", said="Invented Laboratory B", low="9", high="3"),  # low above high
        imported(kind="reference_interval", layer="laboratory", basis="lab-reference", said="Invented Laboratory B", low=None, high=None),  # no bound
        survey(),
    ]
    return {
        "catalog": {"measures": {"marker-b": measure}, "rows": rows},
        "sources": {"standard-a-0000": {"title": "Invented Standard A", "body": "Invented Authority A", "region": "EU", "authority": "standard", "year": 2000,
                                        "url": "https://example.org/standard-a.pdf", "sha256": "a" * 64, "terms": "official standard, public file", "layer": "official",
                                        "countries": [], "file": "https://example.org/standard-a.pdf", "format": "pdf"}},
        "measures": {"marker-b": measure, "marker-c": {**measure, "name": "Marker C (invented)", "loinc": None, "unit": "U/L"}},
        "priorities": {"1": {"Invented group": ["marker-b"]}, "2": {}, "first_set": ["marker-b"]},
        "panels": {"panel-a": {"name": "Invented panel", "always": ["marker-b"]}},
        "stages": {"sources": {"guideline-a-0000": {"body": "Invented Society A", "region": "INT", "document": "Invented guideline A", "year": 2000,
                                                    "url": "https://example.org/guideline-a", "text": None}},
                   "rows": [{"source": "guideline-a-0000", "test": "marker-b", "step": "before disease A", "kind": "mild", "limit": "10 to below 20 (1 to 2 units)",
                             "unit": "mg/dL", "for_whom": None, "quote": "invented", "note": None},
                            {"source": "guideline-a-0000", "test": "marker-b", "step": "disease A", "kind": "disease", "limit": "20 or more", "unit": "mg/dL",
                             "for_whom": "invented people", "quote": "invented", "note": None},
                            {"source": "guideline-a-0000", "test": "marker-y", "step": "disease Y", "kind": "disease", "limit": "above 5", "unit": "mg/dL", "for_whom": None,
                             "quote": "invented", "note": None}]},
        "pins": {"longevity-ranges": pin, "nhanes-lab-percentiles": pin, "lifefrom-ri": {**pin, "sha256": hashlib.sha256(LAB.encode("utf-8")).hexdigest()}},
        "remarks": [], "rules": json.loads((ROOT / "method/rules-v2.json").read_text(encoding="utf-8")), "registry": {}, "lifefrom": LAB.encode("utf-8"),
        "sizes": {"standard-a-0000": 1234}, "unit_words": migrate.unit_words(ROOT / "scripts/units.py"), "loinc": None, "recorded": {"artifacts": {}, "measures": {}}, "hashes": [],
    }


def records(out, name=None):
    return [r for path, schema in migrate.FILES.items() if schema == "evidence" and (name is None or path.endswith(f"/{name}.jsonl")) for r in out.files[path]]


class Invented(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inp = invented()
        cls.out, cls.problems = migrate.build(cls.inp)
        cls.by_legacy = {r["legacy_id"]: r for r in records(cls.out)}

    def row(self, number):
        """The record of the catalog row with this position in the fixture."""
        return self.by_legacy[migrate.raw_hash(self.inp["catalog"]["rows"][number])]

    def test_every_old_row_has_one_fate(self):
        """O9: 13 rows of the old catalog and 4 of LifeFrom give 14 records and 3 lines, and nothing else."""
        self.assertEqual(self.problems, [])
        self.assertEqual(len(self.out.fates), 17)
        self.assertEqual(len(records(self.out)) - len(records(self.out, "stages")), 14)
        self.assertEqual(sorted(line[3] for line in self.out.lines), ["LOW_NOT_BELOW_HIGH", "LOW_NOT_BELOW_HIGH", "NO_BOUND"])
        self.assertEqual(Counter(f[0] for f in self.out.fates), {"own": 3, "longevity-ranges": 9, "nhanes-lab-percentiles": 1, "lifefrom-ri": 4})

    def test_a_lost_row_and_a_row_counted_twice_are_found(self):
        """The fixture that breaks O9: one record taken away, one written twice, one old row that nobody handled."""
        old = [f[3] for f in self.out.fates]
        self.assertEqual(migrate.account(old, self.out), [])
        path = "data/evidence/legacy/longevity-ranges.jsonl"
        lost = copy.deepcopy(self.out)
        gone = lost.files[path].pop()
        self.assertTrue(any(gone["legacy_id"] in p for p in migrate.account(old, lost)))
        twice = copy.deepcopy(self.out)
        twice.files[path].append(twice.files[path][0])
        self.assertTrue(migrate.account(old, twice))
        self.assertTrue(any("not-handled" in p for p in migrate.account([*old, "not-handled"], self.out)))

    def test_every_record_is_valid_and_unverified(self):
        for record in records(self.out):
            self.assertEqual(brlib.errors(record, "evidence"), [], record["id"])
            self.assertEqual(record["status"], "imported_unverified")
            self.assertIsNone(record["verification"])
        for path, schema in migrate.FILES.items():
            for record in self.out.files[path]:
                self.assertEqual(brlib.errors(record, schema), [], (path, record["id"]))

    def test_a_status_above_unverified_without_a_verification_is_a_problem(self):
        changed = copy.deepcopy(self.out)
        changed.files["data/evidence/legacy/own.jsonl"][0]["status"] = "machine_verified"
        self.assertTrue(any("without a verification" in p for p in migrate.check(changed)))
        self.assertFalse(any("without a verification" in p for p in migrate.check(self.out)))

    def test_sex_any_is_all_only_for_an_own_row_whose_words_say_so(self):
        found = {r["legacy_id"]: r for r in records(self.out, "own")}
        self.assertEqual(found["marker-b-standard-a-0000-reference-interval-all"]["sex"], "all")
        self.assertEqual(found["marker-b-standard-a-0000-reference-interval-unsaid"]["sex"], "not_reported")
        self.assertEqual(self.row(3)["sex"], "not_reported")  # an import says any
        self.assertEqual(self.row(7)["sex"], "male")
        self.assertEqual(self.out.words[("longevity-ranges", "sex", "any", "not_reported")], 6)

    def test_a_missing_age_is_not_reported_never_adult(self):
        self.assertEqual(self.row(3)["age"], {"state": "not_reported", "from": None, "from_included": None, "to": None, "to_included": None, "unit": None})
        self.assertEqual(self.row(7)["age"], {"state": "stated", "from": "40", "from_included": None, "to": "49", "to_included": None, "unit": "years"})
        lab = {r["stratum_id"]: r for r in records(self.out, "lifefrom-ri")}
        self.assertEqual(lab["lab-a-001"]["age"]["state"], "not_reported")  # printed `adult`; the 18 is LifeFrom's, not the laboratory's
        self.assertEqual((lab["lab-a-002"]["age"]["from"], lab["lab-a-002"]["age"]["to"]), ("18", "65"))
        self.assertEqual(lab["lab-a-003"]["age"]["state"], "not_reported")  # printed `< 50`; the 49 is not printed
        self.assertEqual(lab["lab-a-001"]["sex"], "female")
        self.assertEqual(lab["lab-a-002"]["sex"], "not_reported")  # LifeFrom says all

    def test_optimal_maps_by_the_type_of_the_source(self):
        self.assertEqual((self.row(3)["kind"], self.row(3)["reasons"]), ("outcome_association", ["BOUND_INCLUSION_UNKNOWN"]))
        self.assertEqual(self.row(4)["kind"], "therapeutic_target")
        self.assertEqual((self.row(5)["kind"], self.row(5)["stated_by"]), ("stated_optimal", {"name": "Invented Clinic A", "role": "commercial list"}))
        self.assertEqual(self.row(7)["kind"], "stated_optimal")
        self.assertEqual(self.out.sources[self.row(7)["source_id"]]["type"], "named_person")
        self.assertEqual(self.out.sources[self.row(5)["source_id"]]["voice"], "commercial")
        # a laboratory: the table cannot tell
        self.assertEqual(self.row(6)["kind"], "stated_optimal")
        self.assertIn("KIND_TO_BE_READ", self.row(6)["reasons"])
        self.assertIsNotNone(self.row(6)["stated_by"])
        self.assertNotIn("KIND_TO_BE_READ", self.row(5)["reasons"])
        for record in records(self.out):
            self.assertEqual(record["kind"] == "stated_optimal", record["stated_by"] is not None, record["id"])

    def test_a_bound_that_is_not_in_the_quotation_says_so(self):
        self.assertEqual(self.row(8)["derivation"]["type"], "read_from_quotation")
        self.assertIn("BOUND_DERIVED_FROM_QUOTATION", self.row(8)["reasons"])
        self.assertEqual(self.row(3)["derivation"]["type"], "source_assertion")
        lab = {r["stratum_id"]: r for r in records(self.out, "lifefrom-ri")}
        self.assertEqual(lab["lab-a-003"]["derivation"]["type"], "read_from_quotation")  # low 5 is not in the printed `30`
        self.assertEqual(lab["lab-a-001"]["derivation"]["type"], "source_assertion")

    def test_inclusion_of_a_bound_is_taken_only_from_a_printed_sign(self):
        lab = {r["stratum_id"]: r for r in records(self.out, "lifefrom-ri")}
        self.assertEqual((lab["lab-a-002"]["form"], lab["lab-a-002"]["high_included"], lab["lab-a-002"]["reasons"]), ("upper_only", True, []))
        self.assertEqual((lab["lab-a-001"]["low_included"], lab["lab-a-001"]["high_included"]), (None, None))
        self.assertIn("BOUND_INCLUSION_UNKNOWN", lab["lab-a-001"]["reasons"])
        self.assertEqual((self.row(9)["form"], self.row(9)["low"], self.row(9)["high_included"]), ("upper_only", None, False))
        self.assertEqual(migrate.bounds("1", None, None, None)[0]["form"], "lower_only")
        self.assertEqual(migrate.bounds(None, None, None, None), (None, "NO_BOUND"))
        self.assertEqual(migrate.bounds("2", "2", True, True), (None, "LOW_NOT_BELOW_HIGH"))
        self.assertEqual(migrate.bounds("1,5", "2", True, True), (None, "BOUND_NOT_A_NUMBER"))

    def test_lifefrom_outside_the_first_set_keeps_its_prefix(self):
        lab = {r["stratum_id"]: r for r in records(self.out, "lifefrom-ri")}
        self.assertEqual(lab["lab-a-001"]["measure_id"], "marker-b")
        self.assertEqual(lab["lab-a-002"]["measure_id"], "lifefrom-marker-z")
        measures = {m["id"]: m for m in self.out.files["data/measures.jsonl"]}
        self.assertEqual((measures["lifefrom-marker-z"]["first_set"], measures["lifefrom-marker-z"]["loinc"], measures["lifefrom-marker-z"]["priority"]), (False, [], 3))
        self.assertEqual((lab["lab-a-003"]["kind"], lab["lab-a-003"]["reasons"][0]), ("therapeutic_target", "KIND_TO_BE_READ"))  # `target` is not in the table
        self.assertEqual(lab["lab-a-001"]["legacy_id"], hashlib.sha256(LAB.splitlines()[1].encode("utf-8")).hexdigest())

    def test_a_changed_file_of_lifefrom_is_refused(self):
        changed = {**self.inp, "lifefrom": self.inp["lifefrom"].replace(b'"10"', b'"11"')}
        with self.assertRaises(migrate.Stop):
            migrate.build(changed)
        with self.assertRaises(migrate.Stop):
            migrate.build({**self.inp, "lifefrom": None})

    def test_measures(self):
        measures = {m["id"]: m for m in self.out.files["data/measures.jsonl"]}
        b, c = measures["marker-b"], measures["marker-c"]
        self.assertEqual((b["panel"], b["priority"], b["first_set"], b["ucum"]), ("panel-a", 1, True, "mg/dL"))
        self.assertEqual((b["loinc"], b["property"], b["specimen"]), ([{"code": "0000-0", "release": "unknown"}], "unknown", "unknown"))  # no LOINC release at hand
        self.assertEqual((c["panel"], c["priority"], c["first_set"], c["ucum"], c["loinc"]), (None, 3, False, None, []))
        table = ({"0000-0": ("MCnc", "Ser/Plas")}, "0.00")
        out, _ = migrate.build({**self.inp, "loinc": table})
        b = {m["id"]: m for m in out.files["data/measures.jsonl"]}["marker-b"]
        self.assertEqual((b["loinc"], b["property"], b["specimen"]), ([{"code": "0000-0", "release": "0.00"}], "mass_concentration", "Ser/Plas"))
        kept, _ = migrate.build({**self.inp, "recorded": {"artifacts": {}, "measures": {"marker-b": b}}})  # what was read once is kept
        self.assertEqual({m["id"]: m for m in kept.files["data/measures.jsonl"]}["marker-b"], b)
        self.assertEqual([migrate.ucum_of(u, self.inp["unit_words"]) for u in ("µg/dL", "nmol/L", "%", "U/L", "10^3/µL")], ["ug/dL", "nmol/L", None, None, None])
        self.assertNotIn("units", sys.modules)  # scripts/units.py can open the network: it is read as text

    def test_the_own_source_keeps_its_hash(self):
        artifacts = {a["id"]: a for a in self.out.files["data/artifacts/legacy.jsonl"]}
        artifact = artifacts["standard-a-0000@aaaaaaaaaaaa"]
        self.assertEqual((artifact["sha256"], artifact["bytes"], artifact["retrieved_on"]), ("a" * 64, 1234, "2000-01-02"))
        scanned = {r["legacy_id"]: r for r in records(self.out, "own")}["marker-b-standard-a-0000-reference-interval-scan"]
        self.assertEqual((scanned["locator"]["type"], scanned["locator"]["page"], scanned["reasons"]), ("scanned_page", 2, ["SCANNED_PAGE_ONE_READER"]))
        text = {r["legacy_id"]: r for r in records(self.out, "own")}["marker-b-standard-a-0000-reference-interval-all"]
        self.assertEqual((text["locator"]["type"], text["reasons"], text["artifact_id"]), ("pdf_text", ["LOCATOR_TO_BE_WRITTEN"], "standard-a-0000@aaaaaaaaaaaa"))
        with self.assertRaises(migrate.Stop):  # neither the file nor a recorded size
            migrate.build({**self.inp, "sizes": {}})
        kept, _ = migrate.build({**self.inp, "sizes": {}, "recorded": {"artifacts": artifacts, "measures": {}}})
        self.assertEqual({a["id"]: a for a in kept.files["data/artifacts/legacy.jsonl"]}, artifacts)

    def test_every_step_with_a_source_is_a_record_with_stage(self):
        """FR-16. The step of a test that is not a measure is named in the report, not dropped."""
        steps = {r["legacy_id"]: r for r in records(self.out, "stages")}
        rows = self.inp["stages"]["rows"]
        first, second = steps[migrate.raw_hash(rows[0])], steps[migrate.raw_hash(rows[1])]
        self.assertEqual(first["stage"], {"name": "before disease A", "stage_kind": "band_of_a_scale", "order": 1})
        self.assertEqual((first["low"], first["high"], first["low_included"], first["high_included"]), ("10", "20", None, False))
        self.assertIn("KIND_TO_BE_READ", first["reasons"])  # `mild` does not say which kind of step
        self.assertEqual(second["stage"], {"name": "disease A", "stage_kind": "disease", "order": 2})
        self.assertEqual((second["low"], second["low_included"], second["high"], second["context"][0]["words"]), ("20", True, None, "invented people"))
        self.assertEqual(self.out.steps[2], ("guideline-a-0000, marker-y, disease Y", "report: MEASURE_NOT_IN_THE_CATALOG"))
        self.assertEqual(len(self.out.steps), len(rows))
        self.assertIsNone(migrate.limit_of("about 5"))
        self.assertEqual(migrate.stage_row({**rows[0], "limit": "about 5"}, 1, self.inp["measures"]), (None, "LIMIT_WORDS_NOT_READ"))

    def test_two_runs_give_the_same_bytes(self):
        again, _ = migrate.build(invented())
        self.assertEqual(migrate.texts(self.inp, self.out), migrate.texts(self.inp, again))
        other = invented()
        other["catalog"]["rows"][3]["low"] = "1.5"
        changed, _ = migrate.build(other)
        self.assertNotEqual(migrate.texts(self.inp, self.out), migrate.texts(other, changed))


class Real(unittest.TestCase):
    """The files of the repository. They fail when a file was edited by hand or an input changed without a new run."""

    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))["rows"]
        cls.files = {path: brlib.read_jsonl(ROOT / path) for path in migrate.FILES}
        cls.rows = [r for path, schema in migrate.FILES.items() if schema == "evidence" for r in cls.files[path]]
        cls.report = (ROOT / migrate.REPORT).read_text(encoding="utf-8")
        cells = [[c.strip() for c in line.strip("|").split("|")] for line in cls.report.partition("## Rows that did not become a record")[2].partition("\n## ")[0].splitlines()
                 if line.startswith("| ") and not line.startswith("| Origin")]
        cls.left = Counter(c[1] for c in cells)

    def test_o9_the_912_rows_of_the_old_catalog(self):
        old = Counter(r["id"] if r["through"] == "own" else migrate.raw_hash(r) for r in self.catalog)
        self.assertEqual(sum(old.values()), 912)
        new = Counter(r["legacy_id"] for r in self.rows if r["through"] != "lifefrom-ri" and r["stage"] is None) + Counter({k: n for k, n in self.left.items() if k in old})
        self.assertEqual(new, old)  # each old row: exactly one record or one line of the report

    def test_o9_the_510_rows_of_lifefrom(self):
        new = Counter(r["legacy_id"] for r in self.rows if r["through"] == "lifefrom-ri")
        known = {r["id"] for r in self.catalog if r["through"] == "own"} | {migrate.raw_hash(r) for r in self.catalog}
        left = Counter({k: n for k, n in self.left.items() if k not in known})
        self.assertEqual(sum(new.values()) + sum(left.values()), 510)
        self.assertEqual(max((new + left).values()), 1)
        cached = ROOT / migrate.CACHED
        if not cached.exists():
            self.skipTest(f"{migrate.CACHED} is not cached: the count was checked, the hash of each line was not (python3 scripts/migrate.py --fetch)")
        old = Counter(legacy for legacy, _ in migrate.lifefrom_rows(cached.read_bytes()))
        self.assertEqual(new + left, old)

    def test_the_pin_of_lifefrom(self):
        pin = json.loads((ROOT / "imports/PINS.json").read_text(encoding="utf-8"))["lifefrom-ri"]
        self.assertEqual(pin["commit"], "4fda6882f47343fb9df2f34bf77a6a69262f642e")  # docs/PLAN.md, package B
        self.assertTrue(pin["sha256"].startswith("0dfda7c5") and pin["sha256"].endswith("13f2") and len(pin["sha256"]) == 64)
        self.assertTrue({"title", "by", "home", "commit", "date", "path", "sha256", "licence", "gives"} <= set(pin))  # what scripts/fetch.py reads
        cached = ROOT / migrate.CACHED
        if cached.exists():
            self.assertEqual(brlib.sha256_file(cached), pin["sha256"])
            self.assertEqual(cached.stat().st_size, pin["bytes"])

    def test_no_status_above_unverified_without_a_verification(self):
        self.assertEqual(len(self.rows), sum(len(self.files[p]) for p, s in migrate.FILES.items() if s == "evidence"))
        for row in self.rows:
            if row["status"] != "imported_unverified":
                self.assertIsNotNone(row["verification"], row["id"])
                self.assertIsNotNone(row["locator"], row["id"])

    def test_the_rows_that_sources_py_proves_and_the_scanned_page(self):
        """FR-10: they wait for a locator, they are not lost and not called verified."""
        own = {r["legacy_id"]: r for r in self.files["data/evidence/legacy/own.jsonl"]}
        old = [r for r in self.catalog if r["through"] == "own"]
        text = [r for r in old if r["evidence"]["how"] == "text"]
        self.assertEqual((len(text), len(old) - len(text)), (13, 2))
        for r in old:
            row = own[r["id"]]
            self.assertEqual((row["low"], row["high"], row["unit"]), (r["low"], r["high"], r["unit"]), r["id"])
            if r["evidence"]["how"] == "text":
                self.assertIn("LOCATOR_TO_BE_WRITTEN", row["reasons"])
                self.assertEqual(row["locator"]["pattern"], r["evidence"]["pattern"])
            else:
                self.assertEqual((row["locator"]["type"], row["reasons"]), ("scanned_page", ["SCANNED_PAGE_ONE_READER"]))

    def test_no_number_changed(self):
        """Bounds and unit of every record are the characters of its old row."""
        old = {migrate.raw_hash(r): r for r in self.catalog if r["through"] != "own"}
        for row in self.rows:
            if row["legacy_id"] in old:
                r = old[row["legacy_id"]]
                self.assertEqual((row["low"], row["high"], row["unit"], row["measure_id"]), (r["low"], r["high"], r["unit"], r["measure"]), row["id"])
        derived = sum(not r["bounds_in_quote"] for r in self.catalog if r["through"] == "longevity-ranges")
        self.assertEqual(sum(r["derivation"]["type"] == "read_from_quotation" for r in self.files["data/evidence/legacy/longevity-ranges.jsonl"]), derived)
        self.assertEqual(sum(r["state"].startswith("imported, bound derived") for r in self.catalog), 51)  # the 51 of the plan; one more is hidden by a remark

    def test_missing_stays_missing(self):
        old = {migrate.raw_hash(r): r for r in self.catalog if r["through"] != "own"}
        for row in self.rows:
            r = old.get(row["legacy_id"])
            if r is None:
                continue
            if r["age_from"] is None and r["age_to"] is None:
                self.assertEqual(row["age"]["state"], "not_reported", row["id"])
            if r["sex"] == "any":
                self.assertEqual(row["sex"], "not_reported", row["id"])
        for row in self.rows:
            if row["through"] != "own":
                self.assertNotEqual(row["sex"], "all", row["id"])
            self.assertNotEqual(row["age"]["state"], "all", row["id"])

    def test_every_step_with_a_source_is_a_record_with_stage(self):
        steps = {r["legacy_id"]: r for r in self.files["data/evidence/legacy/stages.jsonl"]}
        rows = json.loads((ROOT / "knowledge/stages.json").read_text(encoding="utf-8"))["rows"]
        self.assertTrue(rows)
        for r in rows:
            if not r.get("source"):
                continue
            record = steps.get(migrate.raw_hash(r))
            if record is None:
                self.assertIn(f"| {r['source']}, {r['test']}, {r['step']} | report: ", self.report)
            else:
                self.assertEqual(record["stage"]["name"], r["step"])

    def test_first_set_and_the_old_readers_of_priorities(self):
        data = json.loads((ROOT / "measures/priorities.json").read_text(encoding="utf-8"))
        old = json.loads((ROOT / "measures/measures.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["first_set"]), 21)  # 20 markers; Lp(a) is two measures
        self.assertEqual(len(set(data["first_set"])), 21)
        self.assertTrue(set(data["first_set"]) <= set(old))
        self.assertTrue({"lipoprotein-a", "lipoprotein-a-molar", "apob"} <= set(data["first_set"]))
        seen = []
        for level in ("1", "2"):  # what scripts/roadmap.py reads
            for names in data[level].values():
                self.assertIsInstance(names, list)
                seen += names
        self.assertEqual(len(seen), len(set(seen)))
        self.assertTrue(set(seen) <= set(old))
        self.assertEqual(sum(n in data["first_set"] for n in seen), 20)  # 13 of priority 1 and 7 of priority 2; the molar Lp(a) has priority 3
        marked = {m["id"] for m in self.files["data/measures.jsonl"] if m["first_set"]}
        self.assertEqual(marked, set(data["first_set"]))
        twins = {m["id"]: m["never_convert_to"] for m in self.files["data/measures.jsonl"] if m["never_convert_to"]}
        self.assertEqual(twins, {"lipoprotein-a": ["lipoprotein-a-molar"], "lipoprotein-a-molar": ["lipoprotein-a"]})

    def test_the_files_are_the_ones_the_program_writes(self):
        """`migrate.py --check`, when LifeFrom is cached."""
        if not (ROOT / migrate.CACHED).exists():
            self.skipTest(f"{migrate.CACHED} is not cached (python3 scripts/migrate.py --fetch)")
        inp = migrate.read_inputs(ROOT)
        out, problems = migrate.build(inp)
        self.assertEqual(problems, [])
        for path, text in migrate.texts(inp, out).items():
            self.assertEqual((ROOT / path).read_text(encoding="utf-8"), text, path)


if __name__ == "__main__":
    unittest.main()
