#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""One question for each test, disease and place: list | prompt | ask | save | check. See README.md."""

import concurrent.futures as cf
import datetime as dt
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from sources import download, words  # noqa: E402

MODEL = "claude-opus-5-6"
REGIONS = {"WORLD": ("the whole world: international bodies", "English", "world"), "EUROPE": ("Europe as a whole: European societies and the European Union, not single countries", "English", "europe"),
           "US": ("United States", "English", "us"), "CN": ("China", "Chinese, English", "china")}
TOOLS = {"web": "WebSearch,WebFetch", "memory": ""}


def load(name: str) -> object:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def places() -> dict[str, tuple[str, str, str]]:
    names = {c["code"]: c["name"] for c in load("eu/countries.json")}
    return REGIONS | {code: (names[code], languages, code.lower()) for code, languages in load("method/search/countries.json").items()}


def pairs() -> dict[tuple[str, str], dict]:
    return {(r["test"].lower(), r["disease"].lower()): r for r in load("knowledge/diseases.json")["rows"]}


def prompt(way: str, test: str, disease: str, place: str) -> str:
    row, (name, languages, region) = pairs()[test.lower(), disease.lower()], places()[place]
    leads = "; ".join(f"{b['name']}, {b['document']} {b['year'] or ''}".strip() for b in row["bodies"] if b["region"].lower() == region) or "none"
    text = (HERE / f"{way.upper()}.md").read_text(encoding="utf-8")
    for key, value in {"test": row["test"], "disease": row["disease"], "mesh": row["mesh_code"] or "no code", "place": name, "languages": languages, "leads": leads}.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def slug(*parts: str) -> str:
    return "_".join(re.sub(r"[^a-z0-9]+", "-", p.lower()).strip("-") for p in parts)


def save(way: str, ai: str, test: str, disease: str, place: str, answer: str, usd: float | None = None) -> str:
    question, day = prompt(way, test, disease, place), dt.date.today().isoformat()
    folder = HERE / "answers" / slug(test, disease)
    folder.mkdir(parents=True, exist_ok=True)
    n = 1 + len(list(folder.glob(f"{place}_{way}_{day}_{slug(ai)}_*.json")))
    path = folder / f"{place}_{way}_{day}_{slug(ai)}_{n}.json"
    record = {"test": test, "disease": disease, "place": place, "way": way, "ai": ai, "asked_on": day, "usd": usd, "prompt_sha256": hashlib.sha256(question.encode()).hexdigest(),
              "prompt": question, "answer": json.loads(answer[answer.index("{"):answer.rindex("}") + 1])}
    path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path.name


def ask(way: str, test: str, disease: str, place: str) -> str:
    """A new conversation in an empty folder: nothing of ours is in sight."""
    command = ["claude", "-p", "--model", MODEL, "--effort", "low", "--output-format", "json", "--system-prompt", "You answer with JSON only.", "--tools", TOOLS[way]]
    if TOOLS[way]:
        command += ["--allowedTools", TOOLS[way], "--max-turns", "40"]
    with tempfile.TemporaryDirectory() as empty:
        run = subprocess.run(command, input=prompt(way, test, disease, place), capture_output=True, text=True, timeout=1500, cwd=empty, check=False)
    try:
        out = json.loads(run.stdout)
        return f"{save(way, f'{MODEL} low', test, disease, place, out['result'], out['total_cost_usd'])}: {out['total_cost_usd']:.2f} USD"
    except (ValueError, KeyError) as error:
        return f"{test} {place}: FAILED ({error}) {run.stdout[:200]}"


def verdict(row: dict) -> str:
    quote = row.get("quote") or ""
    held = {Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", quote.replace(",", "."))}
    bounds = [row.get(k) for k in ("low", "high") if row.get(k) not in (None, "")]
    if not bounds or any(Decimal(str(b).replace(",", ".")) not in held for b in bounds):
        return "number not in the quotation"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "page"
        try:
            download(row["url"], path)
            text = words(path, "pdf" if path.read_bytes()[:4] == b"%PDF" else "html")
        except (OSError, ValueError, subprocess.CalledProcessError):
            return "page not reachable by a program"
    plain = lambda t: re.sub(r"[\W_]+", "", html.unescape(t)).lower()  # noqa: E731
    return "ok" if plain(quote) in plain(text) else "quotation not found in the page"


def check() -> None:
    answers = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "answers").glob("*/*_web_*.json"))]
    rows = [(a, r) for a in answers for r in a["answer"].get("rows", [])]
    with cf.ThreadPoolExecutor(8) as pool:
        verdicts = list(pool.map(lambda x: verdict(x[1]), rows))
    cell = lambda t: str("—" if t in (None, "") else t).replace("|", "/").replace("\n", " ")  # noqa: E731
    out = ["# Values found, to be read again", "", f"Written by `specific.py check` on {dt.date.today()}. {len(rows)} rows from {len(answers)} questions; {verdicts.count('ok')} with the number in the quotation and the quotation in the page.", "",
           "| Test | Step | Low | High | Unit | For whom | Body, year | Relation | Asked for | Check |", "|---|---|---|---|---|---|---|---|---|---|"]
    for (a, r), v in zip(rows, verdicts, strict=True):
        out.append(f"| {cell(r.get('test'))} | {cell(r.get('step'))}: {cell(r.get('name_of_step'))} | {cell(r.get('low'))} | {cell(r.get('high'))} | {cell(r.get('unit'))} | {cell(r.get('for_whom'))} | "
                   f"[{cell(r.get('body'))}]({r.get('url')}), {cell(r.get('year'))} | {cell(r.get('relation'))} | {a['disease']}, {a['place']} | {v} |")
    (HERE / "FOUND.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{len(rows)} rows: " + ", ".join(f"{verdicts.count(v)} {v}" for v in sorted(set(verdicts))))


def main() -> None:
    match sys.argv[1:]:
        case ["list"]:
            done = {(a["test"].lower(), a["disease"].lower(), a["place"], a["way"]) for a in (json.loads(p.read_text(encoding="utf-8")) for p in (HERE / "answers").glob("*/*.json"))}
            for (test, disease) in pairs():
                print(f"{test} / {disease}: " + " ".join(p + "".join(f"+{w}" for w in TOOLS if (test, disease, p, w) in done) for p in places()))
            print(f"{len(pairs())} pairs x {len(places())} places = {len(pairs()) * len(places())} questions; {len(done)} asked")
        case ["prompt", test, disease, place]:
            print(prompt("web", test, disease, place))
        case ["ask", way, test, disease, *where] if way in TOOLS and where:
            with cf.ThreadPoolExecutor(3) as pool:
                for line in pool.map(lambda p: ask(way, test, disease, p), where):
                    print(line, flush=True)
        case ["save", way, ai, test, disease, place]:
            print(save(way, ai, test, disease, place, sys.stdin.read()))
        case ["check"]:
            check()
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main()
