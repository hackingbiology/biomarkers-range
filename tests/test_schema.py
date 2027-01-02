# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""FR-1, FR-2: the shared module, the small validator, the examples of schema/examples."""

import copy
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import brlib  # noqa: E402

KNOWN = {"type", "enum", "const", "pattern", "minLength", "maxLength", "minimum", "minItems", "required",
         "properties", "additionalProperties", "items", "anyOf", "$ref",
         "$schema", "$id", "$defs", "title", "description"}  # the last five say nothing about a value
EXAMPLES = sorted((ROOT / "schema" / "examples").glob("*.example.json"))


def keywords(node, inside_properties=False):
    """Every keyword a schema uses; the names of fields are not keywords."""
    if isinstance(node, list):
        return set().union(*[keywords(n) for n in node]) if node else set()
    if not isinstance(node, dict):
        return set()
    found = set() if inside_properties else set(node)
    for key, value in node.items():
        if inside_properties or key in ("properties", "$defs"):
            found |= keywords(value, inside_properties=not inside_properties and key in ("properties", "$defs"))
        elif key in ("items", "anyOf", "additionalProperties"):
            found |= keywords(value)
    return found


class Examples(unittest.TestCase):
    def test_there_is_one_example_for_each_schema(self):
        schemas = {p.name.split(".")[0] for p in (ROOT / "schema").glob("*.schema.json")}
        self.assertEqual(schemas, {p.name.split(".")[0] for p in EXAMPLES})
        self.assertGreaterEqual(len(schemas), 10)

    def test_each_example_is_valid(self):
        for path in EXAMPLES:
            with self.subTest(path.name):
                record = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(brlib.errors(record, path.name.split(".")[0]), [])

    def test_each_copy_without_a_required_field_is_refused(self):
        for path in EXAMPLES:
            name = path.name.split(".")[0]
            record = json.loads(path.read_text(encoding="utf-8"))
            for field in brlib.schema(name)["required"]:
                with self.subTest(f"{name} without {field}"):
                    broken = {k: v for k, v in record.items() if k != field}
                    self.assertIn(f"{field} is missing", brlib.errors(broken, name))

    def test_each_copy_with_an_unknown_field_is_refused(self):
        for path in EXAMPLES:
            with self.subTest(path.name):
                record = {**json.loads(path.read_text(encoding="utf-8")), "invented_field": 1}
                self.assertEqual(brlib.errors(record, path.name.split(".")[0]), ["record: invented_field is not a known field"])

    def test_mutated_evidence_is_refused_with_the_place_of_the_fault(self):
        good = json.loads((ROOT / "schema" / "examples" / "evidence.example.json").read_text(encoding="utf-8"))
        faults = [
            (("low",), 10.0, "low: is not string or null"),            # a float is never a value
            (("low",), "1e3", "low: '1e3' does not match"),
            (("revision",), 0, "revision: below 1"),
            (("revision",), True, "revision: is not integer"),
            (("kind",), "optimal", "kind: 'optimal' is not one of the allowed values"),
            (("age", "unit"), "decades", "age.unit: 'decades' is not one of the allowed values"),
            (("age", "state"), None, "age.state: None is not one of the allowed values"),
            (("locator", "page"), -1, "locator.page: below 0"),
            (("reasons",), ["not a code"], "reasons[0]: 'not a code' does not match"),
            (("verification", "artifact_sha256"), "abc", "verification.artifact_sha256: 'abc' does not match"),
            (("context",), [{"type": "fasting"}], "context[0]: code is missing"),
            (("id",), "Marker B", "id: 'Marker B' does not match"),
        ]
        for path, value, words in faults:
            with self.subTest(words):
                broken = copy.deepcopy(good)
                target = broken
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                messages = brlib.errors(broken, "evidence")
                self.assertTrue(any(m.startswith(words) for m in messages), messages)

    def test_scope_and_signoff_are_parts_of_the_decision_schema(self):
        scope = {"measure_id": "marker-b", "kind": "reference_interval", "region": "EU", "sex": "female", "context": "general"}
        self.assertEqual(brlib.errors(scope, "scope"), [])
        self.assertEqual(brlib.errors({**scope, "sex": "all"}, "scope"), ["sex: 'all' is not one of the allowed values"])
        self.assertIn("reviewer is missing", brlib.errors({"method_sha256": "e" * 64}, "signoff"))
        self.assertIn("record: decision_id is not a known field", brlib.errors({"decision_id": "marker-b.ri.eu.female.general"}, "signoff"))


