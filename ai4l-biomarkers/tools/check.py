#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# AI for Longevity Biomarkers, prototype — after the method of AI4L (Forever Healthy, MIT)
# Copyright (c) 2026 Associazione Hacking Biology — https://biohack.it
"""The program that does not trust the AI: check.py <folder with review.md and rows.json> [library folder]

For each row: are the fields right, are the numbers in the quotation, is the quotation in the document. For the text:
is every number with a unit in a row that is cited. Then it gives the two marks, W (who says it) and E (what it rests on),
from the fields. Writes check.json. ``library`` is the folder where evidence-mcp keeps the articles it downloaded.
"""

import html
import json
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
from pathlib import Path

KINDS = {"reference_interval", "population_percentiles", "decision_limit", "optimal", "context_limit", "context_effect"}
STEPS = {None, "normal", "high_normal", "mild", "risk_factor", "disease", "danger", "goal"}
MILD = {None, "risk_of_disease", "disease_without_symptoms", "band_only"}
OPTIMAL = {None, "called_best", "lowest_risk", "comparison_only"}
SECTIONS = ["In short", "What it measures", "Usual values", "Limits for a decision", "Mild forms", "Optimal values", "What changes it", "Disagreements", "What is not known", "Searches"]
WHO = {"state": "W1", "international_body": "W2", "society": "W2", "study": "W3", "person": "W4", "laboratory_or_company": "W5"}
BASIS = {"trials": "E1", "cohort_or_one_trial": "E2", "healthy_people_measured": "E3", "opinion_or_not_stated": "E4"}
NUMBER = r"\d+(?:[.,]\d+)?"


def bare(text: str) -> str:
    return re.sub(r"[\W_]+", "", html.unescape(text)).lower()


def numbers(text: str) -> set[Decimal]:
    return {Decimal(n.replace(",", ".")) for n in re.findall(NUMBER, text)}


def value(text: object) -> Decimal | None:
    try:
        return None if text in (None, "") else Decimal(str(text).replace(",", "."))
    except InvalidOperation:
        return None


