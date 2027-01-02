#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Write the release: one SQLite file, two CSV files, copies of the build files, a manifest.

    python3 scripts/build_db.py --out build/release [--release 0.1.0] [--data DIR]
    python3 scripts/build_db.py --out build/release --check     writes nothing; 1 when the release is old
    python3 scripts/build_db.py --check-twice                   two builds in two new folders, compared

It reads ``DIR`` (default ``data/``) and, in the folder above it, ``build/`` and
``method/rules-v2.json``. No clock, no network: the same inputs give the same tables.
"""

import argparse
import csv
import hashlib
import json
import os
import platform
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import brlib

AGE = ("state", "from", "from_included", "to", "to_included", "unit")
# table -> (schema name, path of the item shape inside the schema, column added in front)
SHAPES = {
    "measure": ("measure", (), None),
    "source": ("source", (), None),
    "artifact": ("artifact", (), None),
    "cohort": ("cohort", (), None),
    "stratum": ("cohort", ("strata",), "cohort_id"),
    "evidence": ("evidence", (), None),
    "search": ("search", (), None),
    "decision": ("decision", (), None),
    "candidate": ("decision", ("candidates",), "decision_id"),
    "run": ("statistical_run", (), None),
}
KEYS = {
    "measure": "PRIMARY KEY (id)",
    "source": "PRIMARY KEY (id)",
    "artifact": "PRIMARY KEY (id), FOREIGN KEY (source_id) REFERENCES source (id)",
    "cohort": "PRIMARY KEY (id), FOREIGN KEY (source_id) REFERENCES source (id)",
    "stratum": "PRIMARY KEY (cohort_id, id), FOREIGN KEY (cohort_id) REFERENCES cohort (id)",
    "evidence": "PRIMARY KEY (id, revision), FOREIGN KEY (measure_id) REFERENCES measure (id), "
                "FOREIGN KEY (source_id) REFERENCES source (id), FOREIGN KEY (artifact_id) REFERENCES artifact (id), "
                "FOREIGN KEY (cohort_id) REFERENCES cohort (id), "
                "FOREIGN KEY (cohort_id, stratum_id) REFERENCES stratum (cohort_id, id)",
    "search": "PRIMARY KEY (id), FOREIGN KEY (measure_id) REFERENCES measure (id)",
    "decision": "PRIMARY KEY (id)",
    "candidate": "PRIMARY KEY (decision_id, evidence_id, revision), "
                 "FOREIGN KEY (decision_id) REFERENCES decision (id), "
                 "FOREIGN KEY (evidence_id, revision) REFERENCES evidence (id, revision)",
    "run": "PRIMARY KEY (id)",
}
VIEWS = """
CREATE VIEW v_first_set AS
 SELECT e.measure_id, e.id AS evidence_id, e.revision, e.kind, e.low, e.high, e.unit, e.sex,
        e.age_state, e.age_from, e.age_to, e.age_unit, e.status,
        e.source_id, s.title AS source_title, s.type AS source_type, s.voice, s.issuer_region
 FROM evidence e JOIN measure m ON m.id = e.measure_id JOIN source s ON s.id = e.source_id
 WHERE m.first_set = 1 AND e.status != 'superseded'
 ORDER BY e.measure_id, e.id, e.revision;
CREATE VIEW v_decision AS
 SELECT d.id AS decision_id, json_extract(d.scope, '$.measure_id') AS measure_id,
        json_extract(d.scope, '$.kind') AS kind, json_extract(d.scope, '$.region') AS region,
        json_extract(d.scope, '$.sex') AS sex, json_extract(d.scope, '$.context') AS context,
        d.state, d.pending_state, c.evidence_id, c.revision, e.source_id,
        e.low, e.low_included, e.high, e.high_included, e.unit,
        e.age_state, e.age_from, e.age_from_included, e.age_to, e.age_to_included, e.age_unit
 FROM decision d
 LEFT JOIN candidate c ON c.decision_id = d.id AND c.disposition = 'selected'
 LEFT JOIN evidence e ON e.id = c.evidence_id AND e.revision = c.revision
 ORDER BY d.id, c.evidence_id;
