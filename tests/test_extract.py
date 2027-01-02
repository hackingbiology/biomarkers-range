# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Package C: a number is read at its place, or the row is refused. Every file here is invented."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import brlib  # noqa: E402
import extract  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "extract"
DAY = "2000-01-02"
ADULT = {"state": "stated", "from": "18", "from_included": True, "to": "64", "to_included": True, "unit": "years"}


def make_pdf(lines, target):
    """A one-page PDF in Courier, so that ``pdftotext -layout`` gives the columns back."""
    def esc(text):
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    stream = ("BT /F1 10 Tf 12 TL 40 760 Td " + " ".join(f"({esc(line)}) Tj T*" for line in lines) + " ET").encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += str(number).encode() + b" 0 obj\n" + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n" + str(xref).encode() + b"\n%%EOF\n"
    Path(target).write_bytes(out)


def locator(kind, row, pattern=None, column=None, table=None, page=None):
    return {"type": kind, "page": page, "table": table, "row": row, "column": column, "pattern": pattern}


def source(sid, quote=False):
    return {"id": sid, "title": f"Invented {sid}", "issuer": "Invented Authority", "type": "national_standard", "voice": "official",
            "url": "https://example.org/invented", "doi": None, "pmid": None, "published": "2000", "status": "in_force",
            "superseded_by": None, "issuer_region": "EU", "countries_of_collection": [], "jurisdiction": [],
            "independence_cluster": sid, "relations": [],
            "rights": {"licence": "unknown", "redistribution": "facts_and_locator", "quote_allowed": quote, "terms_url": None,
                       "checked_on": "2000-01-01"}, "disclosures": None, "registry_id": None}


class Case(unittest.TestCase):
    """A folder with data/ and a cache, and the invented files in the cache."""

    def setUp(self):
        extract._cache.clear()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.paths = extract.Paths(self.root / "data", self.root / "cache")
        (self.root / "data" / "extraction").mkdir(parents=True)
        self.paths.cache.mkdir()
        brlib.write_jsonl(self.root / "data" / "measures.jsonl", [{"id": "marker-b"}, {"id": "marker-c"}])
        self.said = []
        self.pdf = self.paths.cache / "standard-c-0000.pdf"
        make_pdf((FIXTURES / "standard-c.txt").read_text(encoding="utf-8").split("\n"), self.pdf)
        for name, cached in (("study-d.xml", "study-d-0000.xml"), ("page-e.html", "page-e-0000.html"),
                             ("values-f.csv", "values-f-0000.csv"), ("values-g.json", "values-g-0000.json")):
            shutil.copy(FIXTURES / name, self.paths.cache / cached)

    def say(self, line):
        self.said.append(line)

    def file(self, sid, fmt, rows, **more):
        """Write an extraction file, record its artifact from the cache, pin it."""
        ex = {"source_id": sid, "artifact_id": None, "source": source(sid, more.pop("quote_allowed", False)),
              "artifact": {"url": "https://example.org/invented", "format": fmt, "stable": more.pop("stable", True)},
              "rows": rows, **more}
        path = self.paths.extraction(sid)
        path.write_text(json.dumps(ex, ensure_ascii=False), encoding="utf-8")
        extract.fetch(self.paths, sid, DAY, use_cache=True, say=self.say)
        ex["artifact_id"] = brlib.read_jsonl(self.paths.own("artifacts", sid))[0]["id"]
        path.write_text(json.dumps(ex, ensure_ascii=False), encoding="utf-8")
        return ex

    def row(self, rid, loc, **more):
        return {"id": rid, "measure_id": "marker-b", "kind": "reference_interval", "kind_source_label": "reference interval",
                "purpose": "reference", "use_notes": [],
                "unit": "mg/dL", "sex": "female", "age": ADULT, "low_included": True, "high_included": True, "locator": loc, **more}

    def evidence(self, sid):
        return brlib.read_jsonl(self.paths.own("evidence", sid))

    def refused(self, path, fmt, loc, words):
        with self.assertRaises(extract.Refused) as caught:
            extract.locate(path, fmt, loc)
        self.assertIn(words, str(caught.exception))


class AgeAsPrinted(unittest.TestCase):
    """DECISIONS D-30: an age printed as a word is stored as that word, read in the file."""

    def test_a_printed_word_becomes_its_state_and_never_a_number(self):
        for printed, state in (("Adult", "adults"), ("adults", "adults"), ("children", "children"), ("older  persons", "older_persons")):
            self.assertEqual(extract.expand_age({"printed": printed}, {}),
                             {"state": state, "from": None, "from_included": None, "to": None, "to_included": None, "unit": None})

    def test_another_word_is_refused(self):
        with self.assertRaises(extract.Refused):
            extract.expand_age({"printed": "patients"}, {})

    def test_the_word_cannot_be_typed_as_a_short_name(self):
        with self.assertRaises(extract.Refused):
            extract.expand_age("adults", {})
        self.assertEqual(extract.expand_age("not_reported", {})["state"], "not_reported")