def page(url: str) -> str | None:
    """The text of the document, or None when it does not let programs in. Articles of PMC through its public service."""
    if pmc := re.search(r"PMC(\d+)", url):
        url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={pmc[1]}&retmode=xml"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (ai4l-biomarkers check)"}), timeout=60) as answer:
            raw = answer.read(40_000_000)
    except (OSError, ValueError):
        return None
    if raw[:4] == b"%PDF":
        run = subprocess.run(["pdftotext", "-layout", "-", "-"], input=raw, capture_output=True, check=False)
        return run.stdout.decode("utf-8", "ignore") or None
    text = html.unescape(re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<[^>]+>", " ", raw.decode("utf-8", "ignore")))
    return text if len(text) > 1500 else None


def library(folder: Path | None) -> str:
    if not folder or not folder.exists():
        return ""
    files = [p for p in folder.rglob("*") if p.is_file() and p.suffix in {".md", ".txt", ".json", ".xml", ".html"} and p.stat().st_size < 20_000_000]
    return "\n".join(bare(p.read_text(encoding="utf-8", errors="ignore")) for p in files)


def fields(row: dict) -> list[str]:
    bad = [name for name, allowed in (("kind", KINDS), ("step", STEPS), ("mild_means", MILD), ("optimal_basis", OPTIMAL), ("issuer", WHO), ("basis", BASIS)) if row.get(name) not in allowed]
    if row.get("step") == "mild" and not row.get("mild_means"):
        bad.append("mild_means is empty")
    if row.get("kind") == "optimal" and not row.get("optimal_basis"):
        bad.append("optimal_basis is empty")
    for side in ("low", "high"):
        if row.get(side) not in (None, ""):
            if value(row[side]) is None:
                bad.append(f"{side} is not a number")
            if not isinstance(row.get(f"{side}_included"), bool):
                bad.append(f"{side}_included is empty")
    return bad + [name for name in ("id", "said_by", "document", "url", "quote", "for_whom", "relation") if not row.get(name)]


def layout(review: str) -> list[str]:
    lines = review.split("\n")
    bad = [f"line {n}: a list item is glued to the text before it" for n, line in enumerate(lines, 1) if re.search(r"[.)\]]- \*\*", line)]
    bad += [f"line {n}: no empty line before a table or a title" for n, line in enumerate(lines[1:], 2) if line.startswith(("|", "#")) and lines[n - 2] and not lines[n - 2].startswith("|")]
    found = re.findall(r"(?m)^## (.+)$", review)
    words = len(re.sub(r"(?m)^\|.*$", "", review).split())
    return bad + ([] if found == SECTIONS else [f"sections are {found}"]) + ([] if 900 <= words <= 1600 else [f"{words} words without tables, 900 to 1,600 asked"])


def check(folder: Path, books: Path | None) -> dict:
    data = json.loads((folder / "rows.json").read_text(encoding="utf-8"))
    review = (folder / "review.md").read_text(encoding="utf-8")
    rows, shelf = data["rows"], library(books)
    addresses = sorted({r["url"] for r in rows if str(r.get("url", "")).startswith("http")})
    with ThreadPoolExecutor(6) as pool:
        texts = dict(zip(addresses, pool.map(page, addresses), strict=True))
    result = []
    for r in rows:
        quote, bounds = r.get("quote") or "", [value(r.get(k)) for k in ("low", "high")]
        in_quote = all(b in numbers(quote) for b in bounds if b is not None)
        parts = [bare(p) for p in re.split(r"\[?(?:…|\.\.\.)\]?", quote) if len(bare(p)) > 5]
        text = texts.get(r.get("url"))
        held = bool(parts) and all(p in bare(text) for p in parts) if text else None
        if not held and shelf and parts and all(p in shelf for p in parts):
            held = True
        result.append({"id": r.get("id"), "fields": fields(r), "numbers_in_quotation": in_quote, "quotation_in_document": {True: "yes", False: "no", None: "document not reachable"}[held],
                       "W": WHO.get(r.get("issuer")), "E": BASIS.get(r.get("basis")), "cited_in_text": f"[{r.get('id')}]" in review})
    units = sorted({re.escape(r["unit"]) for r in rows if r.get("unit")}, key=len, reverse=True) or ["%"]
    known = set().union(*(numbers(f"{r.get('low')} {r.get('high')} {r.get('quote')}") for r in rows)) if rows else set()
    loose = sorted({m[0] for m in re.finditer(rf"{NUMBER}(?:\s?[–-]\s?{NUMBER})?\s?(?:{'|'.join(units)})", review) if not numbers(m[0]) <= known})
    names = {r.get("id") for r in rows}
    unknown = sorted({c for c in re.findall(r"\[([a-z0-9][\w.-]*)\](?!\()", review) if c not in names})
    sound = [x for x in result if not x["fields"] and x["numbers_in_quotation"] and x["quotation_in_document"] == "yes"]
    return {"rows": result, "numbers_in_text_without_a_row": loose, "citations_without_a_row": unknown, "layout": layout(review),
            "summary": {"rows": len(rows), "proved_by_program": len(sound), "quotation_not_found": sum(x["quotation_in_document"] == "no" for x in result),
                        "document_not_reachable": sum(x["quotation_in_document"].startswith("document") for x in result), "number_not_in_quotation": sum(not x["numbers_in_quotation"] for x in result),
                        "fields_wrong": sum(bool(x["fields"]) for x in result), "words": len(re.sub(r"(?m)^\|.*$", "", review).split())}}


if __name__ == "__main__":
    target = Path(sys.argv[1])
    outcome = check(target, Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    (target / "check.json").write_text(json.dumps(outcome, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(outcome["summary"]))
