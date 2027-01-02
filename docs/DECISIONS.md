# Decisions

Ticket [#13](https://github.com/hackingbiology/biomarkers-range/issues/13). Every choice made where the [Knowledge Base v0.3](../research/README.md) leaves room, or differs from the owner, from the old rules or from what we found. For each: what was chosen, why, and what would change it. The requirements are in [REQUIREMENTS](REQUIREMENTS.md), the work in [PLAN](PLAN.md).

"KB" is `research/kb-v0.3/`. "arch" is `pipeline/Biohackit_Reference_Range_Pipeline_Architecture_v0.1.md`. "Checked" means: read or fetched by a program on 2 January 2027, from this server.

The order of authority, as the owner set it: the owner's standing rules, then the Knowledge Base, then the old project.

## Part 1. Decisions

### D-1 Two layers: evidence and decision
**Chosen.** Every claim stays in the evidence layer, side by side. On top, a decision for one scope names the set of one source, several sets by context, a conflict, or not enough evidence.
**Why.** The KB asks for a selected range or an honest abstention (README_FIRST; arch 1). The old rule D1 said "we do not choose". Both hold when they are two layers: a decision never changes or hides an evidence row.
**Would change it.** Nothing foreseen.

### D-2 A state for work that no person has signed
**Chosen.** A decision has the state `machine_candidate`, with `pending_state` saying `selected` or `multiple_contextual`. The states `selected` and `multiple_contextual` exist only with a signoff. An evidence row is `machine_verified` or `human_reviewed`, two different words.
**Why.** The owner wants work never to wait for a person, and nothing called reviewed unless a person signed. The KB forbids `selected` without review (arch 4, route E; policy REVIEW) and allows a research release where everything unreviewed is marked (arch 9, point 5). The KB has no name for "all machine checks pass": we add one.
**Would change it.** If the owner wants the unsigned state to have no pending meaning at all, `pending_state` is dropped and the export shows candidates as plain evidence.

### D-3 A signoff binds to a hash
**Chosen.** A signoff names the decision and the SHA-256 of its content. When evidence, rules or the chosen set change, the hash changes and the decision falls back to `machine_candidate` with the reason `SIGNOFF_OUTDATED`.
**Why.** arch 3 asks for reviewer signoff and for a link to the previous decision. Without a hash, a signature would silently cover a value that the person never read.
**Would change it.** A rule that some changes (a corrected link, for example) keep the signature. Not now: simpler and safer.

### D-4 One reviewer, not two
**Chosen.** One named person signs. A second reader is asked only for a number on a scanned page.
**Why.** Old rule R1 asked for two independent readings. The KB asks for "reviewer signoff" and "clinical domain review" and does not ask for two. No reviewer exists today, so asking for two would only delay the first signature.
**Would change it.** The owner asks for two. Then `REVIEW` counts signoffs.

### D-5 A decision takes the set of one source, whole
**Chosen.** For a scope, the engine chooses all rows of one source with the age bands that this source publishes. It never joins strata of two sources and never makes a split of its own.
**Why.** arch 4 route A: a harmonised interval "can be adopted unchanged"; arch 5 and policy PARTITION: a partition needs a published method and validation, which we do not have. Choosing row by row would build a partition that nobody published.
**Would change it.** An approved partition method with real data (see D-9).

### D-6 Scope: measure, kind, region, sex, context. Age is not in the scope
**Chosen.** A scope has sex `female` or `male` and no age. The chosen set carries its ages, and `age_coverage` says which ages it covers. Gaps stay gaps.
**Why.** arch 7: age bins are for reporting only and must not become a clinical partition. If age were in the scope we would have to invent bands. biohack.it selects by the person's age among the rows of a set, which is what its tables already do.
**Would change it.** A consumer that needs one answer for one exact age: `explain.py` can take an age and filter the set, without a new scope.

### D-7 Four regions for the question, real countries on the evidence
**Chosen.** Scopes are asked for WORLD, EU, US, CN. A source keeps the countries of its people, the region of its issuer and its jurisdiction. A source of another country is stored and shown, and does not answer one of the four (reason `REGION_NOT_COVERED`).
**Why.** The owner: world, Europe, United States, China first. The KB: sources should no longer be forced into four codes, and a country is not a mark of merit (arch 2, 4). The KB gives high priority to Canada (CSCC, CHMS, CALIPER), Australia and New Zealand, Brazil, Israel and the United Kingdom (labNorm). Here the owner wins on order; the KB wins on how a source is described.
**Would change it.** The owner adds a region. It is one more value of an enum and one more column of the dashboards.

### D-8 A region is not a quality
**Chosen.** No gate looks at the country or at the name of the issuer to judge a value. `TRANSFER` only asks whether the source itself means its values for that region and for which methods.
**Why.** arch 4: no points, no prestige, no country preference on merit.
**Would change it.** Nothing.

### D-9 Method runs are stored and do not decide
**Chosen.** We implement the methods that work on published endpoints. Their runs are shown, lower and upper limit apart. No method is `approved`, so `CONFLICT` cannot pass by a method run. Two independent sources that differ give `conflict`.
**Why.** policy: `benchmark_status: pending`, `preselected_winner: null`. The benchmark needs single values of people, which we do not have and cannot ask for (no contact with other projects).
**Would change it.** A benchmark on open data of people, then a new version of the rules that lists the approved method and its scope.

### D-10 Which methods are in, and which are not possible here
**Chosen.** In: Lahti distances between limits, Haeckel equivalence limits, SDR for the lower and upper limit as the IFCC global study defines it for a limit (needs the standard error of the limit), Bias Ratio (needs the unsplit interval), HbA1c master equation. Not implemented now: SDR by nested ANOVA, Lahti tail proportions, Gellerstedt–Petersen clustering, Harris–Boyd, Sinton, Ichihara–Kawai, Fraser.
**Why.** The second group needs single values or the spread and size of each subgroup. With two published endpoints these runs would always answer `not_applicable`. The KB itself says not to simulate them.
**Would change it.** Open data of people (NHANES for survey work; the Kenya set on Dryad, whose download asked for a login according to the KB and was not tried by us).

### D-11 Kinds: nine, and `optimal` is split
**Chosen.** `reference_interval`, `population_percentiles`, `decision_limit`, `therapeutic_target`, `context_limit`, `critical_limit`, `analytical_range`, `outcome_association`, `stated_optimal`. A decision is made for four of them. The others are shown side by side.
**Why.** arch 1 lists these and says one is never used for another. The old kind `optimal` mixed a goal of a guideline, a band of a study and an opinion. "Context effect" of the KB (how much a medicine moves a marker) is not a limit: it stays in `knowledge/` and is not a kind now.
**Would change it.** A requirement that needs context effects as data.

### D-12 The 20 markers and the three priorities
**Chosen.** The three priorities (25, 50 and 110 measures) stay as the order of the whole project. The 20 markers of the KB become the **first set**: the first slice of work on the evidence database. `measures/priorities.json` gets the key `first_set`.
- 13 of the 20 are in priority 1: ApoB, LDL cholesterol, Lp(a), triglycerides, HDL cholesterol, HbA1c, fasting glucose, hs-CRP, eGFR, urine albumin-to-creatinine ratio, ALT, hemoglobin, TSH.
- 7 are in priority 2 and are worked early without changing their priority: fasting insulin, GGT, albumin, RDW, white blood cells, ferritin, vitamin D.
- 12 measures of priority 1 are not in the first set. Four are blood tests and come second: total cholesterol, creatinine, cystatin C, potassium. Eight are not blood tests and come third: the two blood pressures, resting heart rate, waist, body mass index, VO2max, grip strength, sleep time. The KB is about laboratory intervals; for these eight a reference interval is mostly not the right kind, and decision limits of guidelines are.
- Lp(a) counts as one marker and is two measures, mass and moles. Both are in the first set. Total cholesterol is shown with the lipids because of the panel rule, also before its turn.
**Why.** The KB says its list is not a ranking of importance (KB v0.2 section 5). The priorities are the owner's. Both can hold.
**Would change it.** The owner's answer to question 5 of REQUIREMENTS.

### D-13 Dashboards
**Chosen.** Static pages written by a program from the release, on the GitHub Pages site that exists.
**Why.** The owner asks for intermediate dashboards. arch 1 says "no dashboards required for MVP": not required is not forbidden, and the owner's request wins. Static pages add no server.
**Would change it.** Nothing.

### D-14 No dependency: our own small validator
**Chosen.** Python standard library, `pdftotext` and `sqlite3` only. JSON Schema is checked by a module of ours that knows the keywords the schemas use: `type`, `enum`, `const`, `pattern`, `minLength`, `maxLength`, `minimum`, `minItems`, `required`, `properties`, `additionalProperties`, `items`, `anyOf`, local `$ref`. The schemas use no other keyword. Rules between fields are checks X1 to X12 in code, not `if`/`then` in the schema.
**Why.** The owner's rule. The package `jsonschema` is on this server and was used once, to prove that the examples are valid and that the schemas are valid draft 2020-12; it is not needed to build.
**Would change it.** A schema that needs a keyword outside the list: first try to say it as a check.

### D-15 Equal builds are equal tables
**Chosen.** Two builds are equal when each table has the same digest. The bytes of the SQLite file are compared too, as information.
**Why.** arch 11 allows a "logical table digest for platform-independent comparisons". See error E-7.
**Would change it.** A fixed SQLite version in CI; then both are checked.

### D-16 Rights
**Chosen.** Three cases for a source: `open` (file may be committed, quotation allowed), `facts_and_locator` (numbers, place and hash; no quotation unless the terms allow it), `not_published`. Unknown counts as `facts_and_locator`. The old quotations of imported rows stay where the import's licence (CC BY 4.0) covers them.
**Why.** Owner: third-party data only when the terms allow, otherwise facts, locator and hash. A number with its unit and its population is a fact. Checked: the Chinese study of 2016 is CC BY-ND, the Chinese study of 2024 and the Haeckel paper are CC BY-NC-ND, the Kenya study is open at PLOS, most others are not open access.
**Would change it.** The owner's answer to question 3.

### D-17 What `machine_verified` needs
**Chosen.** The artifact has the stored hash; the pattern of the locator names the words of the row and of the column and captures `low` and `high`; the captured text equals the stored text, character by character. For a table in XML or CSV the locator is the row key and the column key.
**Why.** arch 2 and 9.3: a number found somewhere in a quotation is not enough. Checked as possible: the Chinese study of 2024 has its tables as XML cells at Europe PMC (analyte, area, sex, age, N, lower limit, upper limit).
**Would change it.** Nothing.

### D-18 Imported rows wait
**Chosen.** The 897 imported rows and the 510 LifeFrom rows are `imported_unverified`. They are shown, and they count for nothing in a decision until their original is read.
**Why.** arch 2 and 6: they are claims of a compiler; LifeFrom rows are mostly values of single hospital laboratories; NHANES percentiles are a survey, not a reference interval. Most would stop at `TRANSFER` anyway.
**Would change it.** Nothing; each row can be promoted by reading its original.

### D-19 The 27 AI reviews are leads
**Chosen.** The rows written by the AI reviews go to `method/ask/leads/`. A lead becomes evidence when `extract.py` proves it in the original.
**Why.** Owner: numbers come from sources and code; AI agreement is not evidence. None of the 27 passed its audit.
**Would change it.** Nothing.

### D-20 Code stays flat in `scripts/`; data in `data/`
**Chosen.** New programs are single files in `scripts/`, one shared module `scripts/brlib.py`. Canonical data are under `data/`, split by origin so that two people never edit one file. Generated: `build/` (not committed), `dash/` and `export/` (committed, checked by `--check`).
**Why.** arch 8 suggests names and says they can change. The old scripts are flat files with no package. The SQLite file is not committed (arch 8).
**Would change it.** Nothing.

### D-21 The old catalog stays until biohack.it moves
**Chosen.** `catalog/`, `table/` and `scripts/build.py` keep working from the old inputs until biohack.it reads the export. Then the catalog pages are written from the database, and `rows/` and `sources/` are removed in one commit.
**Why.** biohack.it pins `catalog/catalog.json` at a commit. README_FIRST: do not silently change semantics.
**Would change it.** Nothing.

### D-22 The export, and what biohack.it must decide
**Chosen.** One JSON file with rows and abstentions. Each row has both the state of its evidence and the state of its decision. It carries every field that the tables of biohack.it have today, plus `region`, `kind`, `decision_state` and `review_state`, which they do not have.
**Why.** Read in biohack.it: `ReferenceRange` allows one row in use for one analyte, age band, sex, ancestry, laboratory and method; two rows that fit one person equally well are refused at loading; a row in use needs a quotation, a text hash and a review verdict; its loader knows no range model yet. Its rules say that when the United States, Europe and China differ each is shown with its name. So it needs a region on a range before it can hold what it promises.
**Would change it.** The design that biohack.it writes for its loader (its R1 task 2 and MVP 1 task 0.4).

### D-23 Release numbers
**Chosen.** `MAJOR.MINOR.PATCH` for the data release, apart from `schema_version` (an integer) and the rules version. A tag is made by the coordinator, never by a program.
**Why.** arch 8: fix the rule in advance; keep data, schema and policy versions apart.
**Would change it.** Nothing.

### D-24 Days in the data
**Chosen.** `retrieved_on`, `checked_on` and the day of a signoff are inputs written in the canonical files by the program that fetched or checked, and are then fixed. A build never reads the clock.
**Why.** arch 11. `checked_on` changes only when a check is run again and the row is written again on purpose.
**Would change it.** Nothing.

### D-25 AI runs
**Chosen.** The repository builds dossiers and holds the prompt and the shape of an answer. It starts no model, on no schedule. The budget of the KB (one million tokens each month) is not taken.
**Why.** The owner's pause on consumption; AGENTS. arch 10 says itself that nothing is activated.
**Would change it.** The owner's yes, each time.

### D-26 "Adults" means women and men
A source that states its people without naming a sex ("adults", "people with diabetes", "adults and children") and prints one value, not split by sex, is read as `sex: all`, with the reason `SEX_NOT_SPLIT_BY_SOURCE` and the place of those words. A source that says nothing on its people stays `not_reported`. For a reference interval the reference people must be stated to include both sexes.
Why: reading every guideline literally left each of them without an answer, though the words do include both. Nothing is filled in: the words that name the people are in the record.
What would change it: a person with medical training who says that the limit holds for one sex.

### D-27 A limit of a guideline names the test, not the tube
For `decision_limit` and `therapeutic_target`, a guideline that names the test but not the specimen passes the gate IDENTITY with the caveat `SPECIMEN_NOT_STATED_BY_GUIDELINE`, when the measure itself has one specimen. The caveat is shown on every page and in the export. For a reference interval nothing changes: an unknown specimen stops the row.
Why: a reference interval describes measurements made in one material; a guideline speaks of the test as laboratories report it. This is our choice, looser than the Knowledge Base (policy IDENTITY), and is marked so that a reviewer can refuse it.
What would change it: a marker for which the limit differs between serum, plasma and whole blood (glucose is one: there the specimen must be stated).

### D-28 A signature binds the numbers
The hash that a person signs covers the content of every candidate row, bounds included, not only its id. An edited number makes the signature void.

### D-29 People review the method, not the values
Owner, 2 January 2027: "There will be no human review; the human will review only the methodology." So:
- No value, row or decision waits for a person, and none will be called "reviewed by a person".
- What a person signs is one exact version of the method: the rules, with their hash. One signature, not one for each result.
- `selected` and `multiple_contextual` mean: made by a program, with a method that a named person signed. Until the method is signed the same results are `machine_candidate`.
- A change of the rules makes the signature void; a change of the data does not, because the signed method is what judges the data.
- Since nobody reads the single values, a second reading by an independent AI looks for mistakes of kind, people, unit and sign. It can only stop a value, never admit one: a remark is settled by reading the document again.
- Every page, and biohack.it, says: "Found and checked by a program in the original document. People review the method, not each value."

This replaces the signature on each decision (FR-24, D-28) and answers open questions 1 and 2 of the requirements: biohack.it may show these values, with that sentence. It differs from the Knowledge Base, which asks for a human review of each selection; the owner's choice wins, and "clinically validated" is never said.

### D-30 "Adults" is an age, as a word
When a document prints "adults", "children" or "older persons" without a number, the age is stored as that word, never as 18 or 65. The gate SCOPE accepts "adults" for the general question, with the caveat `AGE_ADULTS_AS_PRINTED`, and the export gives the word. Where a number is needed, the software that reads the export decides from which age it treats somebody as an adult, and says so. A document that names no people at all stays "not reported".
Why: the Knowledge Base forbids to read a missing age as adult; here the age is not missing, it is printed in words.

### D-31 A summary is not the guideline
A short summary by the authors of a guideline, or the account that a body gives of its own earlier opinion, is stored and shown as a secondary document. It answers a question only when the original cannot be reached by our program, and then with the caveat `SECONDARY_DOCUMENT`. The same holds for a copy of an official standard on another site (caveat `COPY_NOT_COMPARED`).

### D-32 Unknown makes an answer conditional; wrong stops it
The Knowledge Base gives two different results for a question that cannot be settled ("conditional candidate") and for one that fails. Our first engine treated them alike, so a limit as well known as the 5.7% of the ADA gave "no result", because the page does not write for whom it holds.
Now: when the source is a guideline, a national standard or a harmonised study of several centres, the number was found in the original, and the kind, unit and region are right, then gates that answer **unknown** (people, ages, material, which end is included, method not traced) give `conditional_candidate`. The answer carries each condition in words: "the document does not say for which people". Nothing is filled in. A gate that answers **fail** stops the value as before. A full answer always comes before a conditional one; conditional answers that disagree are a conflict.
One study, one laboratory, a survey or an opinion never becomes an answer in this way.

### D-33 Answers by situation
- "Not pregnant" is part of the general question: a value printed for people who are not pregnant answers it, with the words shown.
- When one source prints different values by fasting, material or analyser, the answer is the whole set "by situation" (`multiple_contextual`), never one of them alone.
- A goal exists for somebody: for `therapeutic_target` the risk group, disease or medicine that the source prints is part of the answer and not a reason to refuse it. The set is given by group.

### D-34 Names of the same unit
The same unit written in another way is accepted, each pair listed in `scripts/units.py` with its basis: U/L and IU/L for enzymes; mU/L and mIU/L for TSH; the spellings of mL/min/1.73 m²; 10^9/L and 10^3/µL (equal by powers of ten); mg/L and mg/dL for the same mass. HbA1c in mmol/mol beside the same statement in % is the same value said twice and does not break the set. Mass and moles of Lp(a), and the doubtful nmol/L of ApoB, stay apart.

### D-35 A longer scale is not a disagreement
Two documents that share every cut point of the shorter scale, with the same side for the exact value, agree; the longer scale is given and both are named (fasting glucose: WHO 2006 adds a step to WHO 2019). Two that put the exact value on different sides disagree, also when it is one point only (albumin-to-creatinine ratio in the United States: is 30 mg/g normal?): that stays a conflict, shown with both.
"Venous blood" for hemoglobin is whole blood: no part of it is separated before the measure.

### D-36 The conditions printed around a number are part of it
The second reading (two readers, another AI model, 253 rows) found every number, unit and sign right, and 163 rows without a condition that the document prints nearby: in a note under the table, in the next sentence, in the title. So each row now has:
- **`purpose`**: what the document uses the limit for: `diagnosis`, `classification`, `risk`, `goal`, `reference`, `screening`, `syndrome_criterion` (one of the signs that make up a syndrome), `laboratory_flag` (the laboratory marks the result), `referral` (send to a specialist). The last three never answer a general question. They are shown beside it, with their purpose.
- **`use_notes`**: each condition with its type, the words in short, and the place: `only_for`, `not_for`, `adjust_for`, `confirm_with`, `lasting`, `together_with`, `warning`. They travel with the value to every page and to the export. `only_for` a disease or a syndrome stops the general answer, except for a goal, which is always for somebody and is given with its people (D-33); `only_for` a risk group makes it an answer by situation.
Whoever adds a source must read the notes of the table, the sentence before and the one after, and the document's own warnings, and say so in the extraction file, also when there are none.

### D-37 A better filled form does not win
If a conditional source says something else than a full one, for the same question, both are shown as a disagreement. Before, the full one hid the other: for Lp(a) in Europe a summary hid the consensus of specialists.

### D-38 For whom a region speaks
- A study of some countries of Europe answers for Europe with the countries named ("five Nordic countries").
- A report signed by societies of two regions answers for those two, not for the world.
- One document has one source record. Two records of the same paper share their independence cluster.

### D-39 Written so that it cannot be misread
- A value not included is written so: "from 3.4 to below 4.1", never "3.4 to 4.1".
- Ages that a document gives in completed years stay so: "12 to 14 years" holds until the 15th birthday.
- "Not pregnant" is written in positive words, and never beside "without".
- The reference interval of LDL, total cholesterol and triglycerides says where healthy people fall, with the warning that it is not a goal: in many countries the usual value is higher than the one that guidelines hold to be desirable.
- A critical limit is only one that asks for urgent action.

### D-40 The one who said it first answers
Inside one independence cluster (the same data, or one body repeating another) the document of the body that first states the limit answers; the others are listed as repeating it. The same number with a slightly different sign ("less than 7%", "around 7% or less") inside one cluster is not a disagreement: the other wording is shown beside. Example: the United States Preventive Services Task Force repeats the limits of the ADA, so the ADA answers, with its normal band.

Between independent sources that agree, the longer scale is given, and with scales of the same length an original comes before a summary, also when it is the one with a condition (Lp(a) in Europe: the consensus of the EAS, with the summary of the ESC saying the same).

## Part 2. Errors and contradictions found in the Knowledge Base

Each with the evidence. The KB is not edited: it stays as received.

| # | What the KB says | What we found | Consequence |
|---|---|---|---|
| E-1 | NORIP is cited as PubMed 15195155 (KB v0.2 section 2.2; `source_registry.csv`, row `norip`) | Checked at Europe PMC: 15195155 is a summary in Norwegian in *Tidsskr Nor Laegeforen*. The main paper is PubMed 15223694, DOI 10.1080/00365510410006324, "The Nordic Reference Interval Project 2000: recommended reference intervals for 25 common biochemical properties" (title checked at Crossref) | the source record uses the main paper; the registry id stays as a link |
| E-2 | The pilot compares China and Turkey with "Shah et al. 2018, Table 4", DOI 10.1515/cclm-2018-0152 | Checked: that DOI is the Indian IFCC study ("Reference intervals for 33 biochemical analytes in healthy Indian population"). The Chinese and Turkish values in it are second-hand. The age "18-65 table row" is not from the Chinese or Turkish originals. The paper is not open access, so the 16 rows could not be checked | the pilot results are not used as tests or as evidence; its two functions are a starting point for package D |
| E-3 | arch 6 lists the IFCC global study among "preharmonized candidate RIs" that "may adopt intact" | Read in the copy on the IFCC site (SHA-256 `dc6fcf6b…f074`): part 1 is about methods of derivation and comparison. Its one numbered table gives the profile of each country's study; the values are sent to supplementary tables, country by country. We found no common interval for all countries in the main text | it is a source of country values and of the SDR definitions, not a "WORLD" reference interval. To confirm when the supplements are read |
| E-4 | README_FIRST and KB v0.2 section 4: the own index is removed completely. Addendum sections 1 and 2: "EHI (max-min)/median remains optional descriptive" | the two files of the same package disagree | the newer instruction wins: no index of our own, also not as description |
| E-5 | arch 3 gives seven decision states, several sets by context, and a signoff | `prototype/schema.sql` allows four states and exactly one selected evidence row | the prototype schema is not taken; only its idea of a deterministic staging build |
| E-6 | arch 1: no dashboards for the MVP | the owner asks for them | D-13 |
| E-7 | README_FIRST and arch 2: two builds identical byte for byte | true on one machine. On this server the rebuilt file differs from the one received, because SQLite writes its version in the file (`research/README.md`); the tables are identical | D-15 |
| E-8 | KB v0.2 section 2.3 gives one address for "WS/T 404, WS/T 402 and WS/T 461-2024" | Checked (SHA-256 `357a8d14…6fa2`): the file is WS/T 461—2024 only. Its section 8.2 says that, according to DCCT and other studies, the reference interval of HbA1c is 20 to 42 mmol/mol or 4.0% to 6.0%, and that a laboratory may check that it fits its people | the HbA1c claim is confirmed as printed. It is an interval taken from the literature, not measured on Chinese reference people: this is stored in the cohort. WS/T 404 parts 1 and 2 still have to be found |
| E-9 | The simplified Lahti criteria (0.25 and 0.75) are cited to PMC1320174 | Checked: that is a review of 2005 in *Clin Biochem Rev* ("Making the most of a patient's laboratory data"), a second-hand source. Lahti 2002 (DOI 10.1093/clinchem/48.2.338) is not open access | the thresholds enter the registry as `not_reproduced` until read in Lahti 2002 **Update from package D:** the 2002 paper itself is readable in an Internet Archive copy, so 0.25 and 0.75 are now read there ("≥ 0.75", as the Knowledge Base says). For a ratio of spreads above 1.5 the paper recommends to partition; the Knowledge Base said "review". |
| E-10 | `policy_proposal.json`, PROVENANCE: "extracted bounds verified"; the dossier contract speaks of "permitted excerpts" | arch 3 says a quotation only where licensed | PROVENANCE asks for locator and hash; the quotation is optional (D-16) |
| E-11 | The pilot code computes `sqrt(cve - 0.25)` | it has no guard: an interval so narrow that the empirical CV is below 0.25% raises an error. The sodium check of the KB itself passes here (2.183 and 2.312 against 2.18 and 2.31) | package D adds the guard and returns `not_applicable` |
| E-12 | Two counts of LifeFrom reference intervals for the same markers: `staging_report.json` (for example albumin 10, HDL 4) and `priority_coverage.csv` (albumin 8, HDL 2) | not an error: the second leaves out harmonisation bodies (431 rows of 478). The files do not say it beside the numbers | our dashboards always name the denominator |
| E-13 | KB v0.2 section 4 gives the HbA1c equation NGSP = 0.09148 × IFCC + 2.152 and cites DOI 10.2337/dc10-0953 "to verify" | Checked at Europe PMC: the DOI is the 2010 consensus statement, open access (PMC2909083). The equation itself was not read there by us. Printed pairs do not all follow it after rounding: 47 mmol/mol gives 6.45 | the test uses pairs printed in one source, in the direction and with the rounding that the source states |

What the KB states and we confirmed: the DOIs of the two parts of the IFCC global study, of the Asian project, of Haeckel 2016 (Crossref: CC BY-NC-ND), of the Kenya study and of its correction, of the Ghana study, of the Chinese studies of 2016 and 2024, of the Brazilian insulin study, of CSCC 2023 and 2025; the counts of the staging prototype (1,422 = 912 + 510; 600 reference intervals; 13 of 20 markers with at least one); the labNorm coverage counts against `priority_coverage.csv` (14 and 11 of 20).

## Part 3. What the Knowledge Base asks and cannot be done here

| Asked | Why not | Instead |
|---|---|---|
| Benchmark of all partition methods on single values of people, with hold-out and external validation (arch 5; research concept) | no such data in the open for the four regions; asking the authors is contact with other projects | functions with published examples as tests; runs only where the inputs exist |
| Ask IFCC TF-GRID, NORIP, authors for exports and raw data (arch 6) | no contact without the owner's yes, each time | listed as leads in the register of sources |
| Clinical review and signoff (arch 4, 12) | no reviewer | `machine_candidate`; O10 shows 0 |
| CLSI EP28 as a base for rules (arch 4) | the document is sold | cited only; no rule rests on its text |
| Monthly updates by AI agents with a token budget (arch 10) | paused by the owner | `make fetch` and the weekly check of hashes, which use no AI |
| Import of labNorm models, CALIPER, the Manchester handbook (arch 6) | rights not clear; outside the four regions or outside adults | register of sources, status lead |
| Optimal ranges from risk curves on NHANES with linked mortality (KB v0.2 section 5) | heavy work with its own method questions; outside the four kinds we decide | published bands are stored as `outcome_association` |
| Audit of 500 software products | outside the product | kept in `research/` |
| The same SQLite bytes on every machine | SQLite version | D-15 |
| 20 of 20 markers with a reference interval for each region | the sources do not exist, above all for the United States | 20 of 20 with a stated result and its reasons |
