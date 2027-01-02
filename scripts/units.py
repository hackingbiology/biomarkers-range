#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""One unit for each test, beside the printed one. ``--fetch`` takes the molar masses again from PubChem.

Only two kinds of conversion: a change of scale (g/L to mg/dL), and grams to moles with the molar mass of the named
substance. What needs an assumption on the test is not converted: Lp(a) between mg and nmol, HbA1c between scales.
"""

import json
import re
import sys
import urllib.request
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "measures/molar-masses.json"
PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{}/property/Title,MolecularFormula,MolecularWeight/JSON"
SUBSTANCES = {"cholesterol": 5997, "triolein": 5497163, "glucose": 5793, "creatinine": 588, "uric acid": 1175, "testosterone": 6013, "calcifediol": 5283731, "homocysteine": 91552, "calcium": 5460341}
# test: (common unit, substance or None). Triglycerides are a mixture: laboratories count them as triolein.
COMMON = {"total-cholesterol": ("mg/dL", "cholesterol"), "ldl-cholesterol": ("mg/dL", "cholesterol"), "hdl-cholesterol": ("mg/dL", "cholesterol"), "triglycerides": ("mg/dL", "triolein"), "fasting-glucose": ("mg/dL", "glucose"),
          "creatinine": ("mg/dL", "creatinine"), "uric-acid": ("mg/dL", "uric acid"), "total-testosterone": ("ng/dL", "testosterone"), "vitamin-d": ("ng/mL", "calcifediol"), "calcium": ("mg/dL", "calcium"), "homocysteine": ("µmol/L", "homocysteine"),
          "apob": ("mg/dL", None), "albumin": ("g/dL", None), "hemoglobin": ("g/L", None), "ferritin": ("µg/L", None), "psa-total": ("ng/mL", None), "hs-crp": ("mg/L", None)}
SCALE = {"": 0, "m": -3, "u": -6, "n": -9, "p": -12}
# DECISIONS D-34: the same unit written in another way. Each entry says for which measures it holds, the names, and the basis.
# A change of scale between two masses (mg/L and mg/dL) or two amounts (mmol/L and µmol/L) needs no entry: it is a power of ten.
SAME_UNIT = [
    {"for": {"property": "catalytic_activity"}, "names": ["U/L", "IU/L"],
     "basis": "for an enzyme, U and IU (international unit) name the same amount of catalytic activity; IU/L is the older spelling of U/L"},
    {"for": {"measure": "tsh"}, "names": ["mIU/L", "mU/L"],
     "basis": "for TSH both write thousandths of an international unit in a litre (DECISIONS D-34)"},
    {"for": {"measure": "egfr"}, "names": ["mL/min/1.73m²", "mL/min per 1.73 m2", "mL/min/1.73 m2", "mL/min per 1.73 m²"],
     "basis": "spellings of millilitres a minute for 1.73 square metres of body surface"},
    {"for": {"measure": "white-blood-cells"}, "names": ["10^3/µL", "10^9/L"],
     "basis": "equal by powers of ten: a microlitre is a millionth of a litre"},
]
# A second scale in which a source says the same statement again. It is accepted beside the first and never converted here.
SECOND_SCALE = {"hba1c": {"unit": "mmol/mol", "basis": "HbA1c in mmol/mol (IFCC) beside the same statement in % (NGSP) is the same value said twice (DECISIONS D-34)"}}
WORDS = [("micromoles", "umol"), ("micromol", "umol"), ("micrograms", "ug"), ("milligrams", "mg"), ("nanograms", "ng"), ("grams", "g"), ("deciliter", "dl"), ("decilitre", "dl"), ("millilitre", "ml"), ("milliliter", "ml"), ("litre", "l"), ("liter", "l"), ("μ", "u"), ("µ", "u"), ("mcg", "ug"), (" per ", "/")]


def parts(unit: str) -> tuple[int, str] | None:
    """Power of ten to the litre, and 'g' or 'mol'. None when the unit is not a plain concentration."""
    text = unit.lower()
    for word, short in WORDS:
        text = text.replace(word, short)
    found = re.fullmatch(r"([munp]?)(g|mol)/([dm]?)l", text.strip().replace(" ", ""))
    return (SCALE[found[1]] - {"": 0, "d": -1, "m": -3}[found[3]], found[2]) if found else None


def common(test: str, value: str | None, unit: str | None, masses: dict) -> str | None:
    """The value in the common unit of the test, rounded to three figures; None if it is printed so already or cannot be converted."""
    if test not in COMMON or value is None or not unit:
        return None
    target, substance = COMMON[test]
    have, want = parts(unit), parts(target)
    if not have or have == want or not re.fullmatch(r"\d+(\.\d+)?", str(value).replace(",", "")):
        return None
    number = Decimal(str(value).replace(",", "")) * Decimal(10) ** (have[0] - want[0])
    if have[1] != want[1]:
        if not substance:
            return None
        mass = Decimal(masses[substance]["molar_mass"])
        number = number * mass if have[1] == "mol" else number / mass
    return f"{number.quantize(Decimal(1).scaleb(max(number.adjusted() - 2, -3) if number.adjusted() < 2 else 0)).normalize():f}"


def masses() -> dict:
    return json.loads(FILE.read_text(encoding="utf-8"))


def fetch() -> None:
    out = {}
    for name, cid in SUBSTANCES.items():
        with urllib.request.urlopen(PUBCHEM.format(cid), timeout=30) as answer:
            found = json.load(answer)["PropertyTable"]["Properties"][0]
        out[name] = {"title": found["Title"], "formula": found["MolecularFormula"], "molar_mass": found["MolecularWeight"], "source": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}"}
        print(name, found)
    FILE.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    known = masses()
    # well-known pairs printed by the guidelines themselves: the program must find them again
    for test, value, unit, expected in (("fasting-glucose", "7.0", "mmol/L", "126"), ("total-cholesterol", "5.2", "mmol/L", "201"), ("triglycerides", "1.7", "mmol/L", "151"), ("uric-acid", "420", "μmol/L", "7.06"),
                                        ("vitamin-d", "50", "nmol/L", "20"), ("total-testosterone", "12", "nmol/L", "346"), ("apob", "1.0", "g/L", "100"), ("hemoglobin", "13", "g/dL", "130"), ("albumin", "40", "g/L", "4"), ("creatinine", "90", "micromol/litre", "1.02")):
        got = common(test, value, unit, known)
        if got != expected:
            sys.exit(f"units: {test} {value} {unit} gives {got}, not {expected}")
    print("units: 10 known pairs found again")
