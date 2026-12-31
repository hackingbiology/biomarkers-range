#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""The project explained, with its present state: how/index.html (Italian and English) and docs/HOW-IT-WORKS.md (English).

The words are in how/words.json. Every number and every table of values is taken from the data. ``--check`` for CI.
"""

import csv
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/hackingbiology/biomarkers-range"
TESTS = {"fasting-glucose": ("Glicemia a digiuno", "Fasting glucose"), "hba1c": ("Emoglobina glicata", "HbA1c"), "total-cholesterol": ("Colesterolo totale", "Total cholesterol"), "ldl-cholesterol": ("Colesterolo LDL", "LDL cholesterol"),
         "hdl-cholesterol": ("Colesterolo HDL", "HDL cholesterol"), "apob": ("ApoB", "ApoB"), "lipoprotein-a": ("Lp(a)", "Lp(a)"), "triglycerides": ("Trigliceridi", "Triglycerides"), "egfr": ("Funzione dei reni (eGFR)", "Kidney function (eGFR)"), "uacr": ("Albumina nelle urine", "Albumin in urine"),
         "creatinine": ("Creatinina", "Creatinine"), "ferritin": ("Ferritina", "Ferritin"), "hemoglobin": ("Emoglobina", "Haemoglobin"), "tsh": ("TSH", "TSH"), "vitamin-d": ("Vitamina D", "Vitamin D"),
         "vitamin-b12": ("Vitamina B12", "Vitamin B12"), "hs-crp": ("Proteina C reattiva (hs-CRP)", "hs-CRP"), "homocysteine": ("Omocisteina", "Homocysteine"),
         "uric-acid": ("Acido urico", "Uric acid"), "alt": ("ALT", "ALT"), "potassium": ("Potassio", "Potassium"), "calcium": ("Calcio", "Calcium"), "sodium": ("Sodio", "Sodium"), "platelets": ("Piastrine", "Platelets"),
         "psa-total": ("PSA", "PSA"), "igf-1": ("IGF-1", "IGF-1"), "total-testosterone": ("Testosterone totale", "Total testosterone")}
RARE = {("apob", "disease"): " (inherited disorders of blood fats)"}  # otherwise it would look like the limit of a common disease
ITALIAN = [(" to below ", " fino a meno di "), (" to ", "–"), (" or more", " o più"), ("inherited disorders of blood fats", "malattie ereditarie dei grassi"), ("earlier guidelines and consensus statements", "linee guida precedenti"), ("the classification papers it cites", "gli studi che cita"), ("international guidelines", "linee guida internazionali"), ("World Health Organization", "Organizzazione mondiale della sanità")]
PLACES = {"WORLD": ("Mondo", "World"), "INT": ("Mondo", "World"), "EU": ("Europa", "Europe"), "US": ("Stati Uniti", "United States"), "CN": ("Cina", "China"), "GB": ("Regno Unito", "United Kingdom"), "DE": ("Germania", "Germany"), "CA": ("Canada", "Canada"), "JP": ("Giappone", "Japan")}
NAMES = {"albumin": "albumina", "bilirubin": "bilirubina", "calcium": "calcio", "creatinine": "creatinina", "glucose": "glicemia", "hematocrit": "ematocrito", "hemoglobin": "emoglobina", "iron": "ferro", "lymphocytes": "linfociti", "magnesium": "magnesio",
         "mcv": "volume dei globuli rossi", "neutrophils": "neutrofili", "platelets": "piastrine", "potassium": "potassio", "rbc": "globuli rossi", "sodium": "sodio", "urea": "urea", "uric-acid": "acido urico", "wbc": "globuli bianchi"}


def load(name: str) -> object:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def reviews() -> dict[str, Path]:
    """The last full review of each test."""
    found: dict[str, Path] = {}
    for log in sorted((ROOT / "ai4l-biomarkers/creation").glob("*/*_full_*/log.json")):
        if "passed" in json.loads(log.read_text(encoding="utf-8")):  # a review still being written has no result yet
            found[log.parent.parent.name] = log.parent
    return found


def adult(row: dict) -> bool:
    """A limit for pregnancy, children or adolescents must not stand beside those of adults: here it would look like one of them."""
    text = re.sub(r"(?i)\b(non-?|not )(currently )?pregnant|without pregnancy|(outside|except|excluding)( of| in)? pregnancy|excluding [^,;.]*pregnant|excluding gestational[^,;.]*", "", f"{row.get('for_whom') or ''} {row.get('document') or ''}")
    if re.search(r"(?i)pregnan|gestation|trimester|newborn|neonat|infant|cord blood", text) or (row.get("age_to") and float(row["age_to"]) <= 19):
        return False
    return not re.search(r"(?i)child|adolescen|paediatric|pediatric", text) or bool(re.search(r"(?i)adult", text))


def limit(row: dict) -> str:
    low, high = row["low"], row["high"]
    row = row | {"unit": "" if row["unit"].startswith("not printed") else row["unit"]}
    if low and high:
        return f"{low}–{'<' if row['high_included'] is False else ''}{high} {row['unit']}"
    return f"{'≥' if row['low_included'] else '>'} {low} {row['unit']}" if low else f"{'≤' if row['high_included'] else '<'} {high} {row['unit']}"


def by_body() -> list[dict]:
    """What each body says on each test: steps already read (knowledge/stages.json) and limits of the reviews, societies and states only."""
    out: dict[tuple, dict] = {}

    def put(test: str, place: str, body: str, step: str, text: str, taken: str) -> None:
        cell = out.setdefault((test, place, body), {"test": test, "place": place, "body": body, "normal": [], "mild": [], "risk_factor": [], "disease": [], "from": ""})
        if step in cell and text not in cell[step]:
            cell[step].append(text)
        cell["from"] = cell["from"] or taken

    done, newest = reviews(), {}
    for test, folder in done.items():
        for r in json.loads((folder / "rows.json").read_text(encoding="utf-8"))["rows"]:
            if r["kind"] == "decision_limit" and (r["low"] or r["high"]) and adult(r) and r["issuer"] in ("society", "state", "international_body") and r["region"] in PLACES and r["step"] in ("normal", "mild", "risk_factor", "disease") and r["unit"] != "percentile":
                body = re.split(r", read through|, guideline of|, first auth| \(expert|, for the|, supported| of 2019", r["said_by"])[0]
                body = re.sub(r"\s*\([^()]*学[^()]*\)", "", body)
                newest[test, body] = max(newest.get((test, body), 0), int(r["year"] or 0))
                put(test, r["region"], body, r["step"], limit(r) + RARE.get((test, r["step"]), ""), re.split(r"[(,;]", r["relation"][8:])[0].strip() if r["relation"].startswith("adopts") else "")
    for cell in out.values():
        if newest.get((cell["test"], cell["body"])) and str(newest[cell["test"], cell["body"]]) not in cell["body"]:
            cell["body"] += f", {newest[cell['test'], cell['body']]}"
    stages = load("knowledge/stages.json")
    for r in stages["rows"]:
        s = stages["sources"][r["source"]]
        if r["test"] not in done and r["test"] in TESTS:
            value, *other = r["limit"].split(" (")
            put(r["test"], s["region"], f"{s['body']}, {s['year']}", {"high": "risk_factor"}.get(r["kind"], r["kind"]), f"{value} {r['unit']}" + "".join(f" ({o}" for o in other), "")
    order = list(PLACES)
    return sorted(out.values(), key=lambda c: (list(TESTS).index(c["test"]) if c["test"] in TESTS else 99, order.index(c["place"]), c["body"]))


def facts() -> dict[str, object]:
    catalog = load("catalog/catalog.json")
    rows = catalog if isinstance(catalog, list) else catalog["rows"]
    countries, comparison = [c for c in load("eu/countries.json") if c["group"] == "EU"], load("eu/comparison.json")
    diseases, stages = load("knowledge/diseases.json")["rows"], load("knowledge/stages.json")["rows"]
    done = {t: json.loads((f / "log.json").read_text(encoding="utf-8")) for t, f in reviews().items()}
    with (ROOT / "imports/evipedia-tests.csv").open(encoding="utf-8") as file:
        evipedia = sum(1 for _ in csv.DictReader(file))
    kinds = Counter(r["kind"] for r in rows)
    rounds = [log["rounds"][log.get("best_round", len(log["rounds"])) - 1] for log in done.values()]
    return {
        "catalog": len(rows), "catalog_tests": len({r["measure"] for r in rows}), "own": sum(r["through"] == "own" for r in rows), "measures": len(load("measures/measures.json")), "sources": len(load("inventory/inventory.json")),
        "eu_values": len(load("eu/values.json")), "comparisons": len(comparison), "list": sum(c["status"] == "list" for c in countries), "partial": sum(c["status"] == "partial" for c in countries),
        "study": sum(c["status"] == "study" for c in countries), "local": sum(c["status"] == "local" for c in countries), "none": sum(c["status"] == "none" for c in countries), "same": sum(c["same"] for c in comparison),
        "pairs": len(diseases), "bodies": len({b["name"] for r in diseases for b in r["bodies"]}), "links": sum(len(r["bodies"]) for r in diseases), "confirmed": sum(b["state"] == "confirmed" for r in diseases for b in r["bodies"]),
        "steps": len(stages), "evipedia": evipedia, "web": len(list(ROOT.glob("method/search/answers/*/*web*.json"))) + len(list(ROOT.glob("method/specific/answers/*/*_web_*.json"))),
        "memory": len(list(ROOT.glob("method/search/answers/*/*memory*.json"))) + len(list(ROOT.glob("method/specific/answers/*/*_memory_*.json"))) + len(list(ROOT.glob("method/direct/answers/*.json"))),
        "reviews": len(done), "review_rows": sum(r["check"]["rows"] for r in rounds), "review_proved": sum(r["check"]["proved_by_program"] for r in rounds), "usd": f"{sum(log['usd'] for log in done.values()):.0f}",
        "read": sum(bool(log["read_by_a_person"]) for log in done.values()), "passed": sum(bool(log["passed"]) for log in done.values()),
        **{f"k_{k}": kinds.get(k, 0) for k in ("reference_interval", "population_percentiles", "decision_limit", "optimal", "context_limit", "context_effect")},
    }


def tables(lang: int) -> dict[str, tuple[list[str], list[list[str]]]]:
    it = lang == 0

    def points(text: str) -> str:
        for english, italian in ITALIAN if it else []:
            text = text.replace(english, italian)
        return re.sub(r"(\d)\.(\d)", r"\1,\2", text) if it else text

    gaps = [[(NAMES[c["measure"]] if it else c["measure"].replace("-", " ")) + {"any": "", "male": ", uomini" if it else ", men", "female": ", donne" if it else ", women"}[c["sex"]], points(f"{c['low_from']} – {c['low_to']}"), points(f"{c['high_from']} – {c['high_to']}"), c["unit"], points(c["widest_gap_percent"]) + "%"]
            for c in load("eu/comparison.json")[:10]]
    origin: dict[str, list[str]] = {}
    for c in load("eu/countries.json"):
        if c["group"] == "EU" and c["from"]:
            origin.setdefault(c["from"], []).append((c["name_it"] if it else c["name"]) + (f" ({c['from_whom']})" if c["from_whom"] else ""))
    words = {"own": ("misurati sulla propria popolazione", "measured on the own population"), "routine": ("calcolati dai risultati dei laboratori", "computed from laboratory results"), "shared": ("studio comune di più Paesi", "study shared by several countries"),
             "compared": ("presi confrontandosi con altri Paesi", "taken by comparing with other countries"), "agreed": ("accordo fra esperti", "agreement among experts"), "literature": ("presi da libri e articoli", "taken from books and articles"),
             "laboratories": ("raccolti dai laboratori", "collected from laboratories"), "copied": ("copiati", "copied"), "not_stated": ("il documento non lo dice", "the document does not say")}
    bodies = [[TESTS[c["test"]][lang], PLACES[c["place"]][lang], c["body"], *("; ".join(points(x) for x in c[k]) or "—" for k in ("normal", "mild", "risk_factor", "disease")), points(c["from"]) or "—"] for c in by_body() if c["test"] in TESTS]
    runs = []
    for test, folder in reviews().items():
        log = json.loads((folder / "log.json").read_text(encoding="utf-8"))
        last = log["rounds"][log.get("best_round", len(log["rounds"])) - 1]
        runs.append([TESTS[test][lang], log["version"], str(last["check"]["rows"]), str(last["check"]["proved_by_program"]), f"{last['pass']} / {last['pass'] + last['na'] + len(last['fail'])}", str(last["false_rows"])])
    return {
        "bodies": (["Esame", "Dove", "Chi", "Normale", "Gradino lieve", "Fattore di rischio", "Malattia", "Preso da"] if it else ["Test", "Where", "Who", "Normal", "Mild step", "Risk factor", "Disease", "Taken from"], bodies),
        "gaps": (["Esame", "Limite basso", "Limite alto", "Unità", "Differenza massima"] if it else ["Test", "Lower limit", "Upper limit", "Unit", "Widest gap"], gaps),
        "origin": (["Origine", "Paesi"] if it else ["Origin", "Countries"], [[words[k][lang], ", ".join(v)] for k, v in origin.items()]),
        "runs": (["Esame", "Versione", "Valori", "Provati dal programma", "Punti superati", "Sbagliati alla fine"] if it else ["Test", "Version", "Values", "Proved by the program", "Points passed", "Wrong at the end"], runs),
    }


def fill(text: str, known: dict) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: str(known[m[1]]), text)


def inline(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(text, quote=False))
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m[2] if m[2].startswith("http") else "../" + m[2].removesuffix("index.html") if m[2].endswith("index.html") else REPO + "/blob/main/" + m[2]}">{m[1]}</a>', text)


def body(sections: list[dict], lang: int, known: dict) -> tuple[str, str]:
    """The same content as HTML and as Markdown."""
    ready, page, plain = tables(lang), [], []
    for s in sections:
        page.append(f'<section><h2>{inline(fill(s["title"][lang], known))}</h2>')
        plain.append(f"## {fill(s['title'][lang], known)}\n")
        for block in s["blocks"]:
            kind, value = next(iter(block.items()))
            if kind == "p":
                text = fill(value[lang], known)
                page.append(f"<p>{inline(text)}</p>")
                plain.append(text + "\n")
            elif kind in ("steps", "list"):
                tag = "ol" if kind == "steps" else "ul"
                items = [fill(i, known) for i in value[lang]]
                page.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
                plain.append("\n".join(f"{n}. {i}" if kind == "steps" else f"- {i}" for n, i in enumerate(items, 1)) + "\n")
            else:
                head, rows = ready[value] if kind == "data" else (value[lang][0], [[fill(c, known) for c in r] for r in value[lang][1:]])
                page.append('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{inline(h)}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")
                plain.append("\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(c.replace("|", "/") for c in r) + " |" for r in rows]) + "\n")
        page.append("</section>")
    return "\n".join(page), "\n".join(plain)


def main() -> int:
    words, known = load("how/words.json"), facts()
    parts = [body(words["sections"], lang, known) for lang in (0, 1)]
    head = [(inline(fill(words["title"][i], known)), inline(fill(words["lead"][i], known))) for i in (0, 1)]
    page = (ROOT / "how/template.html").read_text(encoding="utf-8")
    for i, code in enumerate(("it", "en")):
        page = page.replace("{{" + code + "}}", f"<header><h1>{head[i][0]}</h1><p>{head[i][1]}</p></header>\n{parts[i][0]}")
    text = f"# {fill(words['title'][1], known)}\n\n{fill(words['lead'][1], known)}\n\nWritten by `scripts/overview.py`; the same page, also in Italian: https://hackingbiology.github.io/biomarkers-range/how/\n\n{parts[1][1]}"
    text = re.sub(r"\]\((?!http)([^)]+)\)", r"](../\1)", text)
    files = {ROOT / "how/index.html": page, ROOT / "docs/HOW-IT-WORKS.md": text}
    if "--check" in sys.argv:
        old = [p.name for p, t in files.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        print("overview: " + ("not up to date: " + ", ".join(old) if old else "up to date"))
        return 1 if old else 0
    for path, content in files.items():
        path.write_text(content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
