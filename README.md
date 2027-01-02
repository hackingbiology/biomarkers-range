# Biomarkers Range

**An open, reproducible catalog of reference and optimal values: who says so, for whom, and in which situation.**

A laboratory report prints one range. Behind it there are many: official standards that differ by country, limits that name a disease, values that researchers link to a longer life, goals that experts defend. This project puts them side by side, by sex, age and situation, and lets anybody take each number again from its source.

This is the part of [biohack.it](https://biohack.it) that deals with values. On biohack.it a person writes down what they take and do, measures the effect and shares it ([code](https://github.com/hackingbiology/biohackit)); here we find out what each measure is compared with. Anyone else can use the catalog too. The work on both is told, day by day, in one [dev log](https://biohack.it/log/).

**We do not choose the numbers. We choose a [method](docs/METHOD.md), declared before looking at them, and each row says which rules brought it here.**

> **Not medical advice.** First days of the project: nothing has been reviewed by a person with medical training yet. Rows say `draft` or `imported`.

[Public site](https://hackingbiology.github.io/biomarkers-range/) · [How it works, present state](docs/HOW-IT-WORKS.md) · [Browse the catalog](catalog/README.md) · [CSV](catalog/catalog.csv) · [JSON](catalog/catalog.json) · [European Union, country by country](eu/README.md) · [Inventory of sources](inventory/README.md) · [Services that sell blood tests, and where their values come from](market/README.md) · [Method](docs/METHOD.md) · [Goals](docs/GOALS.md) · [Roadmap](docs/ROADMAP.md) · [Rules of reproducibility](docs/REPRODUCIBILITY.md) · [AI for Longevity Biomarkers](docs/ai4l-biomarkers.md) · [State of the art](docs/state-of-the-art.md)

## Today
| | |
|---|---|
| Measures listed | 185: blood, urine, saliva, body, bone density, function, sleep, vital signs, vascular, epigenetic, glycan |
| Measures with at least one row | 174 |
| Rows | 912: 897 from other open projects, 15 of our own |
| Of our own rows, taken from the source by a program | 13 of 15; the other 2 are on a scanned page |
| Regions | United States, Europe, China, international |

## Three voices, never mixed
| Voice | Who |
|---|---|
| **Official** | health authorities, standards, guidelines of medical societies |
| **Research** | studies on mortality and disease, health surveys |
| **Named experts** | what a person states in their own pages, with the name |

Reference laboratories are shown apart. Commercial and functional medicine lists stay in the data, marked, and are not shown.

## Five kinds of value
| Kind | It answers |
|---|---|
| `reference_interval` | where do 95 in 100 healthy people fall? |
| `population_percentiles` | where do the people of a country fall? |
| `decision_limit` | from which value is a disease named, or an action taken? |
| `optimal` | which value does somebody hold to be best? There can be several |
| `context_limit` | what changes with a disease or a medicine? |

## Do it again yourself
Python 3.11 or later, `pdftotext` (poppler-utils), no other dependency.

    git clone https://github.com/hackingbiology/biomarkers-range && cd biomarkers-range
    make all && git diff --exit-code

`make all` downloads the imported projects at their fixed version, downloads every source, extracts our numbers from it, and writes the catalog. No difference means that you got the same result as us.

## Built on the work of others
- [Longevity Ranges](https://github.com/Biokub/longevity-ranges) by Biokub, CC BY 4.0: 324 rows
- [NHANES Lab Percentiles](https://github.com/caraulani/nhanes-lab-percentiles) by LifeFrom, from public data of the US CDC, CC BY 4.0: 573 rows
- [AI4L](https://github.com/forever-healthy/AI4L) by Forever Healthy, MIT: the method of the [measure review](method/README.md)
- LOINC codes: this material contains content from LOINC (https://loinc.org), copyright Regenstrief Institute, Inc., available at no cost under the licence at https://loinc.org/license

Each keeps its licence. Errors we find go back to the authors.

## Licence
Code: AGPL-3.0-or-later. Our selection and rows: [CC BY 4.0](LICENSE-DATA). Quotations belong to their authors. Copyright (C) 2026 Associazione Hacking Biology. Used first by [biohack.it](https://github.com/hackingbiology/biohackit).
