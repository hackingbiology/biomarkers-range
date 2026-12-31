#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Write inventory/README.md from inventory/inventory.json. ``--check`` for CI."""

import json
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "inventory"
TITLES = {"institutions": "Institutions", "guidelines": "Guidelines", "open data": "Open data", "software": "Software", "named experts": "Named experts", "left out": "Not sources"}


def main() -> int:
    items = json.loads((FOLDER / "inventory.json").read_text(encoding="utf-8"))
    out = ["# Inventory", "", f"Everything we found, used or not, with the reason: {len(items)} entries. Written by `scripts/inventory.py` from `inventory.json`.", "",
           "**In use now: " + ", ".join(i["name"] for i in items if i["use"] == "in use") + ".**", "",
           "**Read** says how far we went: `file`, `code`, `data`, `docs` or `page` mean that we opened it; `summary` means that we only saw it in the summary of a search.", ""]
    for group, title in TITLES.items():
        out += [f"## {title}", ""]
        if group == "institutions":
            out += ["**Who gives official intervals?** Few. China has national standards. The Nordic countries, the United Kingdom, Japan and Australia have common intervals agreed by their laboratory societies, for a part of the tests. "
                    "The United States leave them to each laboratory by law. For the European Union there is no list: [country by country](../eu/README.md). For the world the IFCC is building one.", ""]
        out += ["| Name | Do we use it? | What it holds | For us | Against, limits | By, where | Terms | Read, version |", "|---|---|---|---|---|---|---|---|"]
        for i in (i for i in items if i["group"] == group):
            out.append(f"| [{i['name']}]({i['url']}) | **{i['use']}**: {i['why']} | {i['holds']} | {i['pros']} | {i['cons']} | {i['by']}; {i['where']} | {i['terms']} | {i['read']}, {i['version'] or 'no version'} |")
        out.append("")
    text, path = "\n".join(out), FOLDER / "README.md"
    if "--check" in sys.argv:
        return 0 if path.exists() and path.read_text(encoding="utf-8") == text else 1
    path.write_text(text, encoding="utf-8")
    print(f"{len(items)} entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