class Keywords(unittest.TestCase):
    """Each keyword of DECISIONS D-14, on a small invented schema: one value passes, one fails."""

    CASES = [
        ({"type": "string"}, "a", 1),
        ({"type": ["integer", "null"]}, None, "1"),
        ({"type": "integer"}, 1, True),
        ({"type": "boolean"}, False, 0),
        ({"enum": ["a", None]}, None, "b"),
        ({"enum": [1, 2]}, 1, True),
        ({"const": "a"}, "a", "b"),
        ({"type": "string", "pattern": "^[0-9]+$"}, "12", "1a"),
        ({"type": "string", "minLength": 1}, "a", ""),
        ({"type": "string", "maxLength": 2}, "ab", "abc"),
        ({"type": "integer", "minimum": 1}, 1, 0),
        ({"type": "array", "minItems": 1}, [1], []),
        ({"type": "object", "required": ["a"]}, {"a": 1}, {}),
        ({"type": "object", "properties": {"a": {"type": "string"}}}, {"a": "x"}, {"a": 1}),
        ({"type": "object", "additionalProperties": False, "properties": {"a": {}}}, {"a": 1}, {"b": 1}),
        ({"type": "object", "additionalProperties": {"type": "string"}}, {"b": "x"}, {"b": 1}),
        ({"type": "array", "items": {"type": "string"}}, ["a"], ["a", 1]),
        ({"anyOf": [{"type": "null"}, {"type": "string", "minLength": 2}]}, "ab", "a"),
        ({"$ref": "#/$defs/word", "$defs": {"word": {"type": "string"}}}, "a", 1),
    ]

    def tearDown(self):
        brlib._schemas.pop("invented", None)

    def test_each_keyword_accepts_and_refuses(self):
        for schema, good, bad in self.CASES:
            with self.subTest(json.dumps(schema)):
                brlib._schemas["invented"] = schema
                self.assertEqual(brlib.errors(good, "invented"), [])
                self.assertNotEqual(brlib.errors(bad, "invented"), [])

    def test_the_schemas_use_no_keyword_that_the_validator_does_not_know(self):
        for path in sorted((ROOT / "schema").glob("*.schema.json")):
            with self.subTest(path.name):
                self.assertEqual(keywords(json.loads(path.read_text(encoding="utf-8"))) - KNOWN, set())

    def test_a_keyword_outside_the_list_is_seen_by_that_test(self):
        invented = {"type": "object", "properties": {"type": {"format": "date"}}, "if": {}, "items": {"maximum": 3}}
        self.assertEqual(keywords(invented) - KNOWN, {"format", "if", "maximum"})


class CanonicalFiles(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "data" / "searches.jsonl"

    def search(self, ident, note=None):
        return {"note": note, "id": ident, "source_ids": [], "searched": [{"day": "2000-01-01", "words": "Marker B", "where": "è"}],
                "result": "not_found", "kind": "reference_interval", "region": "US", "measure_id": "marker-b"}

    def test_write_sorts_orders_keys_and_keeps_the_letters(self):
        brlib.write_jsonl(self.path, [self.search("marker-b.ri.us"), self.search("marker-a.ri.us")], "search")
        lines = self.path.read_bytes().split(b"\n")
        self.assertEqual(lines[-1], b"")
        self.assertTrue(lines[0].startswith(b'{"id": "marker-a.ri.us", "measure_id": "marker-b", "region": "US", "kind"'))
        self.assertIn('{"where": "è", "words": "Marker B", "day": "2000-01-01"}'.encode("utf-8"), lines[0])
        self.assertTrue(lines[0].endswith(b'"note": null}'))
        self.assertEqual([r["id"] for r in brlib.read_jsonl(self.path)], ["marker-a.ri.us", "marker-b.ri.us"])

    def test_load_reads_every_file_of_a_kind_sorted_by_id_and_revision(self):
        data = self.path.parent
        row = {"id": "b", "revision": 2, "status": "machine_verified"}
        brlib.write_jsonl(data / "evidence" / "primary" / "z.jsonl", [row, {**row, "id": "a"}])
        brlib.write_jsonl(data / "evidence" / "legacy" / "own.jsonl", [{**row, "revision": 1, "status": "superseded"}])
        loaded = brlib.load("evidence", data)
        self.assertEqual([(r["id"], r["revision"]) for r in loaded], [("a", 2), ("b", 1), ("b", 2)])
        self.assertEqual(brlib.load("sources", data), [])

    def test_current_is_the_highest_revision_that_is_not_superseded(self):
        rows = [{"id": "a", "revision": 1, "status": "superseded"}, {"id": "a", "revision": 2, "status": "machine_verified"},
                {"id": "a", "revision": 3, "status": "superseded"}, {"id": "b", "revision": 1, "status": "superseded"},
                {"id": "c", "revision": 1, "status": "withdrawn"}]
        self.assertEqual([(r["id"], r["revision"]) for r in brlib.current(rows)], [("a", 2), ("c", 1)])
        self.assertEqual(sorted(brlib.index(brlib.current(rows))), ["a", "c"])

    def test_digest_does_not_depend_on_the_order_given_and_depends_on_a_value(self):
        a, b = self.search("marker-a.ri.us"), self.search("marker-b.ri.us")
        self.assertEqual(brlib.digest([a, b], "search"), brlib.digest([b, dict(reversed(a.items()))], "search"))
        self.assertNotEqual(brlib.digest([a, b], "search"), brlib.digest([a, self.search("marker-b.ri.us", "x")], "search"))

    def test_hashes(self):
        empty = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"")
        self.assertEqual(brlib.sha256_file(self.path), empty)
        self.assertEqual(brlib.sha256_text(""), empty)
        self.assertEqual(brlib.sha256_text("Marker  B\n\t10"), brlib.sha256_text("Marker B 10"))
        self.assertNotEqual(brlib.sha256_text("Marker B 10"), brlib.sha256_text("MarkerB 10"))

    def test_a_decimal_is_never_a_float(self):
        self.assertEqual(brlib.D("10.0"), Decimal("10.0"))
        self.assertEqual(str(brlib.D("10.0")), "10.0")
        with self.assertRaises(TypeError):
            brlib.D(10.0)


if __name__ == "__main__":
    unittest.main()
