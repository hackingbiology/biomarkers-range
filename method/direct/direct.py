#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Ask Claude a plain question from memory, without tools: direct.py europe | optimal | prompt <question>."""

import datetime as dt
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "claude-opus-5-6"


def main() -> None:
    if len(sys.argv) == 3 and sys.argv[1] == "prompt":
        print((HERE / f"{sys.argv[2]}.md").read_text(encoding="utf-8"))
        return
    name = sys.argv[1]
    question = (HERE / f"{name}.md").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as empty:
        run = subprocess.run(["claude", "-p", "--model", MODEL, "--effort", "low", "--output-format", "json", "--tools", "", "--system-prompt", "You answer from memory, with JSON only."],
                             input=question, capture_output=True, text=True, timeout=900, cwd=empty, check=True)
    out = json.loads(run.stdout)
    text = out["result"]
    record = {"ai": f"{MODEL} low, memory", "asked_on": dt.date.today().isoformat(), "question_sha256": hashlib.sha256(question.encode()).hexdigest(),
              "usd": out["total_cost_usd"], "answer": json.loads(text[text.index("{"):text.rindex("}") + 1])}
    n = 1 + len(list((HERE / "answers").glob(f"{name}_{record['asked_on']}_{MODEL}_*.json")))
    path = HERE / "answers" / f"{name}_{record['asked_on']}_{MODEL}_{n}.json"
    path.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{path.name}: {out['total_cost_usd']:.2f} USD")


if __name__ == "__main__":
    main()
