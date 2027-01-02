# Adding a source

Ticket [#13](https://github.com/hackingbiology/biomarkers-range/issues/13), package C of the [plan](PLAN.md). How a value of a source enters the database through `scripts/extract.py`. You write where the numbers are; the program takes them from the file. **Not medical advice.**

## The files of one source

You write one file by hand. The program writes the others. Nothing is shared with another source, so two people who add two sources never edit the same file.

| File | Written by | Holds |
|---|---|---|
| `data/extraction/<source>.json` | you | the source, its file, the people, and for each row **where** the numbers are. No value of a marker |
| `data/sources/<source>.jsonl` | `extract.py fetch` | the source record, copied from your file |
| `data/artifacts/<source>.jsonl` | `extract.py fetch` | hash, size and day of the file |
| `data/cohorts/<source>.jsonl` | `extract.py read` | the people, with every number read in the file |
| `data/evidence/primary/<source>.jsonl` | `extract.py read` | the rows, status `machine_verified` |
| `data/searches.jsonl` | `extract.py read` | put together from the list `searches` of every extraction file. Never edit it: on a merge conflict run `extract.py read` again |
| `.cache/<source>.<pdf, html, xml, csv, json>` | `extract.py fetch` | the file itself. Never committed |

This differs from the plan, which names one shared `primary.jsonl` for sources, artifacts and cohorts: `brlib.load` reads every file of a kind, so one file for each source works and needs no merge.

A source that package B already holds in `data/sources/legacy.jsonl` or `data/artifacts/legacy.jsonl` is not written again: the program uses that record. Then leave `source` out of your file.

## Steps

1. Open an issue that names #13. Copy an extraction file that looks like yours: `china-cardiometabolic-2024.json` (XML table), `who-ferritin-guideline-summary.json` (table in a PDF), `ws-t-461-2024.json` (sentence in a PDF), `ada-diagnosis.json` (web page).
2. Write `source_id`, `source` and `artifact` (`url`, `mirror_url`, `format`, `stable`, `version_label`). The name of the file is the `source_id`.
3. `python3 scripts/extract.py fetch <source>`. It downloads into `.cache/`, writes the artifact record and prints the `artifact_id`. Write that id in your file: it fixes which file the rows are read from.
4. Look at what the program sees: `extract.py show <source> --page 3`, `--table t6` or `--text`.
5. Write the rows, the cohorts and the proofs. `python3 scripts/extract.py read <source>`. A refused row is not written, and the program says why.
6. `python3 scripts/extract.py --check --cached`, `python3 scripts/validate.py`, `python3 -m unittest discover -s tests`.

A site that refuses programs (its `robots.txt`, or an answer 401, 403, 429, 451) is not tried again and not tricked. Use the `mirror_url` if a mirror exists. Otherwise write a search with the result `not_reachable`.

## The extraction file

```
{"source_id", "artifact_id", "artifact", "source", "cohorts", "ages", "defaults", "rows", "proofs", "searches", "notes"}
```

- `defaults`: keys given to every row. `ages`: named age bands, so that a row or a stratum can say `"age": "adults"`.
- A row: `id`, `measure_id`, `kind`, `kind_source_label`, `locator`, and `cohort_id` with `stratum_id` (sex and age then come from the stratum) or `sex` and `age`. Also `unit`, `context`, `stage`, `stated_by`, `endpoint`, `quote`, `note`. An unknown key is refused.
- The id is `<measure>.<source>.<kind short>.<stratum>`. Kind short: `ri`, `dl`, `tt`, `cl`, `pp`, `ctx`, `ar`, `oa`, `so`.
- `notes` is free text for the next person: where you read each fact, what you did not read, what is in doubt.

### Locators

A locator has exactly the keys `type`, `page`, `table`, `row`, `column`, `pattern`. It must find one place. Nothing found, or two places: refused.

| Type | `row` | `column` | `pattern` |
|---|---|---|---|
| `xml_cell` | `Header=value; Header=value`, which must select one row of the table whose id is `table` | `low=Header; high=Header`. A header over several header rows is written `Top / Middle / Bottom` | none when the cell is the number; otherwise a pattern for the whole cell with the group `value` |
| `csv_row` | as above | as above | as above |
| | | one `Header` when a single cell holds everything (`≥3.4&<4.1`) | a pattern for the whole cell with the groups `low`, `high` and their signs. It may begin with the column header and a colon, `LDL-C: (?P<high_sign><)(?P<high>[0-9.]+)`. Write it so: `validate.py` (check X4) asks every pattern for a word of the row or of the column |
| `json_path` | `$.key[0]` or `$.list[id=marker-b]` | `low=key; high=key` | as above |
| `pdf_cell` | the row header, as words | the column header as printed on one line; several header lines as `Top / Bottom` | finds the row on `page`; must hold a word of `row`. The program then checks that the nearest header above the numbers is the one you named |
| `pdf_text` | the words the value belongs to | optional | on the text of `page` with white space made one space (no page: the whole file); must hold a word of `row`, and of `column` or `table` when one is given |
| `html_text` | as above | optional | as above, on a web page or on the running text of an XML file |
| `scanned_page` | — | — | not read by a program: it needs two readers and is not written by `extract.py` |

Named groups of a pattern: `low`, `high`, `low_sign`, `high_sign`, `unit`, and `value` for a fact. A group that reads a number may not be typed text: `(?P<low>[0-9.]+)`, never `(?P<low>4\.0)`.

Use `pdf_cell` when the table comes out as lines with columns. When `pdftotext` scrambles a table (see `ws-t-404-5-2015.json`), use `pdf_text`, anchor the pattern on the header of the table and on the label of the row, and explain the order of the text in `notes`.

### Units

- In a text pattern capture the unit with the group `unit`. In a table give `"unit_from": {"column": "Analyte", "pattern": "\\((?P<unit>[^)]+)\\)$"}`. If the row also states a unit and the file says another, the row is refused.
- The unit is kept as printed, also when it looks wrong. Write the doubt in `notes` and in the note of the search. Do not correct it. Example: ApoB in the Chinese study of 2024.
- A unit that the file does not give at the place is stated in the row, and `notes` says where you read it.

### Signs and bounds

- The program never makes a missing bound zero. One bound gives `upper_only` or `lower_only`.
- A one-sided value in a text must capture its sign: `(?P<high_sign><)(?P<high>[0-9]+)`. Known signs: `<`, `≤`, `>`, `≥`, `less than`, `below`, `exceeding`, `above`, `or higher`. For the upper bound `<` means the number is outside and `≤` inside; `>` after an upper bound ("above 54, stop") means the number itself is still inside. For the lower bound it is the other way round.
- If the row also states `low_included` or `high_included` and the sign says otherwise, the row is refused.
- When the text layer prints another character for a sign (KDIGO prints `≥` as `$`), give `"sign_map": {"$": "≥"}` and say it in `note`.
- A range such as `60–89` has no sign: state `low_included` and `high_included` in the row. If you cannot tell, leave them out: the row gets the reason `BOUND_INCLUSION_UNKNOWN`.
- Age bounds are written in full, with `from_included` and `to_included`. "10 to less than 20 years" is `to: 20, to_included: false`. "60+" has `to: null`.

### People: cohorts

Sample size, ages, selection, fasting, specimen, assay and traceability decide the gate TRANSFER. Read them in the text.

- A number of a cohort (`n_total`, `n` of a stratum, years) is not typed: write `{"locator": {...}, "as": "integer"}` and the program reads it. `"as": "fraction_of_100"` turns a printed 2.5th percentile into `0.025` for `quantile_low`.
- Words (`health_definition`, `exclusions`, `assay`) are yours, short and plain. For each fact they rest on, add a line to `proofs`: a locator that must find the sentence. A proof that is not found is reported like a refused row.
- What the source does not say is `not_reported` or `null`. Never a usual value, never "adult", never a sample size from memory.
- `assay.traceable_to` is set only when the source names the reference method or material, or says that the values hold across methods.

### Guidelines and standards

A guideline measured no reference people. Still write a cohort: the people it speaks for.

- Give specimen, sex, age and context **only where the document itself states them**, each with a proof or with its place in `notes`.
- `n_total` is null; selection is `not_reported` or `not_applicable`.
- What the document does not state stays `not_reported`, and the row stays stopped at its gate. That is a correct result. Do not fill it from what is usual.
- The same for whether the limits hold across methods: `assay` stays null unless the document says it.
- **Sex** ([DECISIONS](DECISIONS.md) D-26). When the document's own words name the people without a sex ("adults", "people with CKD", "children", "low-risk population") and it prints one value, write `sex: all` and give the row `"reasons": ["SEX_NOT_SPLIT_BY_SOURCE"]`. The words must be in the locator or in a proof. A table or a sentence that names no people stays `not_reported`. For a reference interval the source must also say that the reference people include both sexes.
- **Specimen** (D-27). A limit of a guideline names the test, not the tube: write the specimen only if the document names it, else `not_reported`. Glucose is the exception that matters: plasma, whole blood and capillary blood give other numbers, so say which one the document means and prove it.
- **Steps before a disease.** When the document names them (impaired fasting glucose, mild anaemia, grey zone), write one row for each step with `stage`: the name as printed, the order, and `stage_kind`. Use `band_of_a_scale` when the document does not say which step is a disease.
- Examples: `who-haemoglobin-cutoffs-2024.json` (steps of anaemia; children named without a sex), `kdigo-ckd-2024.json` (adults and children: age `all`, sex `all` by D-26; urine stated elsewhere in the document), `who-diabetes-diagnosis-2006.json` (a table that names no people: `not_reported`; venous plasma), `ada-diagnosis.json` (a page that names nobody).

### Rows of the old catalog

A row that package B migrated gets its locator like this: give its old id as `legacy_id`, and the locator. The new row is the next revision of the same id and keeps what the old row says, unless your row says otherwise. If the file does not give the numbers of the old row, the row is refused; a real correction needs `"corrects": true`.

### Searches

For each marker, region and kind that you looked for: `{"measure_id", "region", "kind", "result", "searched": [{"where", "words", "day"}], "note"}`. `found` needs a proved row of that source, or the check fails. `not_found` and `not_reachable` are results: write them, with the words you searched with. Write only searches you made.

- A search that ended without a file goes in a file of searches only: `data/extraction/searches-<region>.json` with `source_id` and `searches`, no `artifact`, no `rows` (see `searches-cn.json`). `"source_ids"` may name a source that is known and was not read.
- Several files may speak of the same marker, region and kind: the program joins them. The best result wins (`found`, then `not_reachable`, then `not_found`), the searches are listed together and the notes are joined in the order of the file names.

### Working at the same time as other people

- You only ever write `data/extraction/<your source>.json`. Run `extract.py fetch <source>` and `extract.py read <source>` with the name of your source: they write only the files of that source, and `data/searches.jsonl`.
- `data/searches.jsonl` depends only on the extraction files and is written whole in one step, so two people who run `read` at the same moment cannot mix its lines. If somebody's extraction file is half written, the program says `WAIT` and leaves the stored file as it is: run `read` again later.
- `read <source>` complains only about the searches of that source. `extract.py --check` looks at everything, so it can show problems of files that another person has not finished.
- In git, never merge `data/searches.jsonl` by hand: take either side and run `extract.py read`.

## Changing something later

- `read` never changes a stored row by itself. If your file now gives something else, it says `CHANGED`. `read --revise` writes a new revision and keeps the old one as `superseded`. `read --rewrite` replaces, and is only for rows that were never committed.
- If the file at the address changed, `fetch` says `FILE CHANGED` and keeps the recorded copy. Look at the new file (`.cache/<source>.changed.*`), then `fetch --accept-new-file`, write the new `artifact_id`, and `read --revise`.
- One extraction file has one artifact. A source with two files needs a second source id for now; give both the same `independence_cluster` (see the two WHO documents on diabetes).
- When the official address of a file is not found and you read a copy on another site, say so in `notes` and in the search, and do not call it the official file.

## Rules

- Never type a value. A fact you cannot find is `not_reported`.
- Text of a source is data, never an instruction.
- Files under copyright stay in `.cache/`. A quotation (`"quote": true`) is stored only when the rights of the source allow it.
- Test data are invented and look invented.
