#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The shared interface of docs/PLAN.md: canonical files, schema, hashes.

Standard library only. Every other program imports its names from here.
"""

import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SCHEMA = ROOT / "schema"

# kind -> (schema name, patterns of files under the data folder)
KINDS = {
    "measures": ("measure", ["measures.jsonl"]),
    "sources": ("source", ["sources/*.jsonl"]),
    "artifacts": ("artifact", ["artifacts/*.jsonl"]),
    "cohorts": ("cohort", ["cohorts/*.jsonl"]),
    "evidence": ("evidence", ["evidence/**/*.jsonl"]),
    "searches": ("search", ["searches.jsonl"]),
    "scopes": ("scope", ["scopes.jsonl"]),
    "audits": ("audit", ["audits/*.jsonl"]),
}
# Shapes that have no file of their own: they are parts of the decision schema.
# A scope line may also carry "not_applicable": validate.py checks that key.
PARTS = {"scope": "decision", "signoff": "decision"}
SCOPE_KEYS = ("measure_id", "kind", "region", "sex", "context")

_TYPES = {
    "string": str,
    "integer": int,
    "number": (int, float, Decimal),
    "boolean": bool,
    "object": dict,
    "array": list,
    "null": type(None),
}
_schemas = {}


def D(text):
    """Decimal from text or integer; a float is refused."""
    if isinstance(text, float):
        raise TypeError("a float is never a value: give text")
    return Decimal(str(text))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha256_text(text):
    """Hash of the text after each run of white space became one space."""
    return hashlib.sha256(re.sub(r"\s+", " ", text).encode("utf-8")).hexdigest()


def schema(schema_name):
    """The schema `schema/<schema_name>.schema.json`, read once."""
    if schema_name not in _schemas:
        path = SCHEMA / f"{schema_name}.schema.json"
        _schemas[schema_name] = json.loads(path.read_text(encoding="utf-8"))
    return _schemas[schema_name]


def _node(schema_name):
    """(the shape, the document that holds its $defs) for a schema name."""
    if schema_name in PARTS:
        root = schema(PARTS[schema_name])
        return root["$defs"][schema_name], root
    root = schema(schema_name)
    return root, root


def _resolve(node, root):
    while "$ref" in node:
        target = root
        for part in node["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        node = target
    return node


def _is(value, name):
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, _TYPES["number"]) and not isinstance(value, bool)
    return isinstance(value, _TYPES[name])


def _check(value, node, root, where, out):
    node = _resolve(node, root)
    if "anyOf" in node:
        tries = []
        for option in node["anyOf"]:
            found = []
            _check(value, option, root, where, found)
            if not found:
                break
            tries.append(found)
        else:
            out.append(f"{where}: fits none of anyOf ({'; '.join(t[0] for t in tries)})")
    if "type" in node:
        names = node["type"] if isinstance(node["type"], list) else [node["type"]]
        if not any(_is(value, n) for n in names):
            out.append(f"{where}: is not {' or '.join(names)}")
            return
    if "const" in node and value != node["const"]:
        out.append(f"{where}: is not {node['const']!r}")
    if "enum" in node and not any(value == e and type(value) is type(e) for e in node["enum"]):
        out.append(f"{where}: {value!r} is not one of the allowed values")
    if isinstance(value, str):
        if "pattern" in node and not re.search(node["pattern"], value):
            out.append(f"{where}: {value!r} does not match {node['pattern']}")
        if len(value) < node.get("minLength", 0):
            out.append(f"{where}: shorter than {node['minLength']}")
        if "maxLength" in node and len(value) > node["maxLength"]:
            out.append(f"{where}: longer than {node['maxLength']}")
    if _is(value, "number") and "minimum" in node and value < node["minimum"]:
        out.append(f"{where}: below {node['minimum']}")
    if isinstance(value, list):
        if len(value) < node.get("minItems", 0):
            out.append(f"{where}: fewer than {node['minItems']} items")
        if "items" in node:
            for i, item in enumerate(value):
                _check(item, node["items"], root, f"{where}[{i}]", out)
    if isinstance(value, dict):
        props = node.get("properties", {})
        for key in node.get("required", []):
            if key not in value:
                out.append(f"{where}: {key} is missing")
        extra = node.get("additionalProperties", True)
        for key, item in value.items():
            path = f"{where}.{key}" if where else key
            if key in props:
                _check(item, props[key], root, path, out)
            elif extra is False:
                out.append(f"{where or 'record'}: {key} is not a known field")
            elif isinstance(extra, dict):
                _check(item, extra, root, path, out)


def errors(record, schema_name):
    """Messages; empty when the record is valid against the schema."""
    node, root = _node(schema_name)
    out = []
    _check(record, node, root, "", out)
    return [m.removeprefix(": ") for m in out]


def _ordered(value, node, root):
    """The value with the keys of each object in the order of `required`."""
    node = _resolve(node, root) if node else {}
    if isinstance(value, list):
        return [_ordered(v, node.get("items"), root) for v in value]
    if not isinstance(value, dict):
        return value
    props = node.get("properties", {})
    first = [k for k in node.get("required", []) if k in value]
    rest = sorted(k for k in value if k not in first)
    return {k: _ordered(value[k], props.get(k), root) for k in first + rest}


def _sort_key(record):
    """By id and revision; an audit by its evidence row, field and words; a scope by its fields."""
    name = record.get("id") or record.get("evidence_id")
    if name is None:
        name = ".".join(str(record.get(k, "")) for k in SCOPE_KEYS)
    return (str(name), record.get("revision") or 0, f"{record.get('field') or ''} {record.get('finding') or ''}")


def canonical(records, schema_name=None):
    """The lines that `write_jsonl` writes: sorted, keys in schema order."""
    node, root = _node(schema_name) if schema_name else (None, None)
    return [
        json.dumps(_ordered(r, node, root), ensure_ascii=False) + "\n"
        for r in sorted(records, key=_sort_key)
    ]


def read_jsonl(path):
    """One record for each line; a missing file is an empty list."""
    path = Path(path)
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, records, schema_name=None):
    """Write the canonical lines. Without a schema the keys are sorted."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(canonical(records, schema_name))


def digest(records, schema_name=None):
    """SHA-256 of the canonical lines."""
    return hashlib.sha256("".join(canonical(records, schema_name)).encode("utf-8")).hexdigest()


def files(kind, data=None):
    """The files of a kind under the data folder, sorted by path."""
    base = Path(data) if data else DATA
    found = []
    for pattern in KINDS[kind][1]:
        found += base.glob(pattern)
    return sorted(found)


def load(kind, data=None):
    """All records of a kind from every file, sorted by id (and revision)."""
    records = []
    for path in files(kind, data):
        records += read_jsonl(path)
    return sorted(records, key=_sort_key)


def current(evidence):
    """For each id, the highest revision whose status is not superseded."""
    best = {}
    for row in evidence:
        if row.get("status") == "superseded":
            continue
        if row["id"] not in best or row["revision"] > best[row["id"]]["revision"]:
            best[row["id"]] = row
    return [best[key] for key in sorted(best)]


def index(records):
    """Dictionary by id. For evidence give `current(evidence)` first."""
    return {r["id"]: r for r in records}
