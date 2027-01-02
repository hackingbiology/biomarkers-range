# Plan of implementation

Ticket [#13](https://github.com/hackingbiology/biomarkers-range/issues/13). How the [requirements](REQUIREMENTS.md) are built, in work packages that several engineers do at the same time without touching the same file. The choices are in [DECISIONS](DECISIONS.md). No dates: the order and the present state count.

## Present state

| Piece | State |
|---|---|
| Knowledge Base imported, prototype run again | done |
| Requirements, decisions, this plan | written; the work goes on with the defaults of REQUIREMENTS section 10 |
| Schemas in `schema/`, one invented example each | written; the examples are valid, and a broken copy of each is refused. Added since: `audit` (a remark of a second reading) |
| Rules `method/rules-v2.json` | a draft with a version and the list of its changes; not signed by a person |
| A. Core: `brlib`, `validate`, `build_db`, `diff`, `explain` | written, with tests |
| B. Migration of the first catalog and of LifeFrom | done: every old row is one stored value, none lost |
| C. Sources read in the original | `extract.py` written; the documents read are listed on the dashboard "Sources"; the searches without a result are written in `data/searches.jsonl` |
| D. Published methods | written; runs are stored and shown, none decides, no method is approved |
| E. Gates and decisions | written: full answers, answers with a condition, answers by situation, conflicts; one signature on the method instead of one on each value |
| F. Coverage and dashboards | written; `dash/` is part of the site |
| G. File for biohack.it | written with its contract; the changes needed in biohack.it are in the contract and in an issue there |
| H. Dossier for an AI, leads | written; no model is run by a program. A second reading writes its remarks in `data/audits/` |
| I. Makefile, checks on every push, documents, roadmap | written; the state in `docs/ROADMAP.md` and in `README.md` is counted by `scripts/roadmap.py` |
| The numbers of today | on the [dashboards](../dash/index.html) and in the [roadmap](ROADMAP.md), counted at each build; none is typed here |

| Second reading by an independent AI | done once on the rows read in the original: the numbers, units and signs were right; the conditions printed around them were missing. Each row now says what its limit is for and carries those conditions, read again in the document |

Where a package below says something that a later decision changed, [DECISIONS](DECISIONS.md) D-26 to D-40 and [REQUIREMENTS](REQUIREMENTS.md) say what holds now.

## Rules for every package

- Python 3.11 or later, standard library, `sqlite3`, `pdftotext`. No other dependency.
- Every program has `--check`: it writes nothing and exits 1 when a generated file is old or a rule is broken.
- Tests are `unittest` files under `tests/`, run with `python3 -m unittest discover -s tests`. Test data are invented and look invented: "Marker B", "Standard A", `0000-0`. A test that cannot fail does not count: each has a fixture that makes it fail.
- No number is typed by a person or by an AI into `data/evidence/`. A row enters through a program that reads a file with a fixed hash.
- A package edits only the files it owns. What it needs from another package it reads through the interface below.
- One GitHub issue for each package, opened before starting, that names #13. Commits name it.
- No AI batch and no agents in parallel without the owner's yes (given on 2 January 2027 for ticket #13 only).

## The folders

```
schema/                    shapes (frozen by this plan; a change goes through an issue)
data/measures.jsonl        B
data/sources/legacy.jsonl      B      data/sources/primary.jsonl      C
data/artifacts/legacy.jsonl    B      data/artifacts/primary.jsonl    C
data/cohorts/legacy.jsonl      B      data/cohorts/primary.jsonl      C
data/evidence/legacy/*.jsonl   B      data/evidence/primary/<source>.jsonl   C
data/extraction/<source>.json  C      what to read where (the input of extract.py)
data/searches.jsonl        C
data/scopes.jsonl          E
data/audits/<source>.jsonl remarks of a second reading; they can stop a value, never admit one
method/signoffs.jsonl      the signature of a named person on one version of the method (empty today)
method/rules-v2.json       frozen by this plan
method/reason-codes.json, method/reviewers.json   E
method/partition/registry.json   D
method/ask/                H
scripts/                   one file for each program, see the packages
tests/                     one file and one fixture folder for each package
build/                     generated, not committed
dash/                      generated, committed, part of the site
export/biohackit/          generated, committed
```

A source record lives in one file only. Package C adds artifacts and evidence for a source of package B in its own files, by the id.

## The shared interface

`scripts/brlib.py`, owned by package A. Package A delivers it first, with these exact names, so that every other package can start against it.

| Name | What it does |
|---|---|
| `ROOT` | the folder of the repository |
| `load(kind)` | all records of `measures`, `sources`, `artifacts`, `cohorts`, `evidence`, `searches`, `scopes` or `audits`, from every file of that kind under `data/`, sorted by `id` (evidence by `id`, `revision`) |
| `current(evidence)` | for each id, the highest revision whose status is not `superseded` |
| `read_jsonl(path)`, `write_jsonl(path, records, schema_name)` | one record for each line; keys in the order of `required` in the schema; sorted; `json.dumps(record, ensure_ascii=False)`; line feed |
| `errors(record, schema_name)` | list of messages; empty when the record is valid. Knows the keywords listed in DECISIONS D-14 |
| `digest(records)` | SHA-256 of the canonical lines |
| `sha256_file(path)`, `sha256_text(text)` | hashes; `sha256_text` first makes each run of white space one space |
| `D(text)` | `Decimal`, never a float |
| `index(records)` | dictionary by id |

Files that programs pass to each other, all JSONL with the schema named:

| File | Written by | Schema | Read by |
|---|---|---|---|
| `build/runs.jsonl` | `compare.py` (D) | `statistical_run` | `decide.py`, `build_db.py`, `dossier.py` |
| `build/decisions.jsonl` | `decide.py` (E) | `decision` | `coverage.py`, `build_db.py`, `export_biohackit.py`, `dossier.py` |
| `build/coverage.json` | `coverage.py` (F) | shape below | `build_db.py`, `dashboards.py`, `roadmap.py` |
| `build/release/` | `build_db.py` (A) | manifest below | `diff.py`, `explain.py`, `dashboards.py` |

Order of `make build`: `validate` → `compare` → `decide` → `coverage` → `build_db`. Each step reads only `data/`, `method/`, `measures/`, `schema/` and the files of the steps before.

### Checks X1 to X13

Run by `scripts/validate.py` after the schema. Each has a fixture that breaks it.

| # | Check |
|---|---|
| X1 | ids are unique within a kind; every reference resolves: evidence to measure, source, artifact, cohort and stratum; artifact and cohort to source; a scope to its measure; a remark of a second reading to its evidence row and revision; a summary or a copy to the source it is of |
| X2 | each file, written again by `write_jsonl`, has the same bytes |
| X3 | bounds: `low` is below `high` when both are set; `form` agrees with the bounds that are null; a set bound has its `_included` flag, or the row has the reason `BOUND_INCLUSION_UNKNOWN` |
| X4 | status `machine_verified`: `artifact_id`, `locator` and `verification` are set, and `verification.artifact_sha256` equals the hash of the artifact |
| X5 | status `contested`: `reasons` is not empty. No row is reviewed by a person: `human_review` is always null |
| X6 | a source of type `named_person` gives only `stated_optimal`; every `stated_optimal` has `stated_by` |
| X7 | a source of type `population_survey` gives only `population_percentiles`; a `commercial_list` has the voice `commercial` |
| X8 | `quote` is set only when `rights.quote_allowed`; `committed` is true only when `rights.redistribution` is `open` |
| X9 | a derived row has exactly one parent, a factor and its source; the parent is not of a measure in `never_convert_to` |
| X10 | age: state `stated` has `from` or `to`, and a unit; the other states have both null |
| X11 | each panel of `measures/panels.json` names measures that exist and carry that panel; the panel `lipids` holds `apob` and `lipoprotein-a`; the first set is the list of `measures/priorities.json` |
| X12 | every reason code used in `data/` and `build/` is in `method/reason-codes.json`; no id under `tests/` is an id of `data/` |
| X13 | the words of a context and of a use note hold no negation; a note `only_for` or `not_for` says of what; a row whose purpose was not read has no notes. A verified row has a purpose (X4) |

## The packages

| | Package | Can start | Needs first |
|---|---|---|---|
| A | Core: canonical files, validation, release, diff, explain | now | — |
| B | Migration of the old catalog and of LifeFrom | now | `brlib` names (this page) |
| C | Primary sources of the first set | now | `brlib` names |
| D | Published methods | now | — |
| E | Gates and decisions | now, on invented fixtures | B or C for real data |
| F | Coverage and dashboards | now, on the invented release of A's fixtures | E for real numbers |
| G | Export for biohack.it | now, on fixtures | E for real rows |
| H | AI dossiers | after A | E for decisions in the dossier |
| I | Documents, roadmap, Makefile, CI | Makefile and CI now; documents last | all |

### A. Core

**Inputs.** `schema/`, this page.
**Owns.** `scripts/brlib.py`, `scripts/validate.py`, `scripts/build_db.py`, `scripts/diff.py`, `scripts/explain.py`, `tests/test_schema.py`, `tests/test_validate.py`, `tests/test_build.py`, `tests/test_diff.py`, `tests/test_explain.py`, `tests/fixtures/core/` (a small invented dataset and the release built from it, which F, G and H also read).
**Interface.**
- `validate.py [--data DIR]`: schema, then X1 to X13. One line for each problem: file, id, check, words. Exit 1 when any.
- `build_db.py --out build/release [--release 0.1.0]`: writes
  - `reference.sqlite` with the tables `measure`, `source`, `artifact`, `cohort`, `stratum`, `evidence`, `search`, `decision`, `candidate`, `run`, `manifest`. A column for each scalar field of the schema, same name. `age` is the columns `age_state`, `age_from`, `age_from_included`, `age_to`, `age_to_included`, `age_unit`. Lists and other objects are one column of JSON text. Rows inserted in the order of `load`. Foreign keys on. Views: `v_first_set` (evidence of the first set with source and status), `v_decision` (decision with its chosen rows).
  - `evidence.csv`, `decisions.csv`: the same columns, for people who do not program.
  - `decisions.jsonl`, `runs.jsonl`, `coverage.json`: copies of the build files.
  - `manifest.json`: `release`, `schema_version`, `rules_version`, `rules_sha256`, `inputs` (path and SHA-256 of every file read), `tables` (name, rows, digest), `files` (name and SHA-256 of every other file of the release), `tools` (`python`, `sqlite`, `pdftotext`). No time, no own hash.
- `build_db.py --check-twice`: builds in two empty temporary folders and compares table digests and the bytes of every JSONL and CSV; prints whether the SQLite bytes are equal.
- `diff.py OLD NEW --out build/release`: `changes.jsonl` (schema `change`) and `changes.md`. OLD and NEW are release folders.
- `explain.py MEASURE --kind K --region R --sex S [--age N] [--release DIR]`: text on standard output, from the release only.
**Tests.** FR-1 to FR-8: the examples of `schema/examples/` pass and their mutated copies fail; the eleven faults of FR-3; two builds equal; a build module that imports `datetime`, `time`, `random`, `urllib` or `socket` fails the test; diff finds a corrected bound, a withdrawn source and a changed rule, and nothing else.
**Done when.** `make validate test check` passes on the fixture dataset and on an empty `data/`.

### B. Migration

**Inputs.** `catalog/catalog.json`, `rows/`, `sources/`, `measures/`, `imports/` at the present commit; LifeFrom `data/ranges.csv` at commit `4fda6882f47343fb9df2f34bf77a6a69262f642e` (SHA-256 `0dfda7c5…13f2`, added to `imports/PINS.json`); `knowledge/stages.json`; the mapping of the prototype in `research/kb-v0.3/pipeline/prototype/build_evidence.py`, as a lead.
**Owns.** `scripts/migrate.py`, `data/measures.jsonl`, `data/sources/legacy.jsonl`, `data/artifacts/legacy.jsonl`, `data/cohorts/legacy.jsonl`, `data/evidence/legacy/{own,longevity-ranges,nhanes-lab-percentiles,lifefrom-ri,stages}.jsonl`, `measures/priorities.json` (adds `first_set`), `imports/PINS.json` (adds LifeFrom), `docs/migration-report.md` (generated), `tests/test_migrate.py`.
**Interface.** `migrate.py` writes all its files again from the inputs; `--check` fails when they differ. Rules of mapping, all by program:
- id: `<measure>.<source>.<kind short>.<stratum>`; `legacy_id` is the old row id, or the SHA-256 of the raw row for an import.
- status: `imported_unverified`, except the 13 rows that `scripts/sources.py` proves, which are `machine_verified` once package C's `extract.py` proves them with a locator. Until then they carry the reason `LOCATOR_TO_BE_WRITTEN`.
- the two rows on a scanned page: `locator.type` `scanned_page`, reason `SCANNED_PAGE_ONE_READER`.
- a missing age becomes `not_reported`, never adult. A sex `any` becomes `all` only for an own row whose source says so; for an import it becomes `not_reported` with the old word kept in the report.
- kind: by the table `kind_migration` of the rules. `optimal` maps by the type of the source; what the program cannot tell stays `stated_optimal` with `KIND_TO_BE_READ`.
- the 51 rows whose bound was derived from the quotation: `derivation.type` `read_from_quotation`, reason `BOUND_DERIVED_FROM_QUOTATION`.
- voice `commercial` is kept. Sources of imports whose words name several works get one source record each time the words are the same, and the cluster of the import.
- LifeFrom measures outside the first set keep an id with the prefix `lifefrom-` until a person maps them; they are not measures of the catalog.
- `measures.jsonl`: old fields, plus `property` and `specimen` read from the imported LOINC parts when biohack.it's release is at hand, otherwise `unknown`; `ucum` from `scripts/units.py`; `panel` from `measures/panels.json`; `never_convert_to` for the two Lp(a) measures.
**Tests.** O9: 912 and 510 rows each map to one record or one line of the report. No record has status above `imported_unverified` without a verification. Every step of `knowledge/stages.json` with a source has a record with `stage`.
**Done when.** `migrate.py --check` and `validate.py` pass; the report gives, for each old state and kind, how many rows went where.

### C. Primary sources of the first set

**Inputs.** The table of sources below; `research/kb-v0.3/pipeline/source_registry.csv`; the existing `scripts/sources.py`.
**Owns.** `scripts/extract.py`, `data/sources/primary.jsonl`, `data/artifacts/primary.jsonl`, `data/cohorts/primary.jsonl`, `data/extraction/<source>.json`, `data/evidence/primary/<source>.jsonl`, `data/searches.jsonl`, `tests/test_extract.py`, `tests/fixtures/extract/`.
**Interface.**
- `data/extraction/<source>.json` is written by a person or proposed by an AI. It holds no value: for each row to read it gives the evidence id, the measure, the stratum, the kind and the locator. Shape: `{"source_id", "artifact_id", "rows": [{"id", "measure_id", "stratum_id", "kind", "kind_source_label", "unit", "sex", "age", "context", "stage", "stated_by", "endpoint", "locator"}]}`.
- `extract.py fetch [SOURCE]`: downloads into `.cache/`, writes or checks the artifact record (hash, bytes, day, text hash, tool version). Network. Never in a build.
- `extract.py read [SOURCE]`: reads the cached artifact at each locator, takes `low` and `high` **from the file**, and writes `data/evidence/primary/<source>.jsonl` with status `machine_verified` and `verification`. When a locator finds nothing, or finds two places, the row is not written and the program says so.
- `extract.py --check [--cached]`: reads again and compares with the stored rows (O5). This replaces `scripts/sources.py`, which stays until package B's 13 rows have locators.
- Locator types: `xml_cell` (table id, row key, column key in JATS XML), `csv_row`, `json_path`, `pdf_cell` (page, then a pattern anchored on the words of the row and of the column in `pdftotext -layout`), `pdf_text`, `html_text`, `scanned_page` (no reading by program; needs two readers and stays `imported_unverified` until then).
- A locator must find exactly one place. The pattern must hold at least one word of the row header and one of the column header or of the table title.
- Each row of an extraction file says `purpose` (what the document uses the limit for) and `use_notes` (the conditions printed around the number, each with its type, its words and a locator that finds them again), also as an empty list. A row without them is refused. The words of a context and of a note are positive; `negated`, or the type `not_for`, says no. An age that the document gives in completed years has the unit `completed_years`. A report of bodies of two regions has `issuer_region` `JOINT` and its regions in `jurisdiction`.
**Tests.** Invented files: a PDF text with two rows that hold the same numbers in the next cell (must refuse the wrong one), an XML table, a changed file (stale hash), a truncated file, `>` against `≥`, a missing lower bound, mixed units in one table.
**Done when.** For each marker of the first set and each region, `data/searches.jsonl` says `found`, `not_found` or `not_reachable`; every `found` has rows that `extract.py --check` proves.

**Sources: what we checked on 2 January 2027.** "Reachable" means that a program on this server got the file. Nothing below is promised beyond what the column says.

| Source | Region | Reachable | Terms | Markers of the first set it may hold | State |
|---|---|---|---|---|---|
| China, cardiometabolic study 2024 (PMC10904295, DOI 10.21037/cdt-23-369) | CN | yes: full text XML at Europe PMC, tables 4 to 6 as cells (analyte, area, sex, age, N, lower, upper) | CC BY-NC-ND: numbers and locator | lipids, ApoB, Lp(a), glucose: to confirm cell by cell, with units and assay | ready to read |
| China, national standard WS/T 461—2024 (NHC) | CN | yes: PDF with text, section 8.2 | official standard, public file | HbA1c: 4.0% to 6.0%, "according to DCCT and other studies" | ready; it is an interval from the literature, say so in the cohort |
| China, WS/T 404.5—2015, 404.9—2026, 405—2012 | CN | already in `sources/china.json` | official standard | creatinine, CRP (is it high-sensitivity? to read), blood count (scanned page) | in the old catalog |
| China, WS/T 404 parts 1 and 2 (enzymes, proteins) | CN | address not found yet | official standard | ALT, GGT, albumin | to search on the NHC site, in Chinese |
| China, multicentre study 2016 (PMC4782874) | CN | the XML at Europe PMC has no tables; PDF to try | CC BY-ND | ALT, GGT, albumin, lipids, glucose: to confirm | tables may be images: then two readers |
| NORIP 2004, main paper (DOI 10.1080/00365510410006324) | EU (Nordic) | the journal is not open; the project's own files on `nyenga.net` are reachable and already used for two rows | facts and locator | to read in the file: which of ALT, GGT, albumin, lipids, glucose it holds | partly in the old catalog |
| NORIP haematology 2004 | EU (Nordic) | yes, already in `sources/europe.json` | facts and locator | hemoglobin, white blood cells, RDW: to read | in the old catalog for hematocrit |
| KDIGO 2024 CKD guideline | WORLD | yes: PDF | to read in the document | eGFR and albumin-to-creatinine categories: decision limits with steps | ready to read |
| WHO ferritin guideline, summary | WORLD | yes: PDF | to read | ferritin: decision limit | ready to read |
| ESC/EAS 2019 dyslipidaemia guideline (copy on the EAS site) | EU | yes: PDF | facts and locator | lipids, ApoB, Lp(a): goals by risk group (`therapeutic_target`) | ready to read |
| ADA Standards of Care, diagnosis | US | already in `sources/us.json` | — | HbA1c, fasting glucose: decision limits with steps | in the old catalog |
| NIH ODS vitamin D fact sheet | US | answered 403 to our program | work of the US government | vitamin D | try a mirror or the Internet Archive; else `not_reachable` |
| IFCC global study 2017, parts 1 and 2 | several countries | yes: copies on the IFCC site | journal not open: facts and locator | country values are in supplements, not found yet (DECISIONS E-3) | lead |
| CHMS special chemistry 2015, CSCC 2023 | Canada | not open access | — | ferritin, hs-CRP and others | outside the four regions; after them |
| Brazil fasting insulin 2024 (PMC11554367) | Brazil | open access | to read | fasting insulin | outside the four regions; after them |
| United States: a national set of reference intervals | US | none known to us | — | — | expected result for most US reference-interval scopes: `insufficient_evidence` |
| TSH, fasting insulin, hs-CRP: a harmonised reference interval for one of the four regions | — | none found yet | — | — | to search; a written "not found" is a result |

This package splits well: one engineer for each source, each with its own three files (`extraction`, `evidence`, and its lines proposed for `sources`, `artifacts`, `cohorts`, which one person merges).

### D. Published methods

**Inputs.** KB v0.2 section 4; the addendum; `research/kb-v0.3/study/Biohackit_RI_Methods_Pilot_v0.1.py` as a starting point (see DECISIONS E-2, E-11).
**Owns.** `scripts/methods.py`, `scripts/compare.py`, `method/partition/registry.json`, `tests/test_methods.py`.
**Interface.**
- `registry.json`: for each method `{"id", "title", "doi", "estimand", "needs": [...], "thresholds": [{"name", "value", "source_doi", "where"}], "examples": [{"input", "expected", "source_doi", "where", "read_by_us": true|false}], "reproduced": true|false, "approved": false}`. `approved` is false for all (FR-22). A threshold or an example with `read_by_us` false cannot be used in a test.
- `methods.py`, pure functions on `Decimal` and `math`, each returns `{"status", "reasons", "lower", "upper"}` in the shape of `statistical_run`:
  - `lahti_distance(a, b, scale)`: distances between the lower and between the upper limits over the smaller population SD; not applicable when the SD ratio is above 1.5 or when an interval is not a central 95% one.
  - `haeckel_equivalence(reference, other)`: permissible difference at each limit; guard for a CV below the constant of the formula.
  - `sdr_limit(se_limit, low, high)`: the SDR of a limit as the IFCC global study defines it; needs the standard error, so it is not applicable without `low_ci` or `high_ci`.
  - `bias_ratio(subgroup, unsplit)`: needs the unsplit interval of the same source.
  - `hba1c_ngsp_from_ifcc(value)` and the inverse, with the rounding that the source states.
- `compare.py`: for each pair of current `machine_verified` reference intervals of one measure, same sex, same unit, overlapping ages, different independence cluster, runs each method whose `needs` are met and writes `build/runs.jsonl`. Pairs are sorted; no random number is used.
**Tests.** Each example of the registry with `read_by_us` true gives its printed number. Known today: Haeckel 2016, sodium 135 to 145 mmol/L gives 2.18 and 2.31 (reproduced by the KB pilot and by us; the paper is open, CC BY-NC-ND, and its table must be read before the test is written). HbA1c: 20 and 42 mmol/mol beside 4.0% and 6.0% in WS/T 461—2024. Lahti, SDR and Bias Ratio: examples to be read in Lahti 2002 (not open), in the IFCC global study part 1 (file on the IFCC site) and in the Kenya study (open at PLOS, with its correction). A method whose example cannot be read stays `reproduced: false`.
**Done when.** `tests/test_methods.py` passes; every method is `reproduced` true or has the written reason; `compare.py` gives a run, also `not_applicable`, for every eligible pair.

### E. Gates and decisions

**Inputs.** `method/rules-v2.json`, schemas `evidence`, `decision`.
**Owns.** `scripts/gates.py`, `scripts/decide.py`, `data/scopes.jsonl`, `method/signoffs.jsonl` (empty), `method/reviewers.json` (empty list), `schema/audit.schema.json`, `method/reason-codes.json` (every code with one plain sentence), `tests/test_gates.py`, `tests/fixtures/gates/`.
**Interface.**
- `gates.evaluate(evidence, scope, ctx) -> (gates: dict, reasons: list)` for KIND, IDENTITY, PROVENANCE, CURRENT, SCOPE, TRANSFER; `gates.partition(rows_of_one_source, scope, ctx)`; `ctx` is the dictionaries of measures, sources, artifacts, cohorts by id, the remarks of a second reading, the unit names and the lists of the rules. No gate reads `ai_review` or `population_descriptors`. A remark in `data/audits/` can stop a row and never admit one.
- `decide.py`: for each line of `data/scopes.jsonl`: candidates are all current evidence rows of the measure; gates; sets by source, each taken whole; full sets first, then sets with a condition; CONFLICT by the decision table of the rules, like compared with like; then REVIEW: one signature in `method/signoffs.jsonl` on the hash of the method files (`rules-v2.json`, `partition/registry.json`, `search/countries.json`). Writes `build/decisions.jsonl`.
- `data/scopes.jsonl` is written by `decide.py --scopes`: for each measure of the first set, each decided kind, each region, `female` and `male`, context `general`. A line may carry `"not_applicable": "<reason code>"`, typed by a person, for a kind that has no meaning for a measure.
**Tests.** One fixture for each gate and answer; the rows of the decision table; the invariants of the rules (change every `ai_review`: same output; a `not_reported` age is selected only in an answer with a condition that names it, and stays not reported; every selected bound is a bound of one evidence row; two invented standards that differ give `conflict`; without a signed method nothing is `selected`; a signature on another version of the method gives `METHOD_SIGNOFF_OUTDATED`; a change of the data does not end a signature; a source of another country gives `REGION_NOT_COVERED`; a fail always stops; one study, one laboratory, a survey or a list never answers).
**Done when.** `decide.py` gives a state other than `not_evaluated` for every scope of the first set on the real data of B and C, and O8 is 1.

### F. Coverage and dashboards

**Inputs.** `build/decisions.jsonl`, `data/`, the release of A.
**Owns.** `scripts/coverage.py`, `scripts/dashboards.py`, `scripts/dash.template.html`, `dash/` (generated), `tests/test_dashboards.py`.
**Interface.**
- `coverage.py` writes `build/coverage.json`: `{"outcomes": {"O1": …}, "cells": [{"measure_id", "region", "kind", "sex", "state", "pending_state", "reasons", "search", "rows", "rows_verified", "clusters_eligible", "ages_covered"}], "evidence": {"by_status", "by_kind", "by_through"}, "gates": {"<gate>": {"pass", "fail", "unknown", "not_applicable"}}, "sources": [{"id", "redistribution", "status", "artifacts", "rows"}], "methods": {"by_status"}, "migration": {"by_fate"}, "signed": {"decisions", "evidence"}}`. Every count names its denominator.
- `dashboards.py` writes, from the release only: `dash/index.html` (outcomes, how to read the states), `coverage.html` (first set: marker by region and kind; the lipid panel always with ApoB and Lp(a)), `marker-<id>.html` (all evidence side by side in the order of voices, the decisions with reasons, the steps, the optimal values by name, the runs), `evidence.html`, `gates.html`, `sources.html`, `methods.html`, `migration.html`. Plain HTML and one inline style sheet, in the look of the existing site (`scripts/site.template.html`). A small inline script may filter a table; the page is complete without it.
- Every page: the notice "Not medical advice", the count of values signed by a person, the release and the rules version. A state is always a word; a mark or a colour is only beside the word. Works from 320 px; tables scroll inside their own box.
**Tests.** Every number on a page equals the number in `coverage.json`; each state word is present beside its mark; the lipid rows hold ApoB and Lp(a); `--check` fails on an old page.
**Done when.** `make dashboards` writes the pages from the real release and the site links them from the home page.

### G. Export for biohack.it

**Inputs.** `schema/biohackit_export.schema.json`; in biohack.it, read only: `backend/terminology/models.py`, `seed/README.md`, `openspec/changes/mvp1-first-release/design.md` sections 3 to 8, `openspec/changes/r1-optimal-ranges/`.
**Owns.** `scripts/export_biohackit.py`, `export/biohackit/ranges.json` (generated), `export/biohackit/README.md` (the contract), `tests/test_export.py`, `tests/fixtures/export/`.
**Interface.** `export_biohackit.py` reads the release and writes the file. Rules:
- a row for each evidence row that is `machine_verified` and is either chosen in a decision that is `machine_candidate`, `conditional_candidate`, `selected`, `multiple_contextual` or `conditional`, or an alternative of a `conflict`, or is of a side-by-side kind. Never the voice `commercial`. Never a source whose rights say `not_published`.
- `loinc`: the code when the measure has exactly one; else null, and the row is named in the report.
- `sex`: the sex of the question for a row with a decision; for a side-by-side row `female` → `F`, `male` → `M`, `all` → null, and other states are not exported.
- ages: only whole years. A band in months, weeks or days is not exported and is counted in the report. An age printed as a word is given as `age_words`. In an answer with a condition, or among the values of a conflict, a sex or an age that the document does not state is named in `caveats` and `caveat_words`, and nothing is filled in.
- `quote` only when the rights allow it; `locator` always, as one readable sentence.
- `review_state` is `machine_verified`, or `method_approved` when a named person signed the version of the method that made the decision; then `signed_by` is the name. No value is reviewed by a person.
- `abstentions`: every scope of the first set that gives no row.
- The report, printed and stored as `export/biohackit/REPORT.md`: rows by kind, region and review state; what was left out and why.
**Tests.** The fixture is valid against the schema. Contract checks that need only the file: one code for one measure; at least one bound; `low` not above `high`; `age_from` below `age_to`; within one region, kind and measure no two rows fit one sex and one age equally well; rows and abstentions cover every scope; no row is `method_approved` without a signed method; a row with a condition carries it; no commercial voice.
**Done when.** The file is built from the real release, and the list below is an issue in biohack.it opened by the coordinator (this package writes nothing there).

**What must change in biohack.it before it can load and show the export.** Read in its code on 2 January 2027.
1. **A loader for ranges.** `seed_reference` knows `unit`, `biomarker`, `unit_conversion` and `getbased_marker_mapping`. The models `reference_range` and `safety_threshold` are planned (MVP 1 design 7, task 0.4) and not written. R1 task 2 is the program that writes seed rows from our file.
2. **The file to read.** `docs/research/biomarkers-range.md` there names `catalog/catalog.json` at a commit. It becomes `export/biohackit/ranges.json` at a commit.
3. **A region on a range.** `ReferenceRange` allows one row in use for an analyte, age band, sex, ancestry, laboratory and method, and refuses two rows that fit one person equally well. So the values of Europe and of China for the same sex and age cannot both be in use, while its own rules ask to show each with its name. It needs `region` in the identity of a range.
4. **The review state.** A row in use there needs a quotation, a text hash, an origin (`person` or `ai`) and a review verdict with the name of a tool. Our row has a locator, an artifact hash, a text hash, and was checked by a program. To decide there (open question 1 of REQUIREMENTS): which `review_state` is accepted; a value of `origin` for "a program of the catalog"; and that a locator with a hash stands for a quotation when the rights do not allow one.
5. **Kinds without a table.** Decision limits with their steps, goals of guidelines, and distributions of a survey have no table (R1 tasks 1 and 5). Several optimal values for one analyte are not possible yet (one row in use for each identity). `SafetyThreshold` is the place for `critical_limit` only, and only for all adults.
6. **Codes for what is missing.** Our `insufficient_evidence` and `conflict` map to its `no_reference_range` and `range_contested`; the mapping is part of the contract.
7. Nothing to change for: units (it converts with its own stored factor or refuses), bounds included or not, age limits included or not, sex.

### H. AI dossiers

**Inputs.** `research/kb-v0.3/pipeline/AI4L_Consensus_Dossier_Contract_v0.1.md`; `ai4l-biomarkers/tools/dossier.py` and `prompts/BR.md`; the release.
**Owns.** `scripts/dossier.py`, `scripts/leads.py`, `method/ask/audit-v2.md` (the prompt), `method/ask/answer.md` (the shape of an answer), `method/ask/leads/<measure>.jsonl` (generated from the 27 reviews), `tests/test_dossier.py`.
**Interface.**
- `dossier.py MEASURE --out build/dossiers/`: one JSON file: `dossier_id`, hashes of release, rules and schemas, the measure, every evidence row with locator, status and reasons (a quotation only where allowed), cohorts, searches, decisions with candidates, runs, the gaps (cells `not_found`, `not_reachable`, gates `unknown`), and `dossier_sha256` over the rest. No time. No personal data.
- `leads.py`: turns the rows of `ai4l-biomarkers/creation/*/…/rows.json` into leads: `{"measure_id", "claim", "source_url", "where", "from_run"}`. A lead holds words and an address; it is never read by `decide.py` or `export_biohackit.py`.
- `audit-v2.md`: the audit prompt of the contract, with our kinds, states and reason codes. An answer lists findings by evidence id and locator, and may propose lines for `data/extraction/`. It never proposes a state.
**Tests.** Two builds of a dossier are equal; a dossier holds no quotation of a source without `quote_allowed`; no program of the build imports a network module.
**Done when.** `make dossier MARKER=apob` gives the file. No model is run by this package (DECISIONS D-25).

### I. Documents, roadmap, Makefile, CI

**Inputs.** Everything above.
**Owns.** `Makefile`, `.github/workflows/reproduce.yml`, `.gitignore`, `AGENTS.md`, `README.md`, `docs/METHOD.md`, `docs/GOALS.md`, `docs/REPRODUCIBILITY.md`, `docs/ROADMAP.md`, `docs/HOW-IT-WORKS.md`, `scripts/roadmap.py`, `scripts/site.py`, `index.html`.
**Interface.** Makefile targets, written at once with these names so that every package can be called:

```
make fetch        network: imports at their commit, artifacts into .cache/    (fetch.py, extract.py fetch)
make validate     schema and checks X1 to X13, offline
make test         python3 -m unittest discover -s tests
make build        validate, compare, decide, coverage, build_db
make check        build twice and compare; every --check of generated files
make diff PREVIOUS=<folder or tag>
make explain MEASURE=… KIND=… REGION=… SEX=…
make dashboards   dash/
make export       export/biohackit/
make dossier MARKER=…
make legacy       the old `imports catalog`, until DECISIONS D-21 is closed
make all          validate test build dashboards export
```
CI on every push: `make validate test check`, then `git diff --exit-code`. Weekly, with network: `make fetch` and `extract.py --check`; it opens no issue and calls no AI.
**Documents.**
- `AGENTS.md`: the folders that may be edited (adds `schema/`, `data/`, `tests/`, `export/`, `dash/` as generated); "a row enters through `extract.py`"; `make all` before a commit.
- `METHOD.md`: two layers; gates; what is still our choice; the boundary with biohack.it now names the export.
- `REPRODUCIBILITY.md`: the steps become fetch, validate, build, check; rule 4 says table digests.
- `ROADMAP.md`: no dates. The state table is written by `scripts/roadmap.py` from `coverage.json`: for each priority and for the first set, how many scopes are in each state and how many are signed. The order of work: first set; four blood tests of priority 1; eight other measures of priority 1; priority 2; priority 3.
- `README.md`: "Today" counted from the release; the sentence "we do not choose the numbers" becomes "we choose a method; for an exact question it names one source, or says why it cannot".
**Tests.** `roadmap.py --check`, `site.py --check`; every relative link of `docs/*.md` resolves.
**Done when.** A new clone runs `make all && git diff --exit-code` with no difference, and the pages say the same as the data.

## A suggested split

| Engineer | First | Then |
|---|---|---|
| 1 | A: `brlib.py` with the names above, then validate and build | diff, explain |
| 2 | B: migration | G: export and contract |
| 3 | C: `extract.py`, then China 2024 (XML) and WS/T 461 | the other sources, one by one; more hands can join here |
| 4 | D: methods and registry | H: dossier |
| 5 | E: gates and decisions on fixtures | F: coverage and dashboards |
| Coordinator | I: Makefile and CI at once; issues; the issue for biohack.it | documents and roadmap at the end; the tag |

## Order when there is one pair of hands

1. A (`brlib`, validate, build) 2. B 3. C for the Chinese study of 2024 and the standards already in the repository 4. E 5. F 6. G 7. D 8. the rest of C 9. H 10. I.

## Done for ticket #13

As the ticket says: everything is rebuilt offline, twice, with the same result (O1); each of the 20 markers has a stated result with reasons for every scope (O2, O8); biohack.it can load the file without typing a number (O6, after the changes of package G on its side). What a person signed is counted apart and today is zero (O10).
