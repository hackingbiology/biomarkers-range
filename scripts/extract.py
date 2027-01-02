#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Read every number in the original file, at a stated place, and prove it again.

A person (or an AI, as a proposal) writes ``data/extraction/<source>.json``: which file, and for each
row where the numbers are. That file holds no value of a marker. This program takes the values from
the cached artifact and writes the records:

    extract.py fetch [SOURCE] [--cached] [--accept-new-file]   network; writes sources and artifacts
    extract.py read  [SOURCE] [--revise | --rewrite]           offline; writes cohorts, evidence, searches
    extract.py --check [--cached] [SOURCE]                     reads again and compares; writes nothing
    extract.py show SOURCE (--page N | --table ID | --text)    what the program sees, to write a locator

A locator must find exactly one place. Nothing found, or two places: the row is not written.
The guide is docs/adding-a-source.md. Standard library and ``pdftotext`` only.
"""

import csv
import datetime
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from pathlib import Path

import brlib

TOOL = "scripts/extract.py"
AGENT = "Mozilla/5.0 (biomarkers-range; reproducibility check)"
NUMBER = re.compile(r"-?[0-9]+(\.[0-9]+)?")
EXTENSION = {"pdf": "pdf", "pdf_scanned": "pdf", "html": "html", "xml": "xml", "csv": "csv", "json": "json"}
KIND_SHORT = {
    "reference_interval": "ri", "population_percentiles": "pp", "decision_limit": "dl",
    "therapeutic_target": "tt", "context_limit": "ctx", "critical_limit": "cl",
    "analytical_range": "ar", "outcome_association": "oa", "stated_optimal": "so",
}
CELL_TYPES = ("xml_cell", "csv_row", "json_path", "pdf_cell")
TEXT_TYPES = ("pdf_text", "html_text")
# What a printed sign says. "lt": the values are below the number; "le": below or equal; and so on.
SIGNS = {
    "<": "lt", "＜": "lt", "less than": "lt", "below": "lt",
    "≤": "le", "≦": "le", "⩽": "le",
    ">": "gt", "＞": "gt", "exceeding": "gt", "above": "gt",
    "≥": "ge", "≧": "ge", "⩾": "ge", "or higher": "ge",
}
# Is the number itself inside the band of the row? For the upper bound, "< 5" describes the band and
# "> 5" describes what lies outside it; for the lower bound it is the other way round.
INSIDE = {
    "high": {"lt": False, "le": True, "gt": True, "ge": False},
    "low": {"gt": False, "ge": True, "lt": True, "le": False},
}
ROW_KEYS = {
    "id", "measure_id", "cohort_id", "stratum_id", "kind", "kind_source_label", "unit", "unit_from", "sex",
    "age", "context", "stage", "stated_by", "endpoint", "locator", "legacy_id", "low_included",
    "high_included", "sign_map", "quantile_low", "quantile_high", "quote", "reasons", "note", "corrects",
    "purpose", "use_notes",
}
NOTE_KEYS = {"type", "of", "words", "locator"}
# DECISIONS D-39: the words of a context and of a note are positive; the flag `negated` (or the type not_for) says no
NEGATION = re.compile(r"(?i)\b(not|no|non|never|without|except)\b|\bnon[- ]?(pregnan|fasting|diabet|smok)")
FILE_KEYS = {"source_id", "artifact_id", "artifact", "source", "cohorts", "ages", "defaults", "rows", "proofs", "searches", "notes"}
LOCATOR_KEYS = ("type", "page", "table", "row", "column", "pattern")
REFUSING = (401, 403, 429, 451)


class Refused(Exception):
    """The program will not write this: the words say why."""


# ---------------------------------------------------------------- text of an artifact

_cache = {}


def _memo(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


def pdftotext_version():
    out = subprocess.run(["pdftotext", "-v"], capture_output=True, check=False).stderr.decode("utf-8", "replace")
    found = re.search(r"version ([0-9][^\s]*)", out)
    return found[1] if found else "unknown"


def pdf_pages(path):
    """The pages of a PDF as ``pdftotext -layout`` prints them. Page 1 is item 0."""

    def make():
        try:
            run = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, OSError) as error:
            raise Refused(f"pdftotext cannot read {Path(path).name}: {error}") from error
        pages = run.stdout.decode("utf-8", "replace").split("\f")
        return pages[:-1] if pages and not pages[-1].strip() else pages

    return _memo(("pdf", str(path)), make)


def one_space(text):
    return " ".join(text.split())


def html_words(path):
    """The words of a web page or of an XML file: scripts, styles and tags removed, white space made one space."""

    def make():
        raw = Path(path).read_text(encoding="utf-8", errors="replace")
        return one_space(html.unescape(re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<[^>]+>", " ", raw)))

    return _memo(("html", str(path)), make)


def _cell_text(element):
    return one_space("".join(element.itertext()))


def xml_table(path, table):
    """(column keys, data rows) of the table with that id; cells that span are repeated."""

    def make():
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError) as error:
            raise Refused(f"{Path(path).name} is not complete XML: {error}") from error
        wraps = [w for w in root.iter("table-wrap") if w.get("id") == table]
        if len(wraps) != 1:
            raise Refused(f"table id {table!r} found {len(wraps)} times")
        grid, kinds, pending = [], [], {}
        for r, tr in enumerate(wraps[0].iter("tr")):
            row, c = [], 0

            def carry():
                nonlocal c
                while (r, c) in pending:
                    row.append(pending.pop((r, c)))
                    c += 1

            for cell in tr:
                carry()
                text = _cell_text(cell)
                for _ in range(int(cell.get("colspan") or 1)):
                    row.append(text)
                    for below in range(1, int(cell.get("rowspan") or 1)):
                        pending[(r + below, c)] = text
                    c += 1
            carry()
            grid.append(row)
            kinds.append(all(cell.tag == "th" for cell in tr))
        head = 0
        while head < len(grid) and kinds[head]:
            head += 1
        if not head or head == len(grid):
            raise Refused(f"table {table!r} has no header rows or no data rows")
        width = max(len(row) for row in grid)
        keys = []
        for c in range(width):
            parts = []
            for row in grid[:head]:
                text = row[c] if c < len(row) else ""
                if text and (not parts or parts[-1] != text):
                    parts.append(text)
            keys.append(" / ".join(parts))
        return keys, [row + [""] * (width - len(row)) for row in grid[head:]]

    return _memo(("xml", str(path), table), make)


def csv_table(path):
    def make():
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        if len(rows) < 2:
            raise Refused(f"{Path(path).name} has no data row")
        return [one_space(k) for k in rows[0]], [[one_space(v) for v in row] for row in rows[1:]]

    return _memo(("csv", str(path)), make)


def artifact_text(path, fmt):
    """The text whose hash is stored as text_sha256."""
    if fmt == "pdf":
        return "\f".join(pdf_pages(path))
    if fmt == "html":
        return html_words(path)
    if fmt == "pdf_scanned":
        return None
    return Path(path).read_text(encoding="utf-8", errors="replace")


def extractor(fmt):
    if fmt == "pdf":
        return {"tool": "pdftotext-layout", "version": pdftotext_version()}
    if fmt == "pdf_scanned":
        return None
    return {"tool": fmt, "version": "1"}


# ---------------------------------------------------------------- locators


def tokens(text):
    """Words of a header: two characters or more, with at least one letter."""
    return [w for w in re.findall(r"\w+", text or "") if len(w) >= 2 and not w.isdigit()]


def anchored(pattern, header):
    plain = pattern.replace("\\", "")
    return any(word in plain for word in tokens(header))


def group_body(pattern, name):
    """The text of a named group inside a pattern, or None."""
    start = pattern.find(f"(?P<{name}>")
    if start < 0:
        return None
    i, depth, in_class = start + len(name) + 5, 1, False
    begin = i
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            i += 2
            continue
        if in_class:
            in_class = ch != "]"
        elif ch == "[":
            in_class = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return pattern[begin:i]
        i += 1
    return None


def compiled(pattern):
    try:
        return re.compile(pattern)
    except re.error as error:
        raise Refused(f"the pattern is not a regular expression: {error}") from error


def check_pattern(pattern, wanted=("low", "high", "value")):
    """A pattern may not type the number it claims to read."""
    rx = compiled(pattern)
    for name in wanted:
        body = group_body(pattern, name)
        if body is not None and not re.search(r"\[|\\[dwS]|(?<!\\)\.", body):
            raise Refused(f"the group {name} of the pattern is typed text, not something read in the file")
    return rx


def find_once(rx, text):
    hits = list(rx.finditer(text))
    if not hits:
        raise Refused("nothing found at the locator")
    if len(hits) > 1:
        raise Refused(f"the locator finds {len(hits)} places, it must find one")
    return hits[0]


def _pairs(spec, what):
    """'A=b; C=d' as a list of pairs."""
    out = []
    for part in (spec or "").split("; "):
        if "=" not in part:
            raise Refused(f"{what} must be written as 'header=value; header=value', got {spec!r}")
        key, value = part.split("=", 1)
        out.append((one_space(key), one_space(value)))
    return out


def _columns(spec):
    """{'low': header, 'high': header} or {'': header} when one cell holds everything."""
    spec = spec or ""
    parts = spec.split("; ")
    if all("=" in p and p.split("=", 1)[0] in ("low", "high", "value", "unit") for p in parts):
        return {p.split("=", 1)[0]: one_space(p.split("=", 1)[1]) for p in parts}
    return {"": one_space(spec)}


def _from_cells(cells, locator):
    """cells: {group or '': text}. Returns the groups read."""
    headers = _columns(locator.get("column"))
    pattern = locator.get("pattern")
    groups = {}
    for name, text in cells.items():
        if name == "":
            if not pattern:
                raise Refused("one column for several values needs a pattern with named groups")
            # the pattern may begin with the column header, "LDL-C: ", so that it says by itself which cell it reads
            found = check_pattern(pattern).fullmatch(text) or check_pattern(pattern).fullmatch(f"{headers.get(name, '')}: {text}")
            if not found:
                raise Refused(f"the cell {text!r} does not match the pattern")
            groups.update({k: v for k, v in found.groupdict().items() if v is not None})
        elif pattern:
            found = check_pattern(pattern).fullmatch(text)
            if not found or found.groupdict().get("value") is None:
                raise Refused(f"the cell {text!r} does not match the pattern with the group value")
            groups[name] = found["value"]
        else:
            groups[name] = text
    return groups


def _table_cells(keys, rows, locator, where):
    index = {}
    for c, key in enumerate(keys):
        index.setdefault(key, []).append(c)

    def column(key):
        if len(index.get(key, [])) != 1:
            raise Refused(f"column {key!r} found {len(index.get(key, []))} times in {where}")
        return index[key][0]

    wanted = [(column(k), v) for k, v in _pairs(locator.get("row"), "the row key")]
    hits = [row for row in rows if all(row[c] == v for c, v in wanted)]
    if len(hits) != 1:
        raise Refused(f"the row key finds {len(hits)} rows in {where}, it must find one")
    cells = {name: hits[0][column(key)] for name, key in _columns(locator.get("column")).items()}
    return cells, hits[0], column


def _json_node(path, expr):
    try:
        node = json.loads(Path(path).read_text(encoding="utf-8"), parse_float=str, parse_int=str)
    except (ValueError, OSError) as error:
        raise Refused(f"{Path(path).name} is not complete JSON: {error}") from error
    if not (expr or "").startswith("$"):
        raise Refused("a JSON path starts with $")
    for step in re.findall(r"\.([^.\[\]]+)|\[([^\]]+)\]", expr[1:]):
        key, inside = step
        try:
            if key:
                node = node[key]
            elif "=" in inside:
                k, v = inside.split("=", 1)
                hits = [item for item in node if isinstance(item, dict) and str(item.get(k)) == v]
                if len(hits) != 1:
                    raise Refused(f"[{inside}] finds {len(hits)} items, it must find one")
                node = hits[0]
            else:
                node = node[int(inside)]
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise Refused(f"the JSON path {expr} does not exist at {key or inside}") from error
    return node


def _line_at(text, offset):
    start = text.rfind("\n", 0, offset) + 1
    return text.count("\n", 0, offset), offset - start


def _header_cells(line):
    return [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", line)]


def _pdf_cell(path, locator):
    """A cell of a printed table: the pattern finds the row, the column header above must be the nearest."""
    page, pattern = locator.get("page"), locator.get("pattern")
    if not page or not pattern or not locator.get("row") or not locator.get("column"):
        raise Refused("pdf_cell needs page, row, column and pattern")
    if not anchored(pattern, locator["row"]):
        raise Refused("the pattern holds no word of the row header")
    pages = pdf_pages(path)
    if page > len(pages):
        raise Refused(f"page {page} does not exist: the file has {len(pages)} pages")
    text = pages[page - 1]
    found = find_once(check_pattern(pattern), text)
    spans = [found.span(g) for g in ("low", "high", "value") if g in found.re.groupindex and found.group(g) is not None]
    if not spans:
        raise Refused("the pattern has no group low, high or value")
    places = [_line_at(text, s) for s, _ in spans]
    if len({line for line, _ in places}) != 1:
        raise Refused("low and high are not on one line of the page")
    line_no = places[0][0]
    left = min(col for _, col in places)
    right = max(col + (e - s) for (s, e), (_, col) in zip(spans, places))
    centre = (left + right) / 2
    lines = text.split("\n")
    above = line_no
    for part in reversed([one_space(p) for p in locator["column"].split(" / ")]):
        rx = re.compile(r"\s+".join(re.escape(w) for w in part.split()))
        above = next((i for i in range(above - 1, -1, -1) if rx.search(lines[i])), None)
        if above is None:
            raise Refused(f"the column header {part!r} is not above the numbers on page {page}")
        cells = _header_cells(lines[above])
        nearest = min(cells, key=lambda c: abs((c[0] + c[1]) / 2 - centre))
        if not rx.search(nearest[2]):
            raise Refused(f"the numbers stand under {nearest[2]!r}, not under {part!r}")
    return found.groupdict(), one_space(found.group())


def _text(path, locator, fmt):
    pattern = locator.get("pattern")
    if not pattern or not locator.get("row"):
        raise Refused(f"{locator['type']} needs row and pattern")
    if not anchored(pattern, locator["row"]):
        raise Refused("the pattern holds no word of the row header")
    title = " ".join(x for x in (locator.get("column"), locator.get("table")) if x)
    if title and not anchored(pattern, title):
        raise Refused("the pattern holds no word of the column header or of the table title")
    if locator["type"] == "html_text":
        if fmt not in ("html", "xml"):
            raise Refused("html_text is for a web page or for the running text of an XML file")
        text = html_words(path)
    else:
        if fmt != "pdf":
            raise Refused("pdf_text is for a PDF with text")
        pages, page = pdf_pages(path), locator.get("page")
        if page and page > len(pages):
            raise Refused(f"page {page} does not exist: the file has {len(pages)} pages")
        text = one_space(pages[page - 1]) if page else one_space(" ".join(pages))
    found = find_once(check_pattern(pattern), text)
    return found.groupdict(), found.group()


def locate(path, fmt, locator):
    """(groups, words found) at the locator of an artifact. Groups are text as printed."""
    kind = locator.get("type")
    if set(locator) != set(LOCATOR_KEYS):
        raise Refused(f"a locator has exactly the keys {', '.join(LOCATOR_KEYS)}")
    if kind == "scanned_page":
        raise Refused("a scanned page is not read by a program: it needs two readers")
    if kind == "xml_cell":
        keys, rows = xml_table(path, locator.get("table"))
        cells, row, _ = _table_cells(keys, rows, locator, f"table {locator.get('table')}")
        return _from_cells(cells, locator), " | ".join(row)
    if kind == "csv_row":
        keys, rows = csv_table(path)
        cells, row, _ = _table_cells(keys, rows, locator, "the file")
        return _from_cells(cells, locator), " | ".join(row)
    if kind == "json_path":
        node = _json_node(path, locator.get("row"))
        cells = {}
        for name, key in _columns(locator.get("column")).items():
            if not isinstance(node, dict) or not isinstance(node.get(key), str):
                raise Refused(f"{key!r} is not a value at {locator.get('row')}")
            cells[name] = node[key]
        return _from_cells(cells, locator), json.dumps(node, ensure_ascii=False, sort_keys=True)
    if kind == "pdf_cell":
        if fmt != "pdf":
            raise Refused("pdf_cell is for a PDF with text")
        return _pdf_cell(path, locator)
    if kind in TEXT_TYPES:
        return _text(path, locator, fmt)
    raise Refused(f"unknown locator type {kind!r}")


def unit_at(path, fmt, locator, unit_from):
    """The unit printed in another cell of the same row of a table."""
    if locator["type"] == "xml_cell":
        keys, rows = xml_table(path, locator.get("table"))
    elif locator["type"] == "csv_row":
        keys, rows = csv_table(path)
    else:
        raise Refused("unit_from is for xml_cell and csv_row; in a text pattern use the group unit")
    _, row, column = _table_cells(keys, rows, locator, "the table")
    found = compiled(unit_from["pattern"]).search(row[column(one_space(unit_from["column"]))])
    if not found or "unit" not in found.groupdict():
        raise Refused(f"no unit in the column {unit_from['column']!r} of the row")
    return found["unit"]


def fact(path, fmt, spec):
    """A fact read in the file: {"locator": {...}, "as": "text" | "integer" | "fraction_of_100"}.

    integer: a comma between groups of three digits is removed (1,234). fraction_of_100: 2.5 becomes 0.025,
    for a percentile printed as 2.5th.
    """
    groups, _ = locate(path, fmt, spec["locator"])
    text = groups.get("value")
    if text is None:
        raise Refused("a fact needs the group or the column named value")
    if spec.get("join"):
        # a text layer that breaks a number after its point ("2. 5"): the pieces are joined, nothing else is changed
        text = re.sub(r"(?<=[0-9])\. (?=[0-9])", ".", text)
    how = spec.get("as", "text")
    if how == "integer":
        if not re.fullmatch(r"[0-9]{1,3}(,[0-9]{3})+|[0-9]+", text):
            raise Refused(f"{text!r} is not a whole number")
        return int(text.replace(",", ""))
    if how == "fraction_of_100":
        if not NUMBER.fullmatch(text):
            raise Refused(f"{text!r} is not a number")
        return format(brlib.D(text).scaleb(-2), "f")
    if how != "text":
        raise Refused(f"unknown way to read a fact: {how!r}")
    return text


def resolve(node, path, fmt):
    """The node with every {"locator": ...} replaced by what the file says there."""
    if isinstance(node, dict):
        if "locator" in node and set(node) <= {"locator", "as", "join"}:
            return fact(path, fmt, node)
        return {k: resolve(v, path, fmt) for k, v in node.items()}
    if isinstance(node, list):
        return [resolve(v, path, fmt) for v in node]
    return node


# ---------------------------------------------------------------- the files


class Paths:
    def __init__(self, data=None, cache=None):
        self.data = Path(data) if data else brlib.DATA
        self.cache = Path(cache) if cache else brlib.ROOT / ".cache"

    def extraction(self, source=None):
        folder = self.data / "extraction"
        return folder / f"{source}.json" if source else sorted(folder.glob("*.json"))

    def own(self, kind, source):
        folder = self.data / "evidence" / "primary" if kind == "evidence" else self.data / kind
        return folder / f"{source}.jsonl"

    def cached(self, source, fmt):
        return self.cache / f"{source}.{EXTENSION[fmt]}"

    def others(self, kind, source):
        """Records of a kind in every file but the one this program writes for the source."""
        mine = self.own(kind, source).resolve()
        out = []
        for path in brlib.files(kind, self.data):
            if path.resolve() != mine:
                out += brlib.read_jsonl(path)
        return out


def load_extraction(path):
    try:
        ex = json.loads(Path(path).read_text(encoding="utf-8"))
    except ValueError as error:
        raise Refused(f"{Path(path).name} is not JSON: {error}") from error
    extra = set(ex) - FILE_KEYS
    if extra:
        raise Refused(f"{Path(path).name}: unknown keys {sorted(extra)}")
    if ex.get("source_id") != Path(path).stem:
        raise Refused(f"{Path(path).name}: source_id must be the name of the file")
    if ex["source_id"] in ("legacy", "primary"):
        raise Refused("a source cannot be called legacy or primary: those are file names of other packages")
    defaults = ex.get("defaults", {})
    rows = []
    for row in ex.get("rows", []):
        full = {**defaults, **row}
        extra = set(full) - ROW_KEYS
        if extra:
            raise Refused(f"{Path(path).name}: row {row.get('id')}: unknown keys {sorted(extra)}")
        rows.append(full)
    ex["rows"] = rows
    ex["row_ids"] = [row.get("id") for row in rows]
    return ex


def sources_of(paths, only=None):
    names = [p.stem for p in paths.extraction()]
    if only:
        if only not in names:
            raise Refused(f"no file data/extraction/{only}.json")
        return [only]
    return names


def source_record(paths, ex):
    """(record, ours). ours is False when another package already holds the source."""
    sid = ex["source_id"]
    elsewhere = [s for s in paths.others("sources", sid) if s["id"] == sid]
    if elsewhere:
        return elsewhere[0], False
    if "source" not in ex and not ex.get("artifact"):
        return None, False  # a file of searches only
    if "source" not in ex:
        raise Refused(f"{sid}: no source record in data/sources/ and none in the extraction file")
    if ex["source"].get("id") != sid:
        raise Refused(f"{sid}: source.id must be {sid}")
    return ex["source"], True


def artifact_records(paths, sid):
    """(records of the source, records that are in our own file)."""
    ours = brlib.read_jsonl(paths.own("artifacts", sid))
    elsewhere = [a for a in paths.others("artifacts", sid) if a["source_id"] == sid]
    taken = {a["id"] for a in elsewhere}
    return elsewhere + [a for a in ours if a["id"] not in taken], [a for a in ours if a["id"] not in taken]


def pinned_artifact(paths, ex):
    records, _ = artifact_records(paths, ex["source_id"])
    hits = [a for a in records if a["id"] == ex.get("artifact_id")]
    if not hits:
        raise Refused(f"{ex['source_id']}: artifact {ex.get('artifact_id')!r} has no record: run extract.py fetch")
    return hits[0]


def valid(record, schema_name):
    problems = brlib.errors(record, schema_name)
    if problems:
        raise Refused(f"{record.get('id')}: not a valid {schema_name}: {'; '.join(problems)}")
    return record


def write_or_remove(path, records, schema_name):
    if records:
        brlib.write_jsonl(path, records, schema_name)
    elif path.exists():
        path.unlink()


def same_bytes(path, records, schema_name):
    text = "".join(brlib.canonical(records, schema_name))
    return (path.read_text(encoding="utf-8") if path.exists() else "") == text


# ---------------------------------------------------------------- fetch


def allowed_by_robots(url, robots_text):
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(robots_text.splitlines())
    return parser.can_fetch(AGENT, url)


def download(url):
    """The bytes at an address. A site that refuses programs is respected: no second try, no disguise."""
    parts = urllib.parse.urlsplit(url)
    robots = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        with urllib.request.urlopen(urllib.request.Request(robots, headers={"User-Agent": AGENT}), timeout=30) as answer:
            rules = answer.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError):
        rules = ""
    if rules and not allowed_by_robots(url, rules):
        raise Refused(f"robots.txt of {parts.netloc} does not allow programs at this address")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as answer:
            return answer.read()
    except urllib.error.HTTPError as error:
        if error.code in REFUSING:
            raise Refused(f"{parts.netloc} refuses programs (HTTP {error.code})") from error
        raise


def new_artifact(sid, spec, path, day, supersedes=None):
    sha = brlib.sha256_file(path)
    text = artifact_text(path, spec["format"])
    return valid({
        "id": f"{sid}@{sha[:12]}", "source_id": sid, "url": spec["url"], "mirror_url": spec.get("mirror_url"),
        "format": spec["format"], "sha256": sha, "bytes": path.stat().st_size, "stable": spec.get("stable", True),
        "retrieved_on": day, "version_label": spec.get("version_label"),
        "text_sha256": brlib.sha256_text(text) if text is not None else None,
        "extractor": extractor(spec["format"]), "committed": False, "supersedes": supersedes,
    }, "artifact")


def first_reachable(spec, sid, say):
    last = None
    for url in [u for u in (spec["url"], spec.get("mirror_url")) if u]:
        try:
            got = download(url)
            if url != spec["url"]:
                say(f"source  {sid}: taken from the mirror, the first address did not answer")
            return got
        except (Refused, urllib.error.URLError, OSError) as error:
            last = error
    say(f"SOURCE  {sid}: not reachable ({last})")
    return None


def fetch(paths, sid, day, use_cache=False, accept=False, say=print):
    """Download into the cache and record the hash. Returns the number of problems."""
    ex = load_extraction(paths.extraction(sid))
    record, ours = source_record(paths, ex)
    write_or_remove(paths.own("sources", sid), [valid(record, "source")] if ours else [], "source")
    spec = ex.get("artifact")
    if not spec:
        say(f"source  {sid}: no artifact to fetch")
        return 0
    target = paths.cached(sid, spec["format"])
    records, mine = artifact_records(paths, sid)
    by_sha = {a["sha256"]: a for a in records}
    fresh = None
    if not (use_cache and target.exists()):
        fresh = first_reachable(spec, sid, say)
        if fresh is None:
            return 1
    have = brlib.sha256_file(target) if target.exists() else None
    sha = hashlib.sha256(fresh).hexdigest() if fresh is not None else have
    paths.cache.mkdir(parents=True, exist_ok=True)
    if sha in by_sha:
        if have != sha:
            target.write_bytes(fresh)
        current = by_sha[sha]
        say(f"source  {sid}: same file as the one recorded ({current['id']})")
    elif records and not accept:
        pinned = next((a for a in records if a["id"] == ex.get("artifact_id")), records[-1])
        if not pinned["stable"] and have == pinned["sha256"]:
            current = pinned
            say(f"source  {sid}: web page, other bytes today; the recorded copy is kept and --check compares the numbers")
        else:
            if fresh is not None:
                paths.cache.joinpath(f"{sid}.changed.{EXTENSION[spec['format']]}").write_bytes(fresh)
            say(f"SOURCE  {sid}: FILE CHANGED: not the file recorded as {pinned['id']}. Nothing changes by itself: "
                "look at it, then fetch --accept-new-file records it as a new artifact and read --revise reads it")
            return 1
    else:
        if fresh is not None:
            target.write_bytes(fresh)
        _cache.clear()
        previous = ex.get("artifact_id") if ex.get("artifact_id") in {a["id"] for a in records} else None
        taken = day if fresh is not None else datetime.date.fromtimestamp(target.stat().st_mtime).isoformat()
        current = new_artifact(sid, spec, target, taken, previous)
        mine.append(current)
        say(f"source  {sid}: recorded as {current['id']}")
    write_or_remove(paths.own("artifacts", sid), mine, "artifact")
    if ex.get("artifact_id") != current["id"]:
        say(f'TO DO   {sid}: write "artifact_id": "{current["id"]}" in data/extraction/{sid}.json')
        return 1
    return 0


# ---------------------------------------------------------------- read


# DECISIONS D-30: an age printed as a word is stored as that word, and only when the word is read in the file
AGE_WORDS = {"adult": "adults", "adults": "adults", "child": "children", "children": "children", "older persons": "older_persons",
             "older people": "older_persons", "older adults": "older_persons", "elderly": "older_persons", "成人": "adults"}


def expand_age(age, ages):
    if isinstance(age, dict) and set(age) == {"printed"}:
        word = AGE_WORDS.get(one_space(str(age["printed"])).lower())
        if word is None:
            raise Refused(f"the age printed at the locator is {age['printed']!r}: not adults, children or older persons")
        return {"state": word, "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}
    if isinstance(age, str):
        if age in ("not_reported", "unknown", "all"):
            return {"state": age, "from": None, "from_included": None, "to": None, "to_included": None, "unit": None}
        if age not in ages:
            raise Refused(f"age {age!r} is not in the list ages of the file")
        return ages[age]
    return age


def inclusion(bound, groups, row):
    """Is the bound inside? From the sign printed at the locator, or from the row, never from a guess."""
    stated = row.get(f"{bound}_included")
    sign = groups.get(f"{bound}_sign")
    if sign is None:
        return stated
    sign = row.get("sign_map", {}).get(sign, one_space(sign))
    if sign not in SIGNS:
        raise Refused(f"the sign {sign!r} at the locator is not known: name it in sign_map")
    read = INSIDE[bound][SIGNS[sign]]
    if stated is not None and stated != read:
        raise Refused(f"the sign at the locator is {sign!r}, and the row says {bound}_included {str(stated).lower()}")
    return read


def positive_words(context):
    """Refuse a context whose words hold a negation: "pregnant" with negated true, never "not pregnant" or "nonpregnant"."""
    for item in context:
        if NEGATION.search(item.get("words", "")):
            raise Refused(f"context {item.get('code')!r}: the words {item['words']!r} hold a negation: write them positive and set negated to true")


def use_notes(row, path, fmt):
    """The conditions printed around the number (DECISIONS D-36): each is found again at its place in the file.

    The row must say `use_notes`, also as an empty list: whoever writes it has read the notes of the table, the
    sentence before and the one after, and the warnings of the document.
    """
    if "use_notes" not in row:
        raise Refused("use_notes is missing: read the notes of the table, the sentences around the number and the warnings of the document, "
                      "and write them, or an empty list when there are none")
    found = []
    for note in row["use_notes"]:
        extra = set(note) - NOTE_KEYS
        if extra or "locator" not in note:
            raise Refused(f"a use note has the keys {', '.join(sorted(NOTE_KEYS))}; found {sorted(note)}")
        if note.get("type") in ("only_for", "not_for") and note.get("of") is None:
            raise Refused(f"use note {note.get('words')!r}: only_for and not_for say of what: disease, syndrome, risk_group, people, situation or other")
        if NEGATION.search(note.get("words", "")):
            raise Refused(f"use note {note.get('words')!r}: the words hold a negation: write them positive; the type not_for says no")
        try:
            locate(path, fmt, note["locator"])
        except Refused as why:
            raise Refused(f"use note {note.get('words')!r}: {why}") from why
        found.append({"type": note.get("type"), "of": note.get("of"), "words": note.get("words"), "place": {k: note["locator"].get(k) for k in LOCATOR_KEYS}})
    return found


INHERITED = ("measure_id", "cohort_id", "stratum_id", "kind", "kind_source_label", "unit", "sex", "age", "context",
             "stage", "stated_by", "endpoint", "low_included", "high_included", "quantile_low", "quantile_high")


def evidence_row(row, ex, artifact, path, source, strata, adopted, day):
    old = adopted.get(("legacy", row.get("legacy_id"))) if row.get("legacy_id") else None
    old = old or adopted.get(("id", row["id"]))
    if old:
        row = {**{k: old[k] for k in INHERITED if old.get(k) is not None}, **{k: v for k, v in row.items() if v is not None}}
    locator = row.get("locator") or {}
    groups, words = locate(path, artifact["format"], locator)
    low, high = groups.get("low"), groups.get("high")
    if low is None and high is None:
        raise Refused("the locator gives no low and no high")
    for name, value in (("low", low), ("high", high)):
        if value is not None and not NUMBER.fullmatch(value):
            raise Refused(f"{name} at the locator is {value!r}, not a number as printed")
    if low is not None and high is not None and brlib.D(low) > brlib.D(high):
        raise Refused(f"low {low} is above high {high}")
    if locator["type"] in TEXT_TYPES + ("pdf_cell",) and (low is None or high is None):
        if groups.get("high_sign" if low is None else "low_sign") is None:
            raise Refused("a one-sided value needs its sign in the pattern: the group low_sign or high_sign")
    unit = row.get("unit")
    read_unit = groups.get("unit")
    if row.get("unit_from"):
        read_unit = unit_at(path, artifact["format"], locator, row["unit_from"])
    if read_unit is not None:
        if unit is not None and unit != read_unit:
            raise Refused(f"the unit at the locator is {read_unit!r}, the row says {unit!r}")
        unit = read_unit
    if not unit:
        raise Refused("no unit: state it in the row, or read it with the group unit or with unit_from")
    sex, age = row.get("sex"), row.get("age")
    if row.get("stratum_id") is not None:
        key = (row.get("cohort_id"), row["stratum_id"])
        if key not in strata:
            raise Refused(f"stratum {row['stratum_id']!r} is not in cohort {row.get('cohort_id')!r}")
        sex = sex if sex is not None else strata[key]["sex"]
        age = age if age is not None else strata[key]["age"]
    low_in = inclusion("low", groups, row) if low is not None else None
    high_in = inclusion("high", groups, row) if high is not None else None
    if row.get("purpose") is None:
        raise Refused("purpose is missing: say what the document uses the limit for (diagnosis, classification, risk, goal, reference, screening, "
                      "syndrome_criterion, laboratory_flag, referral, urgent_action)")
    positive_words(row.get("context", []))
    notes = use_notes(row, path, artifact["format"])
    reasons = list(row.get("reasons", []))
    if (low is not None and low_in is None) or (high is not None and high_in is None):
        reasons.append("BOUND_INCLUSION_UNKNOWN")
    if old:
        if (old["low"], old["high"]) != (low, high) and not row.get("corrects"):
            raise Refused(f"the file gives {low} to {high} and revision {old['revision']} says {old['low']} to {old['high']}: "
                          "a correction needs \"corrects\": true in the row")
        reasons += [r for r in old["reasons"] if r not in ("LOCATOR_TO_BE_WRITTEN", "BOUND_INCLUSION_UNKNOWN")]
    record = {
        "id": old["id"] if old else row["id"],
        "revision": old["revision"] + 1 if old else 1,
        "supersedes": old["revision"] if old else None,
        "measure_id": row["measure_id"], "source_id": ex["source_id"], "artifact_id": artifact["id"],
        "cohort_id": row.get("cohort_id"), "stratum_id": row.get("stratum_id"),
        "through": old["through"] if old else "own",
        "legacy_id": old.get("legacy_id") if old else row.get("legacy_id"),
        "locator": {k: locator[k] for k in LOCATOR_KEYS},
        "quote": words if row.get("quote") and source["rights"]["quote_allowed"] else None,
        "kind": row["kind"], "kind_source_label": row["kind_source_label"], "purpose": row["purpose"],
        "form": "two_sided" if low is not None and high is not None else "upper_only" if low is None else "lower_only",
        "low": low, "low_included": low_in, "high": high, "high_included": high_in, "unit": unit,
        "quantile_low": row.get("quantile_low"), "quantile_high": row.get("quantile_high"),
        "low_ci": None, "high_ci": None, "sex": sex, "age": age,
        "context": row.get("context", []), "use_notes": notes, "stage": row.get("stage"), "stated_by": row.get("stated_by"),
        "endpoint": row.get("endpoint"),
        "derivation": {"type": "source_assertion", "parents": [], "factor": None, "factor_source": None},
        "status": "machine_verified",
        "verification": {
            "method": "cell" if locator["type"] in CELL_TYPES else "pattern", "tool": TOOL,
            "artifact_sha256": artifact["sha256"], "checked_on": day,
        },
        "ai_review": None, "human_review": None, "reasons": sorted(set(reasons)),
    }
    return valid(record, "evidence")


def measures_known(paths):
    ids = {m["id"] for m in brlib.load("measures", paths.data)}
    old = paths.data.parent / "measures" / "measures.json"
    if old.exists():
        ids |= set(json.loads(old.read_text(encoding="utf-8")))
    return ids


def build(paths, sid, day):
    """What the files of one source must hold: (cohorts, evidence, messages of refused rows).

    Evidence is compared with the stored rows: an unchanged row keeps its day and its revision.
    """
    ex = load_extraction(paths.extraction(sid))
    refused = []
    if not ex.get("artifact"):
        return [], [], refused
    source, _ = source_record(paths, ex)
    artifact = pinned_artifact(paths, ex)
    path = paths.cached(sid, artifact["format"])
    if not path.exists():
        raise Refused(f"{sid}: {path.name} is not in the cache: run extract.py fetch {sid}")
    if brlib.sha256_file(path) != artifact["sha256"]:
        raise Refused(f"{sid}: ARTIFACT CHANGED: the cached file is not the one recorded as {artifact['id']}")
    ages = ex.get("ages", {})
    cohorts = []
    for cohort in ex.get("cohorts", []):
        try:
            made = resolve(cohort, path, artifact["format"])
            for stratum in made.get("strata", []):
                stratum["age"] = expand_age(stratum.get("age"), ages)
            cohorts.append(valid(made, "cohort"))
        except Refused as why:
            refused.append(f"cohort {cohort.get('id')}: {why}")
    for proof in ex.get("proofs", []):
        try:
            locate(path, artifact["format"], proof["locator"])
        except Refused as why:
            refused.append(f"proof {proof.get('what')!r}: {why}")
    taken = {c["id"] for c in paths.others("cohorts", sid)}
    for cohort in cohorts:
        if cohort["id"] in taken:
            raise Refused(f"cohort id {cohort['id']} is already in another file of data/cohorts/")
    strata = {(c["id"], s["id"]): s for c in cohorts + paths.others("cohorts", sid) for s in c["strata"]}
    known = measures_known(paths)
    adopted = {}
    for old in brlib.current(paths.others("evidence", sid)):
        adopted[("id", old["id"])] = old
        if old.get("legacy_id") and old["through"] == "own":
            adopted[("legacy", old["legacy_id"])] = old
    rows, seen = [], set()
    for row in ex["rows"]:
        try:
            if row.get("id") in seen:
                raise Refused("the id is twice in the file")
            seen.add(row.get("id"))
            if known and "measure_id" in row and row["measure_id"] not in known:
                raise Refused(f"measure {row['measure_id']!r} does not exist")
            resolved = resolve({k: row[k] for k in ("quantile_low", "quantile_high", "age") if k in row}, path, artifact["format"])
            full = {**row, **resolved, "age": expand_age(resolved.get("age"), ages) if row.get("age") is not None else None}
            rows.append(evidence_row(full, ex, artifact, path, source, strata, adopted, day))
        except (Refused, KeyError) as why:
            refused.append(f"row {row.get('id')}: {why if isinstance(why, Refused) else f'{why} is missing'}")
    return cohorts, rows, refused


def _without_day(record):
    return {**record, "verification": {**record["verification"], "checked_on": None}}


def merge_stored(stored, rows, mode):
    """Keep the day of an unchanged row. A changed row needs a word from the person: revise or rewrite."""
    latest = {r["id"]: r for r in brlib.current(stored)}
    out, changed = [{"purpose": None, "use_notes": [], **r} for r in stored if r["status"] == "superseded"], []
    for row in rows:
        old = latest.get(row["id"])
        if old is None or mode == "rewrite":
            out.append(row)
        elif _without_day({**row, "revision": old["revision"], "supersedes": old["supersedes"]}) == _without_day(old):
            out.append(old)
        elif mode == "revise":
            # an old revision written before purpose and use_notes existed says: not read (null, no notes)
            out.append({"purpose": None, "use_notes": [], **old, "status": "superseded"})
            out.append({**row, "revision": old["revision"] + 1, "supersedes": old["revision"]})
        else:
            changed.append(row["id"])
            out.append(old)
    if mode == "rewrite":
        out = [r for r in out if r["status"] != "superseded"]
    # a stored row that was not built this time (refused, or no longer in the extraction file) stays: --check reports it
    built = {row["id"] for row in rows}
    out += [old for rid, old in latest.items() if rid not in built]
    return out, changed


def write_searches(paths, say=print):
    """Write data/searches.jsonl whole, in one step, so that two people who run read at once cannot mix lines.

    The file depends only on the extraction files. When one of them cannot be read (somebody is writing it),
    the stored file is left as it is.
    """
    try:
        lines = "".join(brlib.canonical(searches(paths), "search"))
    except (Refused, KeyError) as why:
        say(f"WAIT    data/searches.jsonl is left as it is: an extraction file cannot be read ({why})")
        return 1
    target = paths.data / "searches.jsonl"
    part = target.with_name(f".searches.{os.getpid()}.part")
    part.write_text(lines, encoding="utf-8", newline="\n")
    os.replace(part, target)
    return 0


def searches(paths):
    """data/searches.jsonl, put together from the list searches of every extraction file, in the order of the file names."""
    merged = {}
    rank = {"found": 3, "not_reachable": 2, "not_found": 1, "not_searched": 0}
    for path in paths.extraction():
        ex = load_extraction(path)
        for s in ex.get("searches", []):
            sid = f"{s['measure_id']}.{KIND_SHORT[s['kind']]}.{s['region'].lower()}"
            found = [ex["source_id"]] if ex.get("artifact") and s["result"] != "not_found" else []
            found += s.get("source_ids", [])
            if sid not in merged:
                merged[sid] = {"id": sid, "measure_id": s["measure_id"], "region": s["region"], "kind": s["kind"],
                               "result": s["result"], "searched": [], "source_ids": [], "note": None}
            m = merged[sid]
            if rank[s["result"]] > rank[m["result"]]:
                m["result"] = s["result"]
            m["searched"] += [x for x in s["searched"] if x not in m["searched"]]
            m["source_ids"] = sorted(set(m["source_ids"]) | set(found))
            if s.get("note"):
                m["note"] = s["note"] if not m["note"] else f"{m['note']} {s['note']}"
    return [valid(m, "search") for m in merged.values()]


def found_without_rows(paths, only=None):
    """A search that says found must have a proved row of that measure, kind and source.

    only: the sources just read; searches of other sources (another person may be at work on them) are left alone.
    """
    have = {(r["measure_id"], r["kind"], r["source_id"]) for r in brlib.current(brlib.load("evidence", paths.data))
            if r["status"] == "machine_verified"}
    return [s["id"] for s in searches(paths) if s["result"] == "found" and (only is None or set(only) & set(s["source_ids"]))
            and not any((s["measure_id"], s["kind"], src) in have for src in s["source_ids"])]


def read(paths, sid, day, mode=None, say=print):
    cohorts, rows, refused = build(paths, sid, day)
    target = paths.own("evidence", sid)
    merged, changed = merge_stored(brlib.read_jsonl(target), rows, mode)
    write_or_remove(paths.own("cohorts", sid), cohorts, "cohort")
    write_or_remove(target, merged, "evidence")
    for line in refused:
        say(f"REFUSED {sid}: {line}")
    for rid in changed:
        say(f"CHANGED {sid}: {rid} is not what is stored; nothing was changed. "
            "read --revise writes a new revision; read --rewrite replaces (only before the first commit)")
    say(f"read    {sid}: {len(rows)} rows proved, {len(refused)} refused, {len(cohorts)} cohorts")
    return len(refused) + len(changed)


# ---------------------------------------------------------------- check


def check(paths, sid, use_cache, say=print):
    """Read again and compare with what is stored. Returns the number of problems."""
    bad = 0
    try:
        ex = load_extraction(paths.extraction(sid))
        record, ours = source_record(paths, ex)
        if not same_bytes(paths.own("sources", sid), [valid(record, "source")] if ours else [], "source"):
            say(f"OLD     {sid}: data/sources/{sid}.jsonl is not what the extraction file gives: run extract.py fetch --cached")
            bad += 1
        if not ex.get("artifact"):
            return bad
        artifact = pinned_artifact(paths, ex)
        path = paths.cached(sid, artifact["format"])
        if not use_cache:
            try:
                fresh = download(artifact["url"])
            except (Refused, urllib.error.URLError, OSError) as error:
                say(f"SOURCE  {sid}: not reachable today ({error}); the cached copy is checked")
                fresh = None
            if fresh is not None:
                if hashlib.sha256(fresh).hexdigest() == artifact["sha256"]:
                    say(f"source  {sid}: the address still gives the recorded file")
                elif artifact["stable"]:
                    say(f"SOURCE  {sid}: FILE CHANGED at the address; the recorded copy is kept and nothing changes by itself")
                    bad += 1
                else:
                    say(f"source  {sid}: web page, other bytes today; its numbers are checked on the recorded copy")
        if not path.exists():
            say(f"MISSING {sid}: {path.name} is not in the cache, nothing could be proved: run extract.py fetch {sid}")
            return bad + 1
        text = artifact_text(path, artifact["format"])
        if (brlib.sha256_file(path) == artifact["sha256"] and text is not None and artifact["text_sha256"]
                and brlib.sha256_text(text) != artifact["text_sha256"]):
            say(f"note    {sid}: same file, other text hash (another version of the tool that takes the text out)")
        stored = brlib.read_jsonl(paths.own("evidence", sid))
        days = {(r["id"], r["revision"]): r["verification"]["checked_on"] for r in stored if r.get("verification")}
        cohorts, rows, refused = build(paths, sid, "0000-00-00")
        for line in refused:
            say(f"WRONG   {sid}: {line}")
        bad += len(refused)
        merged, changed = merge_stored(stored, rows, None)
        for rid in changed:
            say(f"WRONG   {sid}: {rid}: the file at the locator does not give the stored row")
        bad += len(changed)
        wanted = {r["id"] for r in rows}
        for r in brlib.current(stored):
            if r["id"] not in wanted and r["id"] not in ex["row_ids"]:
                say(f"WRONG   {sid}: {r['id']} is stored and is no longer in the extraction file")
                bad += 1
        fresh_rows = [r for r in merged if (r["id"], r["revision"]) not in days]
        for r in fresh_rows:
            say(f"OLD     {sid}: {r['id']} is in the extraction file and not stored: run extract.py read {sid}")
        bad += len(fresh_rows)
        if not same_bytes(paths.own("cohorts", sid), cohorts, "cohort"):
            say(f"OLD     {sid}: data/cohorts/{sid}.jsonl is not what the file gives: run extract.py read {sid}")
            bad += 1
        proved = len(rows) - len(changed) - len(fresh_rows)
        say(f"ok      {sid}: {proved} rows found again at their locator" if not bad else f"        {sid}: {proved} rows found again")
    except Refused as why:
        say(f"WRONG   {why}")
        bad += 1
    return bad


def check_all(paths, only, use_cache, say=print):
    bad = sum(check(paths, sid, use_cache, say) for sid in sources_of(paths, only))
    if not only:
        if not same_bytes(paths.data / "searches.jsonl", searches(paths), "search"):
            say("OLD     data/searches.jsonl is not what the extraction files give: run extract.py read")
            bad += 1
        for sid in found_without_rows(paths):
            say(f"WRONG   search {sid} says found and no proved row of that measure, kind and source exists")
            bad += 1
    say(f"{bad} problems")
    return 1 if bad else 0


# ---------------------------------------------------------------- show


def show(paths, sid, args):
    ex = load_extraction(paths.extraction(sid))
    fmt = ex["artifact"]["format"]
    path = paths.cached(sid, fmt)
    if "--table" in args:
        keys, rows = xml_table(path, args[args.index("--table") + 1]) if fmt == "xml" else csv_table(path)
        print("COLUMNS")
        for key in keys:
            print(f"  {key}")
        for row in rows:
            print(" | ".join(row))
    elif "--page" in args:
        page = int(args[args.index("--page") + 1])
        for n, line in enumerate(pdf_pages(path)[page - 1].split("\n")):
            print(f"{n:4} {line}")
    else:
        print(artifact_text(path, fmt))
    return 0


def main(argv):
    args = list(argv)

    def option(name):
        if name in args:
            value = args[args.index(name) + 1]
            del args[args.index(name):args.index(name) + 2]
            return value
        return None

    paths = Paths(option("--data"), option("--cache"))
    day = datetime.date.today().isoformat()
    flags = {a for a in args if a.startswith("--")}
    words = [a for a in args if not a.startswith("--")]
    try:
        if "--check" in flags:
            return check_all(paths, words[0] if words else None, "--cached" in flags)
        if words[:1] == ["show"]:
            return show(paths, words[1], args)
        if words[:1] == ["fetch"]:
            bad = sum(fetch(paths, sid, day, "--cached" in flags, "--accept-new-file" in flags)
                      for sid in sources_of(paths, words[1] if len(words) > 1 else None))
            print(f"{bad} problems")
            return 1 if bad else 0
        if words[:1] == ["read"]:
            mode = "revise" if "--revise" in flags else "rewrite" if "--rewrite" in flags else None
            bad, done = 0, sources_of(paths, words[1] if len(words) > 1 else None)
            for sid in done:
                try:
                    bad += read(paths, sid, day, mode)
                except Refused as why:
                    print(f"REFUSED {why}")
                    bad += 1
            bad += write_searches(paths)
            for sid in found_without_rows(paths, done if len(words) > 1 else None):
                print(f"WRONG   search {sid} says found and no proved row of that measure, kind and source exists")
                bad += 1
            print(f"{bad} problems")
            return 1 if bad else 0
    except Refused as why:
        print(f"REFUSED {why}")
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
