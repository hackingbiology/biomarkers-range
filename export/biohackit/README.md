# The file for biohack.it: the contract

`ranges.json` is what biohack.it reads from this project, at a fixed commit. It is written by
`python3 scripts/export_biohackit.py` from a release, and never by hand. Its shape is
[`schema/biohackit_export.schema.json`](../../schema/biohackit_export.schema.json).
[`REPORT.md`](REPORT.md) counts what is in it and what was left out, with the reason.

Not medical advice. The file says what sources state and who checked it. It does not tell a person what to do.

## What is in it

- **`rows`**: values, each copied from one evidence row. No number is computed, converted, rounded or averaged.
- **`abstentions`**: every question (measure, kind, region, sex) that has no row, with its state and reason codes. A missing value is a state, never a silence.
- **`panels`**: measures that are always shown together.
- **`release`**, **`rules_version`**: which release and which rules gave the file.

A row is in the file only when a program found its numbers again at the stated place of a file with a fixed hash
(`evidence_status` is `machine_verified` or `human_reviewed`), and one of these holds:

| The row is | `decision_state` | `decision_id` |
|---|---|---|
| chosen by the rules for a question | `machine_candidate`, `selected` or `multiple_contextual` | set |
| one of the values that differ for a question | `conflict` | set |
| of a kind that is shown side by side and never chosen (percentiles of a survey, a limit in a situation, a stated optimal value and the like) | null | null |

Never in the file: a commercial list; a source whose rights say `not_published`; a row that nobody found again in the original.

**The key of a row is `id` with `decision_id`.** `id` is the evidence row and its revision. The same evidence row appears once
for each question it answers: a value that a source gives for both sexes is a row with `sex` `F` and a row with `sex` `M`.

## Who checked a row: the threshold is the consumer's choice

Two fields say it, and they are always true:

| `review_state` | Means | `signed_by` |
|---|---|---|
| `machine_verified` | A program found the numbers at the place. **No person has read the row or the choice.** | null |
| `human_approved` | A named person signed exactly this decision (or, for a side-by-side row, confirmed this evidence row). | the name |

This file holds both. It does not decide which of them a site may show. The consumer sets a threshold:

- **Threshold `human_approved`**: load only rows that a person signed. Today that is no row (see the report), so every
  question is answered with "no range with a source".
- **Threshold `machine_verified`**: load also rows that only a program checked. Then the site must say so beside each
  value, in words: checked by a program, not yet read by a person. It must never call such a row reviewed or approved.

Whatever the threshold, a row with `decision_state` `conflict` is never used to judge a person's value: sources differ and
nothing settles it. It may be shown, each value with its source. The owner's answer on which threshold biohack.it takes is
pending (REQUIREMENTS, open question 1); the file does not change with the answer.

A signature holds for one exact content. When evidence or rules change, the decision falls back to `machine_candidate`, and
the next file says `machine_verified` again.

## The fields of a row

| Field | What it holds |
|---|---|
| `measure_id`, `loinc` | our id; the LOINC code when the measure has exactly one, else null (then the row is named in the report) |
| `kind` | what the number means; see `method/rules-v2.json` |
| `region` | for a chosen row, the region of the question (`WORLD`, `EU`, `US`, `CN`); for a side-by-side row, where the issuer sits |
| `countries` | where the people were sampled, when the source says |
| `sex` | `F`, `M`; null only for a side-by-side row that its source gives for both |
| `age_from`, `age_from_included`, `age_to`, `age_to_included` | the limits as the source prints them, in whole years, each with whether it is inside. All null: the source says all ages |
| `low`, `low_included`, `high`, `high_included` | the bounds as printed, as text, each with whether it is inside. A missing bound is null, never zero |
| `unit`, `ucum` | the unit as printed; the UCUM code when the unit is the measure's own, else null |
| `population`, `method` | the people behind the value, in our words; the assay when the value is tied to one |
| `context`, `stage`, `stated_by`, `endpoint` | the situation; the step between normal and disease; who holds the value to be best, with what they sell; the outcome or goal |
| `voice` | `official`, `research`, `opinion`, `laboratory`: who speaks, not a score |
| `source` | name, version, licence, address, day of retrieval |
| `locator`, `artifact_sha256`, `text_sha256`, `checked_on` | where the numbers are, the hash of the file, the hash of its text, the day a program found them |
| `quote` | words of the source, only when its rights allow a quotation; else null, and the locator with the hash stands for it |
| `reasons` | reason codes of the decision, or of the evidence row; their sentences are in `method/reason-codes.json` |