class PdfCell(Case):
    WOMEN = r"women 18-64\s+(?P<low>[0-9.]+) - (?P<high>[0-9.]+)"

    def test_reads_the_cell_under_its_column(self):
        groups, _ = extract.locate(self.pdf, "pdf", locator("pdf_cell", "women 18-64", self.WOMEN, "Reference interval", page=1))
        self.assertEqual((groups["low"], groups["high"]), ("10.0", "20.0"))

    def test_the_same_numbers_in_the_next_cell_are_refused(self):
        # the row of the men holds 10.0 - 20.0 too, one cell to the right, under "Survey range"
        wrong = r"\bmen 18-64\s+[0-9.]+ - [0-9.]+\s+(?P<low>[0-9.]+) - (?P<high>[0-9.]+)"
        self.refused(self.pdf, "pdf", locator("pdf_cell", "men 18-64", wrong, "Reference interval", page=1), "stand under 'Survey range'")
        groups, _ = extract.locate(self.pdf, "pdf", locator("pdf_cell", "men 18-64", wrong, "Survey range", page=1))
        self.assertEqual((groups["low"], groups["high"]), ("10.0", "20.0"))

    def test_a_pattern_on_the_numbers_alone_is_refused(self):
        numbers = r"(?P<low>[0-9.]+) - (?P<high>[0-9.]+)"
        self.refused(self.pdf, "pdf", locator("pdf_cell", "women 18-64", numbers, "Reference interval", page=1), "no word of the row header")

    def test_two_places_are_refused(self):
        twice = r"(?:women|men) 18-64\s+(?P<low>[0-9.]+) - (?P<high>[0-9.]+)"
        self.refused(self.pdf, "pdf", locator("pdf_cell", "women 18-64", twice, "Reference interval", page=1), "finds 2 places")

    def test_a_typed_number_is_refused(self):
        typed = r"women 18-64\s+(?P<low>10\.0) - (?P<high>20\.0)"
        self.refused(self.pdf, "pdf", locator("pdf_cell", "women 18-64", typed, "Reference interval", page=1), "typed text")

    def test_a_missing_column_header_is_refused(self):
        self.refused(self.pdf, "pdf", locator("pdf_cell", "women 18-64", self.WOMEN, "Optimal range", page=1), "is not above the numbers")

    def test_a_page_that_does_not_exist_is_refused(self):
        self.refused(self.pdf, "pdf", locator("pdf_cell", "women 18-64", self.WOMEN, "Reference interval", page=7), "page 7 does not exist")

    def test_text_needs_a_word_of_the_column_when_one_is_named(self):
        loc = locator("pdf_text", "women 18-64", self.WOMEN, "Reference interval", page=1)
        self.refused(self.pdf, "pdf", loc, "no word of the column header")
        loc["pattern"] = r"Reference interval\s+Survey range\s+" + self.WOMEN.replace(r"\s+", " ")
        self.assertEqual(extract.locate(self.pdf, "pdf", loc)[0]["high"], "20.0")


