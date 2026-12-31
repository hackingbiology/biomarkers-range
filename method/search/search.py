#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The same search, repeated in the same way, for each country.

search.py prompt AT              the text to give to any AI that can search the web
search.py save AT "Gemini 4"     keep its answer, read from the standard input
search.py claude AT CY …         ask Claude Code itself (needs its own login; costs tokens)
search.py memory AT CY …         ask Claude Code what it knows, without the web (MEMORY.md)
search.py check                  open each address, look for the quotation, write LEADS.md
An answer is a lead. A document enters eu/countries.json only after it was read.
"""

import concurrent.futures as cf
import datetime as dt
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from sources import download, words  # noqa: E402

MODEL = "claude-opus-5-6"


def names() -> dict[str, str]:
    return {c["code"]: c["name"] for c in json.loads((ROOT / "eu/countries.json").read_text(encoding="utf-8"))}


def prompt(code: str, file: str = "PROMPT.md") -> str:
    text = (HERE / file).read_text(encoding="utf-8")
    languages = json.loads((HERE / "countries.json").read_text(encoding="utf-8"))[code]
    for key, value in {"country": names()[code], "code": code, "languages": languages}.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def save(code: str, ai: str, answer: str, file: str = "PROMPT.md") -> None:
    body = json.loads(answer[answer.index("{"):answer.rindex("}") + 1])
    day, folder = dt.date.today().isoformat(), HERE / "answers" / code
    folder.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9.]+", "-", ai.lower()).strip("-")
    n = 1 + len(list(folder.glob(f"{day}_{slug}_*.json")))
    record = {"ai": ai, "asked_on": day, "prompt_file": file, "prompt_sha256": hashlib.sha256(prompt(code, file).encode()).hexdigest(), "prompt": prompt(code, file), "answer": body}
    (folder / f"{day}_{slug}_{n}.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def claude(code: str) -> str:
    """A new conversation in an empty folder, with web search and no other tool."""
    with tempfile.TemporaryDirectory() as empty:
        run = subprocess.run(["claude", "-p", "--model", MODEL, "--effort", "low", "--max-turns", "25", "--output-format", "json",
                              "--system-prompt", "You search the web and answer with JSON.", "--tools", "WebSearch,WebFetch", "--allowedTools", "WebSearch,WebFetch"],
                             input=prompt(code), capture_output=True, text=True, timeout=1200, cwd=empty, check=False)
    try:
        out = json.loads(run.stdout)
        save(code, f"{MODEL} low web", out["result"])
        return f"{code}: ok, {out['num_turns']} turns, {out['total_cost_usd']:.2f} USD"
    except (ValueError, KeyError) as error:
        return f"{code}: FAILED ({error}) {run.stdout[:200]} {run.stderr[:200]}"


def memory(code: str) -> str:
    """A new conversation without any tool."""
    with tempfile.TemporaryDirectory() as empty:
        run = subprocess.run(["claude", "-p", "--model", MODEL, "--effort", "low", "--output-format", "json", "--tools", "", "--system-prompt", "You answer from memory, with JSON only."],
                             input=prompt(code, "MEMORY.md"), capture_output=True, text=True, timeout=600, cwd=empty, check=False)
    try:
        out = json.loads(run.stdout)
        save(code, f"{MODEL} low memory", out["result"], "MEMORY.md")
        return f"{code}: ok, {out['total_cost_usd']:.2f} USD"
    except (ValueError, KeyError) as error:
        return f"{code}: FAILED ({error}) {run.stdout[:200]}"


def verdict(document: dict) -> str:
    plain = lambda t: re.sub(r"\W+", " ", html.unescape(t)).lower().strip()  # noqa: E731
    url = document.get("url") or ""
    if not url.startswith("http"):
        return "no address"
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "page"
        try:
            download(url, path)
            text = words(path, "pdf" if path.read_bytes()[:4] == b"%PDF" else "html")
        except (OSError, ValueError, subprocess.CalledProcessError):
            return "page not reachable by a program"
    return "quotation found" if plain(document.get("quote") or "-") in plain(text) else "quotation not found in the page"


def check() -> None:
    found = [(p.parent.name, json.loads(p.read_text(encoding="utf-8"))) for p in sorted((HERE / "answers").glob("*/*.json"))]
    documents = [(code, r, d) for code, r in found if r.get("prompt_file") != "MEMORY.md" for d in r["answer"].get("documents", [])]
    with cf.ThreadPoolExecutor(8) as pool:
        verdicts = list(pool.map(lambda x: verdict(x[2]), documents))
    cell = lambda t: str(t or "—").replace("|", "/").replace("\n", " ")  # noqa: E731
    out = ["# Leads from the AIs", "", f"Written by `search.py check` on {dt.date.today()}. Leads, not sources: a document counts only after it was read.", "",
           "| Country | Kind | Document | Year | Tests | People | Origin said | Check by program | AI, day |", "|---|---|---|---|---|---|---|---|---|"]
    out += [f"| {names()[c]} | {cell(d.get('kind'))} | [{cell(d.get('title'))}]({d.get('url')}) | {cell(d.get('year'))} | {cell(d.get('tests'))} | {cell(d.get('people'))} | {cell(d.get('origin'))} | {v} | {r['ai']}, {r['asked_on']} |"
            for (c, r, d), v in zip(documents, verdicts, strict=True)]
    known = [(c, r) for c, r in found if r.get("prompt_file") == "MEMORY.md"]
    out += ["", "## What the AI remembers, without the web", "", "| Country | Document, as remembered | Year | How sure | AI, day |", "|---|---|---|---|---|"]
    out += [f"| {names()[c]} | {cell(d.get('title'))} ({cell(d.get('body'))}) | {cell(d.get('year'))} | {cell(d.get('sure'))} | {r['ai']}, {r['asked_on']} |" for c, r in known for d in r["answer"].get("documents", [])]
    out += ["", "Nothing remembered: " + (", ".join(names()[c] for c, r in known if not r["answer"].get("documents")) or "none") + "."]
    out += ["", "## Nothing found, and remarks", ""] + [f"- **{names()[c]}** ({r['ai']}): {'no document. ' if not r['answer'].get('documents') else ''}{cell(r['answer'].get('remarks'))}" for c, r in found]
    out += ["", "## Words searched", ""] + [f"- **{names()[c]}**: " + "; ".join(f"`{cell(s)}`" for s in r["answer"].get("searches", [])) for c, r in found]
    (HERE / "LEADS.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{len(documents)} leads: " + ", ".join(f"{verdicts.count(v)} {v}" for v in sorted(set(verdicts))))


def main() -> None:
    if len(sys.argv) > 2 and sys.argv[1] == "prompt":
        print(prompt(sys.argv[2]))
    elif len(sys.argv) > 3 and sys.argv[1] == "save":
        save(sys.argv[2], sys.argv[3], sys.stdin.read())
    elif len(sys.argv) > 2 and sys.argv[1] == "claude":
        with cf.ThreadPoolExecutor(3) as pool:
            for line in pool.map(claude, sys.argv[2:]):
                print(line, flush=True)
    elif len(sys.argv) > 2 and sys.argv[1] == "memory":
        with cf.ThreadPoolExecutor(3) as pool:
            for line in pool.map(memory, sys.argv[2:]):
                print(line, flush=True)
    elif sys.argv[1:] == ["check"]:
        check()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