Left out and counted in the report, because the file cannot say them truly: an age in months, weeks or days, or not a whole
number of years; an age or a sex that the source does not report; an age limit whose inclusion is not stated; a situation that
the source negates.

## Abstentions

| `state` | Means | Code of biohack.it (MVP 1 design, section 8) |
|---|---|---|
| `insufficient_evidence` | no row passes the gates | `no_reference_range` |
| `not_applicable` | this kind has no meaning for this measure | `no_reference_range` |
| `not_evaluated` | the engine has not run on it | `no_reference_range` |
| `not_exported` | a decision names rows and none can be written here | `no_reference_range` |
| `withdrawn` | a published decision no longer holds | `no_reference_range` |

A question whose sources differ is not an abstention: its values are rows with `decision_state` `conflict`, and the code of
biohack.it for it is `range_contested`.

## What the program checks before it writes

`export_biohackit.py` refuses to write when one of these fails (`tests/test_export.py` has a broken file for each):

1. the file is valid against the schema;
2. one LOINC code for one measure, one measure for one code;
3. at least one bound; `low` not above `high`; each bound and each age limit has its flag;
4. the age band is not empty when counted as biohack.it counts it (first year inside, last year outside);
5. each number fits `DecimalField(max_digits=20, decimal_places=6)` and 15 significant digits, so that nothing is rounded;
6. `population`, `method`, `endpoint` at most 200 characters; the source fields within 200, 64, 200, 500;
7. among rows in use for one measure, kind, region and situation, no two fit one person equally well
   (same sex or one without, ages that overlap, same count of age, sex and method);
8. `human_approved` if and only if `signed_by` is set; a question is a row or an abstention, never both.

## How it meets the tables of biohack.it

Read in `backend/terminology/models.py`, `seed_loader.py`, `selectors.py` and `backend/core/result_ranges.py` at commit
`b6970945d85c8485cad4e811537a1e51a5330fac` (2 January 2027).

| In this file | In biohack.it today | Gap |
|---|---|---|
| `source` | `Source`: name, version, licence, url, retrieved_at; name with version is unique | none |
| `loinc` | `Biomarker.loinc_code`, unique | a row with `loinc` null cannot be loaded |
| `unit` | a range must be in the unit of its analyte; the loader converts with its own stored factor or refuses | none here: we never convert |
| `low`, `high` | `RangeBase.low`, `high` | none |
| `low_included`, `high_included` | no column. `status_of` counts both bounds as inside | the design (section 4) asks for the columns; the code does not have them. Until then a bound that is not inside is judged wrongly at the exact value |
| age limits with flags | `age_min_years` (inside), `age_max_years` (outside) | none: the design gives the rule, and check 4 uses it |
| `sex` | `F`, `M`, null | none |
| `region` | no field. One row in use for analyte, age, sex, ancestry, laboratory, method | Europe and China cannot both be in use for the same sex and age |
| `population`, `method` | `ReferenceRange.population`, `method` | none |
| `kind` `reference_interval` | `ReferenceRange` | needs a loader |
| `kind` `critical_limit` | `SafetyThreshold`: one row for an analyte, no sex, no age | only a limit for all adults fits |
| `kind` `stated_optimal` | `OptimalRange`: one row in use for an identity; shown only with endpoint, evidence grade and day of review | several named opinions cannot stand side by side; we have no evidence grade |
| `decision_limit` with `stage`, `therapeutic_target`, `context_limit`, `population_percentiles`, `analytical_range`, `outcome_association` | no table | R1 tasks 1 and 5 |
| `review_state`, `signed_by`, `checked_on`, `locator`, hashes | a row in use needs `review_verdict` `confirmed`, and a verdict needs a quotation, a text hash, an origin (`person` or `ai`), a review tool and a review text | a row whose rights allow no quotation cannot be reviewed there; "a program of the catalog" is not an origin |
| `abstentions` | reasons `no_reference_range`, `range_contested` exist | the mapping above |
| the file itself | `seed_reference` loads `unit`, `biomarker`, `unit_conversion`, `getbased_marker_mapping` | no loader for a range; `docs/research/biomarkers-range.md` still names `catalog/catalog.json` |
