# Quality assurance guideline for Biomarker Reviews (BR)

Version 0.3.0. After the audit-driven method of AI4L 3.0.1 (`ER.md`), copyright Forever Healthy, MIT licence. An extension proposed by biohack.it, not a product of Forever Healthy.

This document describes an **audit**. The creator uses it the other way round: write a review that passes. Lines between backticks are hints for judging, not checklist items.

## Introduction
A Biomarker Review answers, for ONE test: which values are normal, which name a disease, which are called optimal; for which sex, age and ancestry; who says so, on what basis, and where they disagree. It does not choose a winner, and it gives no advice.

## The two files
**1. `review.md`**, 900 to 1,600 words without tables, in plain English, with these sections in this order:
`# <Test>` · `## In short` · `## What it measures` · `## Usual values` · `## Limits for a decision` · `## Mild forms` · `## Optimal values` · `## What changes it` · `## Disagreements` · `## What is not known` · `## Searches`

**2. `rows.json`**, the data: `{"test": "", "rows": [ … ], "not_found": [{"what": "", "searched": ""}], "searches": [""]}`. Each row:
| Field | Content |
|---|---|
| `id` | short and unique; the text cites it as `[id]` |
| `kind` | `reference_interval` (central range of healthy people), `population_percentiles` (range of a whole population), `decision_limit` (names a disease or asks for action), `optimal` (called best), `context_limit` (goal or limit for people with a disease or a treatment), `context_effect` (something that moves or disturbs the value) |
| `step` | for limits: `normal`, `high_normal`, `mild`, `risk_factor`, `disease`, `danger`, `goal`; else null. `risk_factor` is a value that raises the risk of a disease measured by something else, as lipoprotein(a) for heart disease |
| `optimal_basis` | for `optimal`: `called_best` (the source says best, ideal, aim), `lowest_risk` (the group where the outcome was rarest), `comparison_only` (a band the study only compares with); else null |
| `mild_means` | for `mild`: `risk_of_disease`, `disease_without_symptoms`, `band_only`; else null |
| `low`, `high` | text, as in the source but with a point for the decimals, or null |
| `low_included`, `high_included` | true or false, from the words of the source; null if there is no bound |
| `unit` | as in the source |
| `same_in` | the same limit in the other unit, if the source prints it, as `48 mmol/mol`; not a second row |
| `sex` | `any`, `male`, `female` |
| `age_from`, `age_to` | years or null |
| `ancestry` | as the source says it, or `not stated` |
| `for_whom` | the people the source speaks of |
| `said_by` | body or person |
| `issuer` | `state`, `society`, `international_body`, `study`, `person`, `laboratory_or_company` |
| `basis` | `trials`, `cohort_or_one_trial`, `healthy_people_measured`, `opinion_or_not_stated` |
| `region` | `WORLD`, `EU`, `US`, `CN` a country code, or `not stated` |
| `relation` | `own`, `adopts: <who>`, or `not stated` |
| `document`, `year`, `url`, `place` | the source, and the page, table or section |
| `quote` | word for word, with every number of the row |
| `interests` | for a person or company: what they sell, if public; else null |

## Sources
Use the tools of `evidence-mcp` when they are there: `fh_library_read` gives the text of an article by `pmid:` or `doi:`, `fh_fetch_url` opens pages and PDF files, `fh_pubmed_search_articles` searches PubMed. Use the web search for everything else. Never write an address or a quotation from memory.

If `dossier.json` is in the folder, it holds what the project already knows: rows checked before, bodies, steps, leads. **They are leads to be opened again, not sources.** Say in `not_found` which leads did not hold.

## Checklist

### 1. The test
* 1.1 Name, other names, specimen and LOINC code are given, or "none found"
* 1.2 What it measures is said in two or three plain sentences
* 1.3 Units in use are named; a conversion is given only with its source
* 1.4 It says whether results of different laboratories can be compared, with a source

### 2. Search
* 2.1 `searches` lists the words really used, at least one for each: world, Europe, United States, China
* 2.2 For China at least one search was made in Chinese
* 2.3 For each of the four regions there is a row, or an entry in `not_found`
* 2.4 At least one search looked for the society of each disease the test is used for
* 2.5 The documents are the version in force; an older one is used only when no newer was found, and it is said
* 2.6 "Not found" is never turned into "does not exist"