class XmlCell(Case):
    XML = "study-d-0000.xml"

    def cell(self, row, column="low=Limits / LL; high=Limits / UL"):
        return locator("xml_cell", row, None, column, "t1")

    def test_reads_a_row_under_a_cell_that_spans(self):
        groups, _ = extract.locate(self.paths.cache / self.XML, "xml", self.cell("Analyte=Marker B (mg/dL); Sex=M"))
        self.assertEqual(groups, {"low": "12.0", "high": "15.0"})

    def test_a_pattern_for_one_cell_may_begin_with_the_column_header(self):
        loc = locator("xml_cell", "Analyte=Marker B (mg/dL); Sex=M", r"Limits / UL: (?P<high>[0-9.]+)", "Limits / UL", "t1")
        self.assertEqual(extract.locate(self.paths.cache / self.XML, "xml", loc)[0], {"high": "15.0"})
        loc["pattern"] = r"Limits / LL: (?P<high>[0-9.]+)"
        self.refused(self.paths.cache / self.XML, "xml", loc, "does not match the pattern")

    def test_a_number_broken_by_the_text_layer_is_joined_only_when_asked(self):
        path = self.paths.cache / "broken-h-0000.html"
        path.write_text("<p>Invented: the limits are the 2. 5 and the 97. 5 percentiles of Marker B.</p>", encoding="utf-8")
        spec = {"locator": locator("html_text", "the limits are percentiles", r"limits are the (?P<value>[0-9]+\. [0-9]+) and the"), "as": "fraction_of_100"}
        with self.assertRaises(extract.Refused) as caught:
            extract.fact(path, "html", spec)
        self.assertIn("'2. 5' is not a number", str(caught.exception))
        self.assertEqual(extract.fact(path, "html", {**spec, "join": True}), "0.025")

    def test_a_key_that_finds_two_rows_is_refused(self):
        self.refused(self.paths.cache / self.XML, "xml", self.cell("Analyte=Marker D (mg/dL); Sex=F"), "finds 2 rows")

    def test_an_unknown_column_is_refused(self):
        self.refused(self.paths.cache / self.XML, "xml", self.cell("Analyte=Marker B (mg/dL); Sex=M", "low=LL; high=UL"), "column 'LL' found 0 times")

    def test_a_truncated_file_is_refused(self):
        whole = (self.paths.cache / self.XML).read_bytes()
        (self.paths.cache / self.XML).write_bytes(whole[: len(whole) // 2])
        self.refused(self.paths.cache / self.XML, "xml", self.cell("Analyte=Marker B (mg/dL); Sex=M"), "not complete XML")

    def test_a_missing_lower_limit_is_never_zero(self):
        key = "Analyte=Marker C (mmol/L); Sex=F"
        self.file("study-d-0000", "xml", [
            self.row("marker-c.study-d-0000.ri.dash", self.cell(key), measure_id="marker-c", unit="mmol/L"),
            self.row("marker-c.study-d-0000.ri.upper", self.cell(key, "high=Limits / UL"), measure_id="marker-c", unit="mmol/L")])
        extract.read(self.paths, "study-d-0000", DAY, say=self.say)
        rows = self.evidence("study-d-0000")
        self.assertEqual([r["id"] for r in rows], ["marker-c.study-d-0000.ri.upper"])
        self.assertEqual((rows[0]["low"], rows[0]["low_included"], rows[0]["high"], rows[0]["form"]), (None, None, "6.0", "upper_only"))
        self.assertTrue(any("ri.dash" in line and "'–', not a number" in line for line in self.said), self.said)

    def test_the_unit_is_read_in_the_row_when_a_table_mixes_units(self):
        unit_from = {"column": "Analyte", "pattern": r"\((?P<unit>[^)]+)\)$"}
        self.file("study-d-0000", "xml", [
            self.row("marker-c.study-d-0000.ri.wrong-unit", self.cell("Analyte=Marker C (mmol/L); Sex=F", "high=Limits / UL"),
                     measure_id="marker-c", unit="mg/dL", unit_from=unit_from),
            {k: v for k, v in self.row("marker-b.study-d-0000.ri.f", self.cell("Analyte=Marker B (mg/dL); Sex=F"), unit_from=unit_from).items() if k != "unit"}])
        extract.read(self.paths, "study-d-0000", DAY, say=self.say)
        rows = self.evidence("study-d-0000")
        self.assertEqual([(r["id"], r["unit"]) for r in rows], [("marker-b.study-d-0000.ri.f", "mg/dL")])
        self.assertTrue(any("unit at the locator is 'mmol/L', the row says 'mg/dL'" in line for line in self.said), self.said)

    def test_swapped_limits_are_refused(self):
        self.file("study-d-0000", "xml", [self.row("marker-b.study-d-0000.ri.swapped", self.cell("Analyte=Marker E (mg/dL); Sex=F"))])
        self.assertEqual(extract.read(self.paths, "study-d-0000", DAY, say=self.say), 1)
        self.assertEqual(self.evidence("study-d-0000"), [])
        self.assertTrue(any("low 9.0 is above high 3.0" in line for line in self.said), self.said)

    def test_facts_of_a_cohort_come_from_the_file(self):
        words = locator("html_text", "invented adults were sampled", r"A total of (?P<value>[0-9,]+) invented adults aged")
        cohort = {"id": "study-d-0000:people", "source_id": "study-d-0000", "label": "Invented people", "countries": [], "recruitment_years": None,
                  "sampling": "direct", "health_definition": "not_reported", "exclusions": "not_reported",
                  "n_total": {"locator": words, "as": "integer"}, "n_unit": "people", "fasting": "not_reported", "specimen": "serum",
                  "assay": {"method": None, "platform": None, "traceable_to": None}, "population_descriptors": [],
                  "strata": [{"id": "women", "sex": "female", "age": "adult",
                              "n": {"locator": locator("xml_cell", "Analyte=Marker B (mg/dL); Sex=F", None, "value=N", "t1"), "as": "integer"}}]}
        quantile = {"locator": locator("html_text", "limits set as percentiles", r"limits were set as the (?P<value>[0-9.]+)th and"), "as": "fraction_of_100"}
        row = {k: v for k, v in self.row("marker-b.study-d-0000.ri.women", self.cell("Analyte=Marker B (mg/dL); Sex=F"), cohort_id="study-d-0000:people",
                                         stratum_id="women", quantile_low=quantile).items() if k not in ("sex", "age")}
        self.file("study-d-0000", "xml", [row], cohorts=[cohort], ages={"adult": ADULT})
        self.assertEqual(extract.read(self.paths, "study-d-0000", DAY, say=self.say), 0, self.said)
        made = brlib.read_jsonl(self.paths.own("cohorts", "study-d-0000"))[0]
        self.assertEqual((made["n_total"], made["strata"][0]["n"], made["strata"][0]["age"]), (1234, 1034, ADULT))
        got = self.evidence("study-d-0000")[0]
        self.assertEqual((got["sex"], got["age"], got["quantile_low"], got["verification"]["method"]), ("female", ADULT, "0.025", "cell"))


class Signs(Case):
    HTML = "page-e-0000.html"

    def text(self, row, pattern, column="Marker B"):
        return locator("html_text", row, pattern, column)

    def read(self, rows):
        self.file("page-e-0000", "html", rows, stable=False)
        extract.read(self.paths, "page-e-0000", DAY, say=self.say)
        return {r["id"]: r for r in self.evidence("page-e-0000")}

    def test_greater_than_is_not_greater_or_equal(self):
        strict = self.text("Marker C is named high", r"Marker C is named high when it is (?P<low_sign>>) (?P<low>[0-9.]+) units", None)
        equal = self.text("Marker D is named high", r"Marker D is named high when it is (?P<low_sign>≥) (?P<low>[0-9.]+) units", None)
        base = {"measure_id": "marker-c", "unit": "units", "low_included": None, "high_included": None}
        got = self.read([self.row("marker-c.page-e-0000.dl.strict", strict, **base), self.row("marker-c.page-e-0000.dl.equal", equal, **base),
                         self.row("marker-c.page-e-0000.dl.claims-equal", strict, **{**base, "low_included": True})])
        self.assertEqual(got["marker-c.page-e-0000.dl.strict"]["low_included"], False)
        self.assertEqual(got["marker-c.page-e-0000.dl.equal"]["low_included"], True)
        self.assertNotIn("marker-c.page-e-0000.dl.claims-equal", got)
        self.assertTrue(any("the sign at the locator is '>', and the row says low_included true" in line for line in self.said), self.said)

    def test_words_are_signs_too(self):
        head = r"Result Marker B Normal "
        got = self.read([
            self.row("marker-b.page-e-0000.dl.normal", self.text("Normal", head + r"(?P<high_sign>less than) (?P<high>[0-9.]+) (?P<unit>units) Middle"),
                     unit=None, low_included=None, high_included=None),
            self.row("marker-b.page-e-0000.dl.high", self.text("High", head + r".{0,80}? High (?P<low>[0-9.]+) units (?P<low_sign>or higher)"),
                     unit="units", low_included=None, high_included=None)])
        normal, high = got["marker-b.page-e-0000.dl.normal"], got["marker-b.page-e-0000.dl.high"]
        self.assertEqual((normal["low"], normal["high"], normal["high_included"], normal["form"], normal["unit"]), (None, "5.0", False, "upper_only", "units"))
        self.assertEqual((high["low"], high["low_included"], high["high"], high["form"]), ("7.0", True, None, "lower_only"))

    def test_a_one_sided_value_without_its_sign_is_refused(self):
        bare = self.text("Normal", r"Result Marker B Normal less than (?P<high>[0-9.]+) units")
        self.assertEqual(self.read([self.row("marker-b.page-e-0000.dl.bare", bare, unit="units")]), {})
        self.assertTrue(any("needs its sign in the pattern" in line for line in self.said), self.said)

    def test_a_sign_the_program_does_not_know_needs_a_map(self):
        odd = self.text("Middle", r"Result Marker B .{0,60}? Middle [0-9.]+ units (?P<high_sign>to) (?P<high>[0-9.]+) units")
        got = self.read([self.row("marker-b.page-e-0000.dl.odd", odd, unit="units", high_included=None),
                         self.row("marker-b.page-e-0000.dl.mapped", odd, unit="units", high_included=None, sign_map={"to": "≤"})])
        self.assertEqual(list(got), ["marker-b.page-e-0000.dl.mapped"])
        self.assertEqual(got["marker-b.page-e-0000.dl.mapped"]["high_included"], True)

    def test_a_script_of_the_page_is_not_its_text(self):
        hidden = self.text("Marker B normal", r"Marker B normal less than (?P<high_sign><)?(?P<high>[0-9.]+) units")
        self.refused(self.paths.cache / self.HTML, "html", hidden, "nothing found")

    def test_an_unknown_inclusion_is_said(self):
        middle = self.text("Middle", r"Result Marker B .{0,60}? Middle (?P<low>[0-9.]+) units to (?P<high>[0-9.]+) units")
        got = self.read([self.row("marker-b.page-e-0000.dl.middle", middle, unit="units", low_included=None, high_included=None)])
        self.assertEqual(got["marker-b.page-e-0000.dl.middle"]["reasons"], ["BOUND_INCLUSION_UNKNOWN"])


class OtherFiles(Case):
    def test_csv_row(self):
        loc = locator("csv_row", "Analyte=Marker B (mg/dL); Sex=M", None, "low=LL; high=UL")
        self.assertEqual(extract.locate(self.paths.cache / "values-f-0000.csv", "csv", loc)[0], {"low": "12.0", "high": "15.0"})
        loc["row"] = "Analyte=Marker B (mg/dL)"
        self.refused(self.paths.cache / "values-f-0000.csv", "csv", loc, "finds 2 rows")

    def test_json_path_keeps_the_number_as_printed(self):
        loc = locator("json_path", "$.markers[sex=F]", None, "low=p2_5; high=p97_5")
        self.assertEqual(extract.locate(self.paths.cache / "values-g-0000.json", "json", loc)[0], {"low": "10.0", "high": "20.0"})
        loc["row"] = "$.markers[id=marker-b]"
        self.refused(self.paths.cache / "values-g-0000.json", "json", loc, "finds 2 items")

    def test_a_scanned_page_is_not_read(self):
        self.refused(self.pdf, "pdf_scanned", locator("scanned_page", "Marker B", page=1), "two readers")

    def test_robots(self):
        rules = "User-agent: *\nDisallow: /private/\n"
        self.assertFalse(extract.allowed_by_robots("https://example.org/private/a.pdf", rules))
        self.assertTrue(extract.allowed_by_robots("https://example.org/open/a.pdf", rules))


class Files(Case):
    WOMEN = locator("pdf_cell", "women 18-64", PdfCell.WOMEN, "Reference interval", "Table 1 (invented)", 1)
    RID = "marker-b.standard-c-0000.ri.women-18-64"

    def build(self, **more):
        search = {"measure_id": "marker-b", "region": "EU", "kind": "reference_interval", "result": "found",
                  "searched": [{"where": "invented site", "words": "Marker B", "day": "2000-01-01"}]}
        self.file("standard-c-0000", "pdf", [self.row(self.RID, self.WOMEN, quote=True)], searches=[search], **more)
        bad = extract.read(self.paths, "standard-c-0000", DAY, say=self.say)
        brlib.write_jsonl(self.paths.data / "searches.jsonl", extract.searches(self.paths), "search")
        return bad

    def check(self):
        self.said.clear()
        return extract.check_all(self.paths, None, True, say=self.say)

    def test_read_writes_a_proved_row_and_check_finds_it_again(self):
        self.assertEqual(self.build(), 0, self.said)
        row = self.evidence("standard-c-0000")[0]
        artifact = brlib.read_jsonl(self.paths.own("artifacts", "standard-c-0000"))[0]
        self.assertEqual((row["low"], row["high"], row["status"], row["revision"], row["quote"]), ("10.0", "20.0", "machine_verified", 1, None))
        self.assertEqual(row["verification"], {"method": "cell", "tool": "scripts/extract.py", "artifact_sha256": artifact["sha256"], "checked_on": DAY})
        self.assertEqual(artifact["id"], f"standard-c-0000@{brlib.sha256_file(self.pdf)[:12]}")
        self.assertEqual(brlib.read_jsonl(self.paths.data / "searches.jsonl")[0]["id"], "marker-b.ri.eu")
        self.assertEqual(self.check(), 0, self.said)

    def test_check_fails_on_a_number_that_the_file_does_not_give(self):
        self.build()
        rows = self.evidence("standard-c-0000")
        rows[0]["high"] = "21.0"
        brlib.write_jsonl(self.paths.own("evidence", "standard-c-0000"), rows, "evidence")
        self.assertEqual(self.check(), 1)
        self.assertTrue(any(self.RID in line and "does not give the stored row" in line for line in self.said), self.said)

    def test_check_fails_on_a_changed_file(self):
        self.build()
        self.pdf.write_bytes(self.pdf.read_bytes() + b"\n% one more line\n")
        extract._cache.clear()
        self.assertEqual(self.check(), 1)
        self.assertTrue(any("ARTIFACT CHANGED" in line for line in self.said), self.said)

    def test_check_fails_when_the_file_is_not_in_the_cache(self):
        self.build()
        self.pdf.unlink()
        self.assertEqual(self.check(), 1)
        self.assertTrue(any("nothing could be proved" in line for line in self.said), self.said)

    def test_check_fails_on_a_search_that_says_found_without_a_row(self):
        self.build()
        brlib.write_jsonl(self.paths.own("evidence", "standard-c-0000"), [], "evidence")
        self.assertEqual(self.check(), 1)
        self.assertTrue(any("search marker-b.ri.eu says found" in line for line in self.said), self.said)

    def test_a_quotation_only_when_the_rights_allow_it(self):
        self.build(quote_allowed=True)
        self.assertEqual(self.evidence("standard-c-0000")[0]["quote"], "women 18-64 10.0 - 20.0")

    def test_a_stored_row_is_not_changed_without_a_word(self):
        self.build()
        ex = json.loads(self.paths.extraction("standard-c-0000").read_text(encoding="utf-8"))
        ex["rows"][0]["sex"] = "all"
        self.paths.extraction("standard-c-0000").write_text(json.dumps(ex), encoding="utf-8")
        self.assertEqual(extract.read(self.paths, "standard-c-0000", "2000-01-03", say=self.say), 1)
        self.assertEqual([(r["revision"], r["sex"]) for r in self.evidence("standard-c-0000")], [(1, "female")])
        self.assertEqual(extract.read(self.paths, "standard-c-0000", "2000-01-03", mode="revise", say=self.say), 0)
        self.assertEqual([(r["revision"], r["supersedes"], r["sex"], r["status"]) for r in self.evidence("standard-c-0000")],
                         [(1, None, "female", "superseded"), (2, 1, "all", "machine_verified")])

    def test_a_row_that_is_refused_later_stays_stored_and_keeps_its_revision(self):
        self.build()
        ex = json.loads(self.paths.extraction("standard-c-0000").read_text(encoding="utf-8"))
        ex["rows"][0]["locator"]["column"] = "Survey range"  # now the wrong column: the row is refused
        self.paths.extraction("standard-c-0000").write_text(json.dumps(ex), encoding="utf-8")
        self.assertEqual(extract.read(self.paths, "standard-c-0000", "2000-01-03", mode="revise", say=self.say), 1)
        self.assertEqual([(r["id"], r["revision"], r["status"]) for r in self.evidence("standard-c-0000")], [(self.RID, 1, "machine_verified")])
        self.assertEqual(self.check(), 1)

    def test_an_old_revision_from_before_the_notes_says_that_nothing_was_read(self):
        self.build()
        rows = self.evidence("standard-c-0000")
        for key in ("purpose", "use_notes"):
            del rows[0][key]
        brlib.write_jsonl(self.paths.own("evidence", "standard-c-0000"), rows)
        self.assertEqual(extract.read(self.paths, "standard-c-0000", "2000-01-03", mode="revise", say=self.say), 0)
        old, new = self.evidence("standard-c-0000")
        self.assertEqual((old["revision"], old["status"], old["purpose"], old["use_notes"]), (1, "superseded", None, []))
        self.assertEqual((new["revision"], new["supersedes"], new["purpose"]), (2, 1, "reference"))
        self.assertEqual(brlib.errors(old, "evidence"), [])

    def test_reading_again_keeps_the_day(self):
        self.build()
        extract.read(self.paths, "standard-c-0000", "2000-02-02", say=self.say)
        self.assertEqual(self.evidence("standard-c-0000")[0]["verification"]["checked_on"], DAY)

    def test_a_new_file_at_the_address_changes_nothing_by_itself(self):
        self.build()
        before = self.paths.own("artifacts", "standard-c-0000").read_bytes()
        self.pdf.write_bytes(self.pdf.read_bytes() + b"\n% changed\n")
        self.assertEqual(extract.fetch(self.paths, "standard-c-0000", DAY, use_cache=True, say=self.say), 1)
        self.assertEqual(self.paths.own("artifacts", "standard-c-0000").read_bytes(), before)
        self.assertTrue(any("FILE CHANGED" in line for line in self.said), self.said)

    def test_a_row_of_the_migration_gets_a_new_revision(self):
        old = {**self.row(self.RID, None), "id": "marker-b.standard-c-0000.ri.old-name", "revision": 1, "supersedes": None, "source_id": "standard-c-0000",
               "artifact_id": None, "cohort_id": None, "stratum_id": None, "through": "own", "legacy_id": "marker-b-old-row", "quote": None,
               "form": "two_sided", "low": "10.0", "high": "20.0", "quantile_low": None, "quantile_high": None, "low_ci": None, "high_ci": None,
               "context": [], "stage": None, "stated_by": None, "endpoint": None, "purpose": None,
               "derivation": {"type": "source_assertion", "parents": [], "factor": None, "factor_source": None},
               "status": "imported_unverified", "verification": None, "ai_review": None, "human_review": None, "reasons": ["LOCATOR_TO_BE_WRITTEN"]}
        brlib.write_jsonl(self.paths.data / "evidence" / "legacy" / "own.jsonl", [old], "evidence")
        self.file("standard-c-0000", "pdf", [{"id": "any-name", "legacy_id": "marker-b-old-row", "locator": self.WOMEN}])
        # the old row does not say what the limit is for: the person who proves it must read that too
        self.assertEqual(extract.read(self.paths, "standard-c-0000", DAY, say=self.say), 1)
        self.assertTrue(any("purpose is missing" in line for line in self.said), self.said)
        self.file("standard-c-0000", "pdf", [{"id": "any-name", "legacy_id": "marker-b-old-row", "locator": self.WOMEN, "purpose": "reference", "use_notes": []}])
        self.assertEqual(extract.read(self.paths, "standard-c-0000", DAY, say=self.say), 0, self.said)
        new = self.evidence("standard-c-0000")[0]
        self.assertEqual((new["id"], new["revision"], new["supersedes"], new["legacy_id"], new["status"], new["reasons"], new["sex"]),
                         ("marker-b.standard-c-0000.ri.old-name", 2, 1, "marker-b-old-row", "machine_verified", [], "female"))
        self.assertEqual(brlib.current(brlib.load("evidence", self.paths.data))[0]["revision"], 2)
        # the file does not give what the old row says: refused, unless the person says it is a correction
        old["low"] = "11.0"
        brlib.write_jsonl(self.paths.data / "evidence" / "legacy" / "own.jsonl", [old], "evidence")
        self.assertEqual(extract.read(self.paths, "standard-c-0000", DAY, mode="rewrite", say=self.say), 1)
        self.assertTrue(any("a correction needs" in line for line in self.said), self.said)

    NOTE = locator("pdf_text", "named high in a person who takes Substance A", r"in a person who takes Substance A", page=1)

    def read_row(self, **more):
        self.file("standard-c-0000", "pdf", [self.row(self.RID, self.WOMEN, **more)])
        problems = extract.read(self.paths, "standard-c-0000", DAY, mode="rewrite", say=self.say)
        return problems, (self.evidence("standard-c-0000") or [None])[0]

    def test_a_row_says_what_the_limit_is_for_and_the_conditions_around_it(self):
        # DECISIONS D-36
        note = {"type": "only_for", "of": "people", "words": "a person who takes Substance A", "locator": self.NOTE}
        problems, row = self.read_row(purpose="diagnosis", use_notes=[note])
        self.assertEqual(problems, 0, self.said)
        self.assertEqual(row["purpose"], "diagnosis")
        self.assertEqual(row["use_notes"], [{"type": "only_for", "of": "people", "words": "a person who takes Substance A", "place": self.NOTE}])
        self.assertEqual(brlib.errors(row, "evidence"), [])

    def test_a_row_without_a_purpose_or_without_its_notes_is_refused(self):
        for gone, words in (("purpose", "purpose is missing"), ("use_notes", "use_notes is missing")):
            row = self.row(self.RID, self.WOMEN)
            del row[gone]
            self.file("standard-c-0000", "pdf", [row])
            self.assertEqual(extract.read(self.paths, "standard-c-0000", DAY, mode="rewrite", say=self.say), 1, gone)
            self.assertTrue(any(words in line for line in self.said), self.said)
        problems, row = self.read_row(use_notes=[])
        self.assertEqual((problems, row["use_notes"]), (0, []))

    def test_a_note_is_found_again_in_the_file_or_refused(self):
        gone = {"type": "warning", "of": None, "words": "invented warning", "locator": locator("pdf_text", "a warning that is not there", r"a warning that is not there", page=1)}
        self.assertEqual(self.read_row(use_notes=[gone])[0], 1)
        self.assertTrue(any("use note 'invented warning'" in line for line in self.said), self.said)

    def test_a_note_that_limits_says_of_what_and_in_positive_words(self):
        for note, words in (({"type": "only_for", "of": None, "words": "a person who takes Substance A", "locator": self.NOTE}, "say of what"),
                            ({"type": "not_for", "of": "people", "words": "a person who does not take Substance A", "locator": self.NOTE}, "hold a negation"),
                            ({"type": "warning", "of": None, "words": "invented", "locator": self.NOTE, "page": 1}, "a use note has the keys")):
            self.assertEqual(self.read_row(use_notes=[note])[0], 1, note)
            self.assertTrue(any(words in line for line in self.said), (words, self.said))

    def test_the_words_of_a_context_are_positive_and_the_flag_says_no(self):
        # DECISIONS D-39: never "nonpregnant" beside "without"
        for words in ("nonpregnant", "not pregnant", "without pregnancy", "non-fasting"):
            context = [{"type": "pregnancy", "code": "pregnant", "words": words, "negated": True}]
            self.assertEqual(self.read_row(context=context)[0], 1, words)
            self.assertTrue(any("hold a negation" in line for line in self.said), self.said)
        problems, row = self.read_row(context=[{"type": "pregnancy", "code": "pregnant", "words": "pregnant", "negated": True}])
        self.assertEqual((problems, row["context"][0]["negated"]), (0, True))

    def test_ages_in_completed_years_keep_that_word(self):
        age = {"state": "stated", "from": "12", "from_included": True, "to": "14", "to_included": True, "unit": "completed_years"}
        problems, row = self.read_row(age=age)
        self.assertEqual((problems, row["age"]), (0, age))

    def test_a_source_of_another_package_is_not_written_twice(self):
        brlib.write_jsonl(self.paths.data / "sources" / "legacy.jsonl", [source("standard-c-0000", quote=True)], "source")
        self.build()
        self.assertFalse(self.paths.own("sources", "standard-c-0000").exists())
        self.assertEqual(self.evidence("standard-c-0000")[0]["quote"], "women 18-64 10.0 - 20.0")

    def test_an_unknown_measure_and_an_unknown_key_are_refused(self):
        self.file("standard-c-0000", "pdf", [self.row(self.RID, self.WOMEN, measure_id="marker-z")])
        self.assertEqual(extract.read(self.paths, "standard-c-0000", DAY, say=self.say), 1)
        self.assertTrue(any("measure 'marker-z' does not exist" in line for line in self.said), self.said)
        with self.assertRaises(extract.Refused) as caught:
            self.file("standard-c-0000", "pdf", [self.row(self.RID, self.WOMEN, low="10.0")])
        self.assertIn("unknown keys ['low']", str(caught.exception))

    def test_no_id_of_the_fixtures_is_an_id_of_the_data(self):
        real = {r["id"] for kind in ("sources", "artifacts", "cohorts", "evidence") for r in brlib.load(kind)}
        self.build()
        ours = {r["id"] for kind in ("sources", "artifacts", "evidence") for r in brlib.load(kind, self.paths.data)}
        self.assertTrue(ours)
        self.assertEqual(ours & real, set())


class Searches(Case):
    """Several people add sources at once: the file of searches must stay whole."""

    FOUND = {"measure_id": "marker-b", "region": "EU", "kind": "reference_interval", "result": "found",
             "searched": [{"where": "invented site", "words": "Marker B", "day": "2000-01-01"}]}

    def only_searches(self, name, result="not_found", measure="marker-c"):
        search = {**self.FOUND, "measure_id": measure, "result": result, "note": "Invented: nothing was found."}
        self.paths.extraction(name).write_text(json.dumps({"source_id": name, "searches": [search]}), encoding="utf-8")

    def test_a_file_of_searches_only_needs_no_source(self):
        self.only_searches("searches-invented")
        self.assertEqual(extract.fetch(self.paths, "searches-invented", DAY, use_cache=True, say=self.say), 0)
        self.assertEqual(extract.read(self.paths, "searches-invented", DAY, say=self.say), 0)
        self.assertEqual(extract.write_searches(self.paths, self.say), 0)
        stored = brlib.read_jsonl(self.paths.data / "searches.jsonl")
        self.assertEqual([(r["id"], r["result"], r["source_ids"]) for r in stored], [("marker-c.ri.eu", "not_found", [])])
        self.assertEqual(extract.check_all(self.paths, None, True, say=self.say), 0, self.said)

    def test_a_half_written_file_of_another_person_leaves_the_searches_as_they_are(self):
        self.only_searches("searches-invented")
        extract.write_searches(self.paths, self.say)
        before = (self.paths.data / "searches.jsonl").read_bytes()
        self.paths.extraction("study-of-another-person").write_text('{"source_id": "study-of-another-person", "searches": [', encoding="utf-8")
        self.assertEqual(extract.write_searches(self.paths, self.say), 1)
        self.assertEqual((self.paths.data / "searches.jsonl").read_bytes(), before)
        self.assertTrue(any("left as it is" in line for line in self.said), self.said)
        self.assertEqual([p.name for p in self.paths.data.glob(".searches.*")], [])

    def test_the_searches_do_not_depend_on_who_ran_last(self):
        self.only_searches("searches-a", "not_found")
        self.only_searches("searches-b", "not_reachable")
        extract.write_searches(self.paths, self.say)
        first = (self.paths.data / "searches.jsonl").read_bytes()
        (self.paths.data / "searches.jsonl").unlink()
        extract.write_searches(self.paths, self.say)
        self.assertEqual((self.paths.data / "searches.jsonl").read_bytes(), first)
        self.assertEqual(brlib.read_jsonl(self.paths.data / "searches.jsonl")[0]["result"], "not_reachable")

    def test_a_found_of_another_source_is_not_my_problem_and_is_a_problem_of_the_check(self):
        self.only_searches("searches-invented", "found", "marker-b")
        ex = json.loads(self.paths.extraction("searches-invented").read_text(encoding="utf-8"))
        ex["searches"][0]["source_ids"] = ["study-of-another-person"]
        self.paths.extraction("searches-invented").write_text(json.dumps(ex), encoding="utf-8")
        self.assertEqual(extract.found_without_rows(self.paths, ["standard-c-0000"]), [])
        self.assertEqual(extract.found_without_rows(self.paths), ["marker-b.ri.eu"])


if __name__ == "__main__":
    unittest.main()