"""


def shape(table):
    """The schema node that describes one row of the table, and its document."""
    schema_name, path, _ = SHAPES[table]
    root = brlib.schema(schema_name)
    node = root
    for key in path:
        node = brlib._resolve(node["properties"][key], root)["items"]
    return brlib._resolve(node, root), root


def sql_type(node):
    """INTEGER for whole numbers and booleans, TEXT for the rest; None for a list or an object."""
    if "anyOf" in node:
        return None
    names = node.get("type", [])
    names = {names} if isinstance(names, str) else set(names)
    if names & {"object", "array"}:
        return None
    values = [v for v in node.get("enum", []) if v is not None]
    whole = names - {"null"} <= {"integer", "boolean"} and names - {"null"}
    return "INTEGER" if whole or (values and all(isinstance(v, int) for v in values)) else "TEXT"


def columns(table):
    """[(column, field, part of age or None, SQL type or None for JSON text)] in the order of the schema."""
    node, root = shape(table)
    front = SHAPES[table][2]
    found = [(front, front, None, "TEXT")] if front else []
    for field in node["required"]:
        sub = brlib._resolve(node["properties"][field], root)
        if field == "age":
            found += [(f"age_{part}", field, part, sql_type(sub["properties"][part])) for part in AGE]
        else:
            found.append((field, field, None, sql_type(sub)))
    return found


def cell(record, field, part, kind):
    value = record.get(field)
    if part:
        value = (value or {}).get(part)
    if value is None:
        return None
    if kind is None:
        return json.dumps(value, ensure_ascii=False)
    return int(value) if isinstance(value, bool) else value


def rows_of(table, records):
    cols = columns(table)
    return [tuple(cell(r, field, part, kind) for _, field, part, kind in cols) for r in records]


def create(db, table):
    cols = ", ".join(f'"{name}" {kind or "TEXT"}' for name, _, _, kind in columns(table))
    db.execute(f"CREATE TABLE {table} ({cols}, {KEYS[table]})")


def table_digest(db, table):
    """(rows, SHA-256) of a table read in the order it was written."""
    lines = [json.dumps(list(row), ensure_ascii=False) + "\n"
             for row in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]
    return len(lines), hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def digests(sqlite_path):
    """[{name, rows, digest}] for every table of a release file."""
    db = sqlite3.connect(sqlite_path)
    try:
        found = []
        for table in [*SHAPES, "manifest"]:
            rows, digest = table_digest(db, table)
            found.append({"name": table, "rows": rows, "digest": digest})
        return found
    finally:
        db.close()


def read_table(sqlite_path, table):
    """The rows of a table of a release as dictionaries; lists and objects are parsed again."""
    kinds = {name: kind for name, _, _, kind in columns(table)}
    db = sqlite3.connect(sqlite_path)
    try:
        cursor = db.execute(f"SELECT * FROM {table} ORDER BY rowid")
        names = [d[0] for d in cursor.description]
        return [{n: json.loads(v) if kinds[n] is None and v is not None else v for n, v in zip(names, row)}
                for row in cursor]
    finally:
        db.close()


def tool_versions():
    try:
        done = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True, check=False)
        words = (done.stderr or done.stdout).split()
        pdftotext = words[2] if len(words) > 2 else "unknown"
    except OSError:
        pdftotext = "not_found"
    return {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version, "pdftotext": pdftotext}


def inputs(data):
    """What a build reads: the records of each table, and every file with its path for the manifest."""
    data = Path(data).resolve()
    root = data.parent
    rules = root / "method" / "rules-v2.json"
    if not rules.exists():
        rules = brlib.ROOT / "method" / "rules-v2.json"
    files = {}
    for kind in brlib.KINDS:
        for path in brlib.files(kind, data):
            files[path.relative_to(root).as_posix()] = path
    build = {name: root / "build" / name for name in ("runs.jsonl", "decisions.jsonl", "coverage.json")}
    for name, path in build.items():
        if path.exists():
            files[f"build/{name}"] = path
    files["method/rules-v2.json"] = rules
    for path in sorted(brlib.SCHEMA.glob("*.schema.json")):
        files[f"schema/{path.name}"] = path
    cohorts = brlib.load("cohorts", data)
    decisions = sorted(brlib.read_jsonl(build["decisions.jsonl"]), key=brlib._sort_key)
    records = {
        "measure": brlib.load("measures", data),
        "source": brlib.load("sources", data),
        "artifact": brlib.load("artifacts", data),
        "cohort": cohorts,
        "stratum": [{"cohort_id": c["id"], **s} for c in cohorts for s in c["strata"]],
        "evidence": brlib.load("evidence", data),
        "search": brlib.load("searches", data),
        "decision": decisions,
        "candidate": [{"decision_id": d["id"], **c} for d in decisions for c in d["candidates"]],
        "run": sorted(brlib.read_jsonl(build["runs.jsonl"]), key=brlib._sort_key),
    }
    return records, files, build["coverage.json"]


def write_csv(path, table, records):
    with open(path, "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow([name for name, _, _, _ in columns(table)])
        out.writerows(rows_of(table, records))


def write_sqlite(path, records, facts):
    db = sqlite3.connect(path)
    try:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            for table in SHAPES:
                create(db, table)
                marks = ", ".join("?" * len(columns(table)))
                db.executemany(f"INSERT INTO {table} VALUES ({marks})", rows_of(table, records[table]))
            db.execute("CREATE TABLE manifest (key TEXT PRIMARY KEY, value TEXT)")
            db.executemany("INSERT INTO manifest VALUES (?, ?)", facts)
            db.executescript(VIEWS)
        db.execute("VACUUM")
    finally:
        db.close()


def build(data, out, release):
    """Write the release into the folder `out` and give back the manifest."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    records, files, coverage = inputs(data)
    hashes = {name: brlib.sha256_file(path) for name, path in sorted(files.items())}
    rules = json.loads(files["method/rules-v2.json"].read_text(encoding="utf-8"))
    schemas = "".join(f"{name} {sha}\n" for name, sha in hashes.items() if name.startswith("schema/"))
    head = {
        "release": release,
        "schema_version": hashlib.sha256(schemas.encode("utf-8")).hexdigest()[:12],
        "rules_version": str(rules.get("version", "unknown")),
        "rules_sha256": hashes["method/rules-v2.json"],
    }
    sqlite_path = out / "reference.sqlite"
    sqlite_path.unlink(missing_ok=True)
    facts = list(head.items()) + [(f"input:{name}", sha) for name, sha in hashes.items()]
    write_sqlite(sqlite_path, records, facts)
    write_csv(out / "evidence.csv", "evidence", records["evidence"])
    write_csv(out / "decisions.csv", "decision", records["decision"])
    brlib.write_jsonl(out / "decisions.jsonl", records["decision"], "decision")
    brlib.write_jsonl(out / "runs.jsonl", records["run"], "statistical_run")
    (out / "coverage.json").write_bytes(coverage.read_bytes() if coverage.exists() else b"{}\n")
    others = ("coverage.json", "decisions.csv", "decisions.jsonl", "evidence.csv", "runs.jsonl")
    manifest = {
        **head,
        "inputs": [{"path": name, "sha256": sha} for name, sha in hashes.items()],
        "tables": digests(sqlite_path),
        "files": [{"name": name, "sha256": brlib.sha256_file(out / name)} for name in others],
        "tools": tool_versions(),
    }
    text = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    (out / "manifest.json").write_text(text, encoding="utf-8")
    return manifest


