#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# AI for Longevity Biomarkers, prototype — after the method of AI4L (Forever Healthy, MIT)
# Copyright (c) 2026 Associazione Hacking Biology — https://biohack.it
"""Run a review: run.py full|blind <test> [rounds]. Each step is a new conversation in its own empty folder.

The creator sees BR.md (and the dossier, unless ``blind``). The auditor sees BR.md, the review and the program's check,
never an earlier audit. The fixer sees the audit. Stops when an audit has no fail, or after the rounds. Everything is
kept in creation/<test>/<day>_<way>_<n>/, with model, fingerprints, time and cost of each step.
"""

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from check import check
from dossier import dossier

HERE = Path(__file__).resolve().parent.parent
MODEL, EFFORT = "claude-opus-5-6", "low"
EVIDENCE = os.environ.get("EVIDENCE_MCP", "npx -y evidence-mcp@1.3.0").split()
TOOLS = "Read,Write,Edit,WebSearch,WebFetch"
OUTPUT = {"creator": ["review.md", "rows.json"], "auditor": ["audit.json"], "fixer": ["review.md", "rows.json", "answers.json"]}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def agent(role: str, message: str, folder: Path, inputs: list[str], books: Path) -> dict:
    guide = re.sub(r"(?s)^---.*?---\n", "", (HERE / f".claude/agents/br-{role}.md").read_text(encoding="utf-8"))
    servers = {"mcpServers": {"evidence-mcp": {"command": EVIDENCE[0], "args": EVIDENCE[1:], "env": {"FH_EVIDENCE_DIR": str(books)}}}}
    started = time.time()
    with tempfile.TemporaryDirectory() as room:
        shutil.copy(HERE / "prompts/BR.md", room)
        for name in inputs:
            if (folder / name).exists():
                shutil.copy(folder / name, room)
        command = ["claude", "-p", "--model", MODEL, "--effort", EFFORT, "--max-turns", "120", "--output-format", "json", "--system-prompt", guide,
                   "--mcp-config", json.dumps(servers), "--strict-mcp-config", "--tools", TOOLS, "--allowedTools", f"{TOOLS},mcp__evidence-mcp"]
        run = subprocess.run(command, input=message, capture_output=True, text=True, timeout=5400, cwd=room, check=False)
        try:
            out = json.loads(run.stdout)
        except ValueError:
            raise SystemExit(f"{role}: no answer. {run.stdout[-300:]} {run.stderr[-300:]}") from None
        for name in OUTPUT[role]:
            if (Path(room) / name).exists():
                shutil.copy(Path(room) / name, folder / name)
            elif name != "answers.json":
                raise SystemExit(f"{role}: {name} is missing. {out.get('result', '')[-300:]}")
    step = {"role": role, "turns": out.get("num_turns"), "usd": round(out.get("total_cost_usd", 0), 2), "minutes": round((time.time() - started) / 60, 1), "said": out.get("result", "")[-200:]}
    print(json.dumps(step, ensure_ascii=False), flush=True)
    return step


def judged(audit: dict) -> dict:
    """The count is made here: models count badly (AI4L, Lessons Learned). A point left out is a fail."""
    points = re.findall(r"(?m)^\* (\d+\.\d+) ", (HERE / "prompts/BR.md").read_text(encoding="utf-8"))
    said = {i["id"]: i["result"].lower() for i in audit["items"]}
    result = {p: said.get(p, "fail") for p in points}
    return {"pass": sum(r == "pass" for r in result.values()), "na": sum(r == "na" for r in result.values()), "fail": [p for p, r in result.items() if r not in ("pass", "na")],
            "left_out": [p for p in points if p not in said], "false_rows": len(audit.get("false_rows", [])), "missing": len(audit.get("missing", []))}


def main() -> None:
    way, test = sys.argv[1], sys.argv[2]
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    day = dt.date.today().isoformat()
    base = HERE / "creation" / test
    folder = base / f"{day}_{way}_{1 + len(list(base.glob(f'{day}_{way}_*')))}"
    folder.mkdir(parents=True)
    books = HERE.parent / ".cache/evidence" / folder.name / test
    books.mkdir(parents=True, exist_ok=True)
    inputs = []
    if way == "full":
        (folder / "dossier.json").write_text(json.dumps(dossier(test), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        inputs = ["dossier.json"]
    log = {"test": test, "way": way, "day": day, "model": MODEL, "effort": EFFORT, "version": (HERE / "VERSION").read_text().strip(), "prompt_sha256": sha(HERE / "prompts/BR.md"),
           "agents_sha256": {r: sha(HERE / f".claude/agents/br-{r}.md") for r in OUTPUT}, "read_by_a_person": False, "steps": [], "rounds": []}

    def keep(step: dict) -> None:
        log["steps"].append(step)
        log["usd"] = round(sum(s["usd"] for s in log["steps"]), 2)
        (folder / "log.json").write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    def tried() -> dict:
        outcome = check(folder, books)
        (folder / "check.json").write_text(json.dumps(outcome, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(outcome["summary"]), flush=True)
        return outcome["summary"]

    keep(agent("creator", f"Create the Biomarker Review of: {test}. Today is {day}.", folder, inputs, books))
    summary = tried()
    for n in range(1, rounds + 1):
        keep(agent("auditor", f"Audit the Biomarker Review of: {test}. Today is {day}.", folder, ["review.md", "rows.json", "check.json"], books))
        audit = json.loads((folder / "audit.json").read_text(encoding="utf-8"))
        shutil.move(folder / "audit.json", folder / f"audit_{n}.json")
        shutil.copy(folder / "rows.json", folder / f"rows_{n}.json")
        shutil.copy(folder / "review.md", folder / f"review_{n}.md")
        score = judged(audit)
        log["rounds"].append({"round": n, "check": summary, **score})
        print(json.dumps(log["rounds"][-1]), flush=True)
        if not score["fail"] and not score["false_rows"] or n == rounds:
            break
        shutil.copy(folder / f"audit_{n}.json", folder / "audit.json")
        keep(agent("fixer", f"Correct the Biomarker Review of: {test}. Today is {day}.", folder, ["review.md", "rows.json", "check.json", "audit.json"], books))
        (folder / "audit.json").unlink()
        summary = tried()
    # a correction can make things worse: the round with the fewest defects is the result, not the last one
    best = min(log["rounds"], key=lambda r: (len(r["fail"]) + r["false_rows"], -r["round"]))
    log["best_round"], log["passed"] = best["round"], not best["fail"] and not best["false_rows"]
    if best["round"] != log["rounds"][-1]["round"]:
        shutil.copy(folder / f"rows_{best['round']}.json", folder / "rows.json")
        shutil.copy(folder / f"review_{best['round']}.md", folder / "review.md")
        tried()
    (folder / "log.json").write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{folder}: {'passed' if log['passed'] else 'not passed'}, {log['usd']} USD")


if __name__ == "__main__":
    main()
