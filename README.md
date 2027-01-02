# Biomarkers Range

**An open, reproducible database of reference and optimal values: who says so, for whom, and in which situation.**

A laboratory report prints one range. Behind it there are many: official standards that differ by country, limits that name a disease, values that researchers link to a longer life, goals that experts defend. This project puts them side by side, by sex, age and situation, and lets anybody take each number again from its source.

This is the part of [biohack.it](https://biohack.it) that deals with values. On biohack.it a person writes down what they take and do, measures the effect and shares it ([code](https://github.com/hackingbiology/biohackit)); here we find out what each measure is compared with. Anyone else can use the catalog too. The work on both is told, day by day, in one [dev log](https://biohack.it/log/).

**We do not choose the numbers. We choose a [method](docs/METHOD.md), declared before looking at them. For one exact question (a marker, a kind of value, a region, a sex) it names the values of one source, or says why it cannot.** Every claim of every source stays beside it, with the place in the document where a program finds the number again.

> **Not medical advice.** Nothing here is clinically validated. Values are found and checked by a program in the original document. People review the method, not each value.

[Public site](https://hackingbiology.github.io/biomarkers-range/) · [Where we are: the dashboards](https://hackingbiology.github.io/biomarkers-range/dash/) · [The file for biohack.it](export/biohackit/README.md) · [Requirements](docs/REQUIREMENTS.md) · [Decisions](docs/DECISIONS.md) · [How it works, present state](docs/HOW-IT-WORKS.md) · [The first catalog](catalog/README.md) · [CSV](catalog/catalog.csv) · [JSON](catalog/catalog.json) · [European Union, country by country](eu/README.md) · [Inventory of sources](inventory/README.md) · [Services that sell blood tests, and where their values come from](market/README.md) · [Method](docs/METHOD.md) · [Goals](docs/GOALS.md) · [Roadmap](docs/ROADMAP.md) · [Rules of reproducibility](docs/REPRODUCIBILITY.md) · [AI for Longevity Biomarkers](docs/ai4l-biomarkers.md) · [State of the art](docs/state-of-the-art.md)

## Today
Counted from the data by a program at each build.

<!-- today: written by scripts/roadmap.py -->
| | |
|---|---|
| Measures listed | 224; the first set worked on is 20 blood and urine markers |
| Stored values | 1,679, each one claim of one source for one group of people |
| Found again by a program in the original document | 252, from 31 documents |
| Taken from other open projects, original not read yet | 1,407; they are shown and answer no question |
| First set: markers with an answer in at least one region | 16 of 20 |
| First set: marker and region | 14 with an answer, 14 with an answer that has a condition, 1 where sources disagree, 51 with nothing yet, of 80 |
| Read a second time by an independent AI | 196 of 252 values found by the program |
| The method | rules 2.7-draft, not signed by a person yet. People review the method, not each value |
| Regions asked | World, Europe, United States, China |
<!-- end of today -->

## Three voices, never mixed
| Voice | Who |
|---|---|
| **Official** | health authorities, standards, guidelines of medical societies |
| **Research** | studies on mortality and disease, health surveys |
| **Named experts** | what a person states in their own pages, with the name |

Reference laboratories are shown apart. Commercial and functional medicine lists stay in the data, marked, and are never exported. A voice says who speaks; it is not a score.

## Nine kinds of value
One kind is never used in place of another. For the first four the rules give an answer for an exact question; the others are shown side by side, each with who states it.

| Kind | It answers |
|---|---|
| `reference_interval` | where does the central part of a defined reference population fall? |
| `decision_limit` | from which value is a disease, or a step before it, named? |
| `therapeutic_target` | which goal does a guideline give to a treated person or a risk group? |
| `critical_limit` | which value asks for urgent action? |
| `population_percentiles` | where do the people of a survey fall? |
| `context_limit` | what holds only with a medicine, a condition, a state? |
| `analytical_range` | what can the method measure? |
| `outcome_association` | which band does a study link with the lowest rate of an outcome? |
| `stated_optimal` | which value does a named person or body hold to be best? There can be several |

## The answers
| Answer | Means |
|---|---|
| Result | a program found the numbers in the original document of a guideline, a standard or a harmonised study, and every rule passes |
| Result with a condition | the same, and the document leaves something unsaid (for which people, which ages, which material): the condition is written beside the value and nothing is filled in |
| Sources disagree | documents that pass put a value on different sides: both are shown, none is chosen |
| No result yet | nothing passes; the reason is written for each stored value |

## Do it again yourself
Python 3.11 or later, `pdftotext` (poppler-utils), no other dependency.

    git clone https://github.com/hackingbiology/biomarkers-range && cd biomarkers-range
    python3 scripts/migrate.py --fetch
    make all && make check && git diff --exit-code

The first command downloads one open file (LifeFrom lab-reference-ranges at its fixed version). `make all` validates the data, runs the tests, builds the release (SQLite, CSV, JSONL and a manifest in `build/release/`), and writes the dashboards and the file for biohack.it, with no network. `make check` builds twice and compares. No difference means that you got the same result as us. `make fetch` and `python3 scripts/extract.py --check` download the sources again and find every number again at its place; they need the network and are not part of a build.

## Built on the work of others
- [Longevity Ranges](https://github.com/Biokub/longevity-ranges) by Biokub, CC BY 4.0: 324 rows
- [NHANES Lab Percentiles](https://github.com/caraulani/nhanes-lab-percentiles) by LifeFrom, from public data of the US CDC, CC BY 4.0: 573 rows
- [Lab Reference Ranges](https://github.com/caraulani/lab-reference-ranges) by LifeFrom, CC BY 4.0: 510 rows
- The Knowledge Base v0.3 on reference ranges, kept as received in [`research/`](research/README.md): the requirements rest on it
- [AI4L](https://github.com/forever-healthy/AI4L) by Forever Healthy, MIT: the method of the [measure review](method/README.md)
- LOINC codes: this material contains content from LOINC (https://loinc.org), copyright Regenstrief Institute, Inc., available at no cost under the licence at https://loinc.org/license

Each keeps its licence. Errors we find go back to the authors.

## Licence
Code: AGPL-3.0-or-later. Our selection and rows: [CC BY 4.0](LICENSE-DATA). Quotations belong to their authors. Copyright (C) 2026 Associazione Hacking Biology. Used first by [biohack.it](https://github.com/hackingbiology/biohackit).
