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
(`evidence_status` is `machine_verified`), and one of these holds:

| The row is | `decision_state` | `decision_id` |
|---|---|---|
| chosen by the rules for a question, every rule passing | `machine_candidate`, `selected` or `multiple_contextual` | set |
| chosen by the rules for a question, with a condition: the document leaves something unsaid | `conditional_candidate` or `conditional` | set |
| one of the values that differ for a question | `conflict` | set |
| of a kind that is shown side by side and never chosen (percentiles of a survey, a limit in a situation, a stated optimal value and the like) | null | null |

Never in the file: a commercial list; a source whose rights say `not_published`; a row that nobody found again in the original.

**The key of a row is `id` with `decision_id`.** `id` is the evidence row and its revision. The same evidence row appears once
for each question it answers: a value that a source gives for both sexes is a row with `sex` `F` and a row with `sex` `M`.

## Who checked a row

The owner decided on 2 January 2027 (DECISIONS D-29): no person reviews a single value; people review the method. So
biohack.it may show these values, and beside them it says, in these words:

> Found and checked by a program in the original document. People review the method, not each value.

Two fields say where a row stands, and they are always true:

| `review_state` | Means | `signed_by` |
|---|---|---|
| `machine_verified` | A program found the numbers at the place, and the rules chose the row or show it side by side. This version of the method is not signed by a person. | null |
| `method_approved` | The same, and a named person signed exactly the version of the method that made the decision. No person read the row. | the name |

Today no version of the method is signed, so every row says `machine_verified` (see the report). A row is never called
reviewed by a person, and "clinically validated" is never said. `caveats` are shown beside the value.

A row with `decision_state` `conflict` is never used to judge a person's value: sources differ and
nothing settles it. It may be shown, each value with its source.

A signature holds for one exact version of the method. When the method changes, every decision falls back to
`machine_candidate`, and the next file says `machine_verified` again. A change of the data does not end the signature.

## The fields of a row

| Field | What it holds |
|---|---|
| `measure_id`, `loinc` | our id; the LOINC code when the measure has exactly one, else null (then the row is named in the report) |
| `kind` | what the number means; see `method/rules-v2.json` |
| `kind_source_label` | what the document itself calls the value, in its words. Since `schema_version` 6 |
| `purpose` | what the document uses the limit for: `diagnosis`, `classification` (a band of a scale, not a disease by itself), `risk`, `goal`, `reference`, `screening`, `syndrome_criterion`, `laboratory_flag`, `referral`, `urgent_action`. A row with `syndrome_criterion`, `laboratory_flag` or `referral` never answers a question: it has no decision, and is shown beside the answer with its purpose. A critical limit answers only with `urgent_action`. Since `schema_version` 6 |
| `use_notes` | the conditions that the document prints around the number, each with `type` (`only_for`, `not_for`, `adjust_for`, `confirm_with`, `lasting`, `together_with`, `warning`, `remark`: a warning is what the document says, a remark is ours), `of`, the `words` in short and the `place`. They are shown with the value: a limit that needs a second test, or that does not hold at altitude, says so. Since `schema_version` 6 |
| `region` | for a chosen row, the region of the question (`WORLD`, `EU`, `US`, `CN`); for a side-by-side row, where the issuer sits |
| `countries` | where the people were sampled, when the source says |
| `sex` | `F`, `M`; null only for a side-by-side row that its source gives for both |
| `age_from`, `age_from_included`, `age_to`, `age_to_included` | the limits as the source prints them, in whole years, each with whether it is inside. All null: the source says all ages, or prints the age as a word (`age_words`) |
| `low`, `low_included`, `high`, `high_included` | the bounds as printed, as text, each with whether it is inside. A missing bound is null, never zero |
| `unit`, `ucum` | the unit as printed; the UCUM code when the unit is the measure's own, else null |
| `population`, `method`, `specimen` | the people behind the value, in our words (up to 500 characters); the assay when the value is tied to one; the material measured, as the source states it, or null |
| `context`, `stage`, `stated_by`, `endpoint` | the situation; the step between normal and disease; who holds the value to be best, with what they sell; the outcome or goal |
| `voice` | `official`, `research`, `opinion`, `laboratory`: who speaks, not a score |
| `source` | name, version, licence, address, day of retrieval |
| `locator`, `artifact_sha256`, `text_sha256`, `checked_on` | where the numbers are, the hash of the file, the hash of its text, the day a program found them |
| `quote` | words of the source, only when its rights allow a quotation; else null, and the locator with the hash stands for it |
| `reasons` | reason codes of the decision, or of the evidence row; their sentences are in `method/reason-codes.json` |
| `caveats` | codes that must be shown beside the value, from the decision: `SEX_NOT_SPLIT_BY_SOURCE` (the source names its people without a sex), `SPECIMEN_NOT_STATED_BY_GUIDELINE` (the guideline names the test, not the material), `AGE_ADULTS_AS_PRINTED` (the document says adults and gives no number), `SECONDARY_DOCUMENT` (read in a summary, the original could not be reached), `COPY_NOT_COMPARED` (read in a copy on another site), `AGE_COVERAGE_PARTIAL`, `CURRENTNESS_UNKNOWN`. Empty for a row without a decision. Since `schema_version` 2 |
| `age_words` | `adults`, `children` or `older_persons` when the document prints the age as a word and gives no number; then the four age fields are null. The file never turns the word into 18 or 65: the software that reads it decides from which age it treats somebody as an adult, and says so. Null otherwise. Since `schema_version` 4 |