def comparable(manifest):
    """The manifest without the versions of the tools, which may differ between machines."""
    return {k: v for k, v in manifest.items() if k != "tools"}


def differences(a, b):
    """Words for each difference between two release folders; the SQLite bytes are not compared."""
    a, b = Path(a), Path(b)
    found = []
    try:
        manifests = [json.loads((d / "manifest.json").read_text(encoding="utf-8")) for d in (a, b)]
        tables = [digests(d / "reference.sqlite") for d in (a, b)]
    except (OSError, ValueError, sqlite3.Error) as fault:
        return [f"a release cannot be read: {fault}"]
    for old, new in zip(*tables):
        if old != new:
            found.append(f"table {old['name']}: {old['rows']} rows {old['digest'][:12]} / "
                         f"{new['rows']} rows {new['digest'][:12]}")
    if tables[0] != manifests[0]["tables"]:
        found.append("the tables of the first release are not those of its manifest")
    if comparable(manifests[0]) != comparable(manifests[1]):
        found.append("manifest.json differs")
    for item in manifests[1]["files"]:
        if not (a / item["name"]).exists() or (a / item["name"]).read_bytes() != (b / item["name"]).read_bytes():
            found.append(f"{item['name']} differs")
    return found


def release_of(folder):
    """The release named in the manifest of a folder, or 0.1.0 when there is none."""
    path = Path(folder) / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))["release"] if path.exists() else "0.1.0"


def check(data, out, release):
    with tempfile.TemporaryDirectory() as fresh:
        build(data, fresh, release)
        found = differences(out, fresh)
    for line in found:
        print(f"build_db: {out}: {line}")
    print("build_db: the release is old" if found else "build_db: the release is up to date")
    return 1 if found else 0


def check_twice(data, release):
    """Two builds by two new processes with different hash seeds, in two empty folders."""
    with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
        for seed, folder in (("1", first), ("2", second)):
            command = [sys.executable, __file__, "--data", str(data), "--out", folder, "--release", release]
            subprocess.run(command, check=True, env={**os.environ, "PYTHONHASHSEED": seed}, stdout=subprocess.DEVNULL)
        found = differences(first, second)
        same = (Path(first) / "reference.sqlite").read_bytes() == (Path(second) / "reference.sqlite").read_bytes()
    for line in found:
        print(f"build_db: {line}")
    print(f"build_db: two builds give {'different' if found else 'equal'} tables, JSONL and CSV files")
    print(f"build_db: the bytes of reference.sqlite are {'equal' if same else 'different'} (information only)")
    return 1 if found else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=str(brlib.DATA))
    parser.add_argument("--out", default=str(brlib.ROOT / "build" / "release"))
    parser.add_argument("--release", help="default 0.1.0; with --check, the release of the folder")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--check-twice", action="store_true")
    args = parser.parse_args()
    if args.check_twice:
        return check_twice(args.data, args.release or "0.1.0")
    if args.check:
        return check(args.data, args.out, args.release or release_of(args.out))
    manifest = build(args.data, args.out, args.release or "0.1.0")
    rows = ", ".join(f"{t['name']} {t['rows']}" for t in manifest["tables"])
    print(f"build_db: release {manifest['release']} in {args.out}: {rows}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