### 3. Every row
* 3.1 The document exists and opens at the address given
* 3.2 It is the original of who said it, or the row says through whom it was read
* 3.3 The quotation is word for word in the document
* 3.4 The quotation holds every number of the row
* 3.5 The unit is that of the source
* 3.6 `low_included` and `high_included` follow the words: "below 5.7" excludes 5.7
* 3.7 Sex, age, ancestry and `for_whom` are those of the source; nothing is added
* 3.8 `kind` is right; `the kinds are not mixed: a goal for people with diabetes is a context_limit, never optimal`
* 3.9 `issuer` and `basis` follow from facts that the review can show
* 3.10 `relation` was looked for: if a body took the value from another, the row says from whom
* 3.11 No row is repeated; the same limit by two bodies is two rows

### 4. Usual values
* 4.1 There is at least one usual range of healthy people, or "not found"
* 4.2 It says how many people were studied and how they were chosen, or "not stated"
* 4.3 Percentiles of a whole population are not called normal
* 4.4 Differences by sex, age and ancestry are given when a source has them

### 5. Limits for a decision
* 5.1 For each disease the test is used for, there is the limit of at least two bodies, or "not found"
* 5.2 It says what the limit leads to: a name, a second test, a treatment
* 5.3 Conditions are there: fasting, repeated test, exclusions
* 5.4 The cases in which the test must not be used for a diagnosis are named, from the sources
* 5.5 Limits of danger are there, or "none found"

### 6. Mild forms
* 6.1 Every step between normal and disease that a body names is there, with the name the body uses
* 6.2 `mild_means` is right, and the text says it in plain words
* 6.3 If bodies start the mild step at different values, both are there and the difference is explained
* 6.4 A mild step is never called a disease, unless the body does

### 7. Optimal values
* 7.1 Each has a name: "according to …"; none is presented as the optimal value
* 7.2 At least one study on outcomes and at least two named persons were looked for; what was found is there, else "not found"
* 7.3 For a study: outcome, number of people, years, and that observation is not proof of cause
* 7.4 For a person: own words with page and date, and what they sell when it is public
* 7.5 `optimal_basis` is right, and the text says it in plain words: a band used only for comparison is not called optimal
* 7.6 It says whether very low values are also linked to harm, if a source does

### 8. What changes it
* 8.1 Diseases that move or disturb the value were searched, with a source for each
* 8.2 Medicines, hormones and supplements were searched, with a source for each
* 8.3 Each effect says its direction, up or down, and whether the true value changes or only the measurement
* 8.4 Pregnancy, altitude, exercise and ancestry are covered or "not found"
* 8.5 No two effects are combined to make a third

### 9. Disagreements
* 9.1 Every pair of rows that disagree on the same thing is named, with both values
* 9.2 The same value in two units is not shown as a disagreement; for tests with two units both are given
* 9.3 The reason is given with a source, or "not known"
* 9.4 Two equal values where one copied the other are not called agreement

### 10. The text
* 10.1 Every number with a unit in the text is in a row, and the row is cited as `[id]`
* 10.2 The text says nothing that the rows deny
* 10.3 Plain words, short sentences; each technical word is explained once
* 10.4 No advice, no dose, no "you should", no "everything is fine"
* 10.5 "In short" can stand alone: usual value, limit of the disease, mild step, whether optimal is debated
* 10.6 "In short" uses one unit for the same test, the one most bodies use; if two cannot be converted exactly, as mg/dL and nmol/L for lipoprotein(a), it says so and does not put them side by side
* 10.7 "What is not known" holds at least two open points
* 10.8 Sections and length are those asked for

## Audit
1. Start fresh. You have never seen this review. Do not trust it, and do not trust your memory.
2. Read `check.json`: a program already tried 3.1, 3.3, 3.4, 10.1 and the layout and length of 10.8. Where it says that a page could not be opened, open it yourself.
3. Open the document of every row that the program could not confirm, and of at least five others.
4. Judge every item. `pass`, `fail` or `na`; `na` only if the item has a condition that is not met. Not fully satisfied is `fail`.
5. Do not correct anything.
6. Write `audit.json`: `{"items": [{"id": "1.1", "result": "pass", "comment": ""}], "false_rows": [{"id": "", "why": ""}], "missing": ["values or bodies that should be there, with an address"]}`. Every item once, in order. A `fail` has a comment that says what is wrong, where, and what would be right, with the source.