| `caveat_words` | the caveats in words, one sentence for each code, in the same order: what to show beside the value. Since `schema_version` 5 |

Left out and counted in the report, because the file cannot say them truly: an age in months, weeks or days, or not a whole
number of years; and, for a row without a decision, an age or a sex that the source does not report, or an age limit whose
inclusion is not stated. A situation that the source negates ("not pregnant") is given with `negated` true in `context`.

## A result with a condition

A row with `decision_state` `conditional_candidate` (or `conditional`, once the method is signed) is an answer, and a weaker
one (DECISIONS D-32). A program found the number in the original document of a guideline, a standard or a harmonised study,
and no rule fails; but the document does not say something: for which sex, for which ages, in which material, whether the
limit itself is inside, or to which reference method the measurements are traceable. Nothing is filled in. So, for such a row:

- `caveats` holds the condition (`SEX_NOT_REPORTED`, `AGE_NOT_REPORTED`, `AGE_BOUND_INCLUSION_UNKNOWN`, `BOUND_INCLUSION_UNKNOWN`,
  `SPECIMEN_UNKNOWN`, `TRACEABILITY_NOT_REPORTED`, `PARTITION_NOT_DESCRIBED`), and `caveat_words` the sentence to show;
- `sex` is the sex of the question, and with `SEX_NOT_REPORTED` it does **not** mean that the source names that sex;
- the four age fields are null with `AGE_NOT_REPORTED`, and that does **not** mean all ages; an age limit or a bound may come
  without its `_included` flag when the caveat says that its inclusion is not stated;
- a full answer always comes before a conditional one, and conditional answers that disagree are a `conflict`;
- the site shows it with its condition in words, and never as a value that holds for everybody.

When one source prints different values by situation (fasting or not, the material, the analyser, or the group that a goal is
for), the answer is the whole set: `decision_state` is `multiple_contextual` (pending, inside `machine_candidate`), each row has
its `context`, and no row of the set is used alone (DECISIONS D-33).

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
6. `population` at most 500 characters, `method`, `endpoint` and `specimen` at most 200; the source fields within 500, 200, 200, 500 (name, version, licence, url);
7. among rows in use for one measure, kind, region and situation, no two fit one person equally well
   (same sex or one without, ages that overlap, same count of age, sex and method);
8. `method_approved` if and only if `signed_by` is set, and only on a decision that is `selected` or `multiple_contextual`; a question is a row or an abstention, never both.

## How it meets the tables of biohack.it

Read in `backend/terminology/models.py`, `seed_loader.py`, `selectors.py` and `backend/core/result_ranges.py` at commit
`b6970945d85c8485cad4e811537a1e51a5330fac` (2 January 2027).

| In this file | In biohack.it today | Gap |
|---|---|---|
| `source` | `Source`: name, version, licence, url, retrieved_at; name with version is unique | a title is given whole, up to 500 characters, and a version up to 200 (a title of 305 characters exists); `Source.name` holds 200 and `Source.version` 64 today, so the loader must take longer ones or shorten them itself and say so |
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
