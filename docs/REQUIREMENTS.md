# Requirements

Ticket [#13](https://github.com/hackingbiology/biomarkers-range/issues/13). This is the single requirements document of Biomarkers Range after the [Knowledge Base v0.3](../research/README.md). The choices behind it are in [DECISIONS](DECISIONS.md). The work packages are in [PLAN](PLAN.md). The shapes of the data are in [`schema/`](../schema/). The rules are in [`method/rules-v2.json`](../method/rules-v2.json).

Where this page differs from METHOD, GOALS, ROADMAP or `method/rules.json`, this page wins, because the owner decided that the Knowledge Base is more authoritative than what was done before. Those pages are aligned by work package I.

**Not medical advice. Nothing here is clinically validated. Values are found and checked by a program in the original document. People review the method, not each value.**

## 1. Purpose

Biomarkers Range is an open evidence database of reference values. It keeps every claim of every source, with the exact place where a program finds the number again. For one exact question it then gives one of five answers: the set of one source, that set with a condition when the document leaves something unsaid, several sets by situation or context, a conflict, or not enough evidence. Each answer comes with its reasons. The first user is biohack.it.

The first catalog showed every value side by side and decided nothing. That stays true for the evidence. The new part is the answer for a scope, made by rules that a program applies.

## 2. Users

| User | What they need | What they get |
|---|---|---|
| biohack.it | a file it can load without typing a number, with the true review state of each row | `export/biohackit/ranges.json` at a fixed commit, with a contract and a fixture |
| A person who reads the site | for one marker: which values exist, for whom, who says so, what was chosen and why not the others | pages and dashboards generated from the data |
| A person who works on the data | to see what is missing and what is blocked, and by which gate | dashboards of the intermediate state |
| A reviewer with medical training | one exact content to sign or reject | a decision with a hash, and the dossier of the marker |
| A program or an AI assistant | the whole database, offline | SQLite, CSV and JSONL in a release, with a manifest |
| Another project | to contest a value or a rule | stable ids, reason codes, `explain`, `diff` |

## 3. Outcomes

Each outcome is a number that a program computes from the data. The dashboards show them. None is a target with a date.

| # | Outcome | How it is computed |
|---|---|---|
| O1 | The database is rebuilt offline, twice, with the same result | `make check` builds twice in two empty folders and compares the digest of every table and the bytes of every JSONL and CSV file. Exit 0 |
| O2 | Every scope of the first set has a stated result | `scripts/coverage.py`: scopes of the first set whose decision state is not `not_evaluated`, over all scopes of the first set. Shown by state |
| O3 | Share of evidence that a program found again in the original | rows with status `machine_verified`, over all rows, by kind and by `through`. On the first catalog: 13 of 912 |
| O4 | Every exported row can be traced | rows of the export with `artifact_sha256`, `locator` and `checked_on` set, over all rows of the export. Must be 1 |
| O5 | No number without a way back | rows with status `machine_verified` for which `scripts/extract.py --check` does not find the numbers at the locator. Must be 0 |
| O6 | biohack.it can load the export | the contract test passes on the fixture; count of exported rows by `review_state` |
| O7 | Published methods give their published numbers | tests of `tests/test_methods.py` that pass, over the published examples listed in `method/partition/registry.json` |
| O8 | Every decision explains itself | candidates with at least one reason code or disposition `selected`, over all candidates. Must be 1 |
| O9 | Every old row is accounted for | the 912 rows of the old catalog and the 510 rows of LifeFrom that map to exactly one evidence record, over 1,422. Must be 1 |
| O10 | The method is signed | whether a named person signed exactly this version of the method, by whom, and which version. One signature, not one for each result. It is shown, never hidden |
| O11 | Independent sources, not rows | independence clusters with at least one eligible row, for each marker and region |

## 4. Glossary

### Kinds of value
One kind is never used in place of another. The definitions are in `method/rules-v2.json`, key `kinds`.

| Kind | It answers | A decision is made |
|---|---|---|
| `reference_interval` | where does the central part of a defined reference population fall? | yes |
| `decision_limit` | from which value is a disease, or a step before it, named? | yes |
| `therapeutic_target` | which goal does a guideline give to a treated person or a risk group? | yes |
| `critical_limit` | which value asks for urgent action? | yes |
| `population_percentiles` | where do the people of a survey fall? | no: shown as it is |
| `context_limit` | what holds only with a medicine, a condition, a state? | no: shown with its context |
| `analytical_range` | what can the method measure? | no |
| `outcome_association` | which band does a study link with the lowest rate of an outcome? | no: shown with the study |
| `stated_optimal` | which value does a named person or body hold to be best? | no: shown with the name |

The old kind `optimal` becomes `stated_optimal`, `therapeutic_target` or `outcome_association`.

### States of an evidence row
`imported_unverified` → `machine_verified`. Beside them: `contested`, `withdrawn`, `superseded`.
- **`machine_verified`** means only this: a program found exactly these numbers at the stated row and column of a file with the stated hash. It says nothing on whether the value is right for a person.
- No row is reviewed by a person. A second, independent AI may read a value again and leave a remark in `data/audits/`; an open remark or a confirmed mistake stops the row, and a remark can never admit one.
- What AIs said is in the field `ai_review`. It is never a state.

### States of a decision
`not_evaluated`, `insufficient_evidence`, `conflict`, `not_applicable`, `machine_candidate`, `conditional_candidate`, `selected`, `multiple_contextual`, `conditional`, `withdrawn`.
- **`machine_candidate`** means: every gate passes, and this version of the method is not signed by a person. The field `pending_state` says what it becomes when the method is signed.
- **`conditional_candidate`** means: no gate fails, the number was found in the original document of a guideline, a standard or a harmonised study, and some gate answers "unknown" (for which people, which ages, which material, whether a limit is inside, to which method the measurements are traceable). The answer carries each condition in words, and nothing is filled in. A full answer always comes before one with a condition.
- **`selected`**, **`multiple_contextual`** and **`conditional`** mean the same results, made by a program with a method that a named person signed. `multiple_contextual` is several sets by context, or the set of one source that prints different values by situation (fasting, material, analyser, or the group that a goal is for). `conditional` never becomes `selected`.

### Other words
- **Scope**: the exact question. Measure, kind, region, sex, context.
- **Set**: the rows of one source for one scope, with the age bands that the source publishes. A set is taken whole.
- **Gate**: a question with the answers pass, fail, unknown, not applicable. Answered from fields of the data.
- **Locator**: artifact, page, table, row and column where the numbers are.
- **Artifact**: one exact file of a source, fixed by its SHA-256.
- **Independence cluster**: sources that rest on the same data or copy each other.
- **First set**: the 20 markers of the Knowledge Base.
- **Release**: SQLite, CSV, JSONL and a manifest, built from the canonical files at one commit.

## 5. Functional requirements

Each has: the statement, why (section of the Knowledge Base, or the owner), and a test that a program runs. "KB" is `research/kb-v0.3/`; "arch" is its `pipeline/Biohackit_Reference_Range_Pipeline_Architecture_v0.1.md`.

### Build and reproducibility

**FR-1 Canonical files.** The only inputs of a build are the JSONL files under `data/`, the JSON files under `measures/` and `method/`, and the schemas. One record for each line, sorted by id, keys in the order of the schema, UTF-8, line feed, decimals as text, `null` written out.
Why: arch 3. Test: `python3 scripts/validate.py` writes every file again in memory and fails if one byte differs (check X2).

**FR-2 Schema validation with the standard library.** Every record is valid against its schema in `schema/`. The validator is our own small module and supports only the keywords that the schemas use.
Why: arch 12 phase 1; owner: no dependency. Test: `python3 scripts/validate.py` exits 0; `tests/test_schema.py` proves that each example in `schema/examples/` passes and that each of its mutated copies fails.

**FR-3 Cross-field checks.** `validate.py` runs the checks X1 to X13 of [PLAN](PLAN.md#checks-x1-to-x13).
Why: arch 12 lists the faults to catch. Test: `tests/test_validate.py` has one fixture for each fault of that list: swapped bounds, `>` against `>=`, truncated source, stale hash, missing age, unknown specimen, conflicting units, duplicate publication, wrong source type, no lower bound, a misleading number in the next cell. Each must fail with its check.

**FR-4 Deterministic release.** `make build` reads no clock and no network, and writes `build/release/`: `reference.sqlite`, `evidence.csv`, `decisions.csv`, `decisions.jsonl`, `runs.jsonl`, `coverage.json`, `manifest.json`.
Why: arch 3, 8, 11. Test: `make check` (O1). `tests/test_build.py` fails if a build module imports `datetime`, `time`, `random`, `urllib` or `socket`.

**FR-5 Manifest.** `manifest.json` holds: release, schema version, rules version and hash, the hash of each input file, rows and digest of each table, and the versions of Python, SQLite and pdftotext. It does not hold its own hash or a time.
Why: arch 11. Test: `tests/test_build.py` computes the digests again and compares.

**FR-6 Same result on another machine.** Two builds are equal when the digest of each table is equal. The bytes of the SQLite file are compared only when the SQLite version is the same.
Why: the Knowledge Base asks for identical bytes; on this server the file differed only by the SQLite version ([research/README](../research/README.md)). Test: `make check` compares table digests; it prints the byte comparison as information.

**FR-7 Diff.** `make diff PREVIOUS=<folder or tag>` writes `changes.jsonl` (schema `change`) and a summary in Markdown: what was added, removed or changed, with the reason and what a reader would notice.
Why: arch 11. Test: `tests/test_diff.py` with two invented releases: one bound corrected, one source withdrawn, one rule changed. The three changes are found with the right `change_type`, and an unchanged decision gives no line.

**FR-8 Explain.** `python3 scripts/explain.py <measure> --kind K --region R --sex S` prints, from the release only: the state, the chosen set with source and locator, every other candidate with its reason codes, the gates, the runs, the caveats, the review state. No AI is called.
Why: arch 8, 11. Test: `tests/test_explain.py` on the fixture release; O8.

### Evidence

**FR-9 Nothing is lost.** Every row of the old catalog (912) and every row of LifeFrom lab-reference-ranges at its fixed commit (510) becomes one evidence record with `through`, `legacy_id` and status `imported_unverified`, or is listed in the migration report with a reason.
Why: arch 2, 12 phase 0; README_FIRST "preserve existing source provenance". Test: `python3 scripts/migrate.py --check` counts 1,422 and O9 is 1.

**FR-10 The 13 verified rows stay verified.** The rows of `rows/blood.json` that `scripts/sources.py` proves today are `machine_verified` as soon as `extract.py` proves them again with a locator that names row and column. Until then they say `LOCATOR_TO_BE_WRITTEN`. The two rows on a scanned page are `imported_unverified` with the reason `SCANNED_PAGE_ONE_READER`.
Why: old rule N2; arch 2 "upgrade the value validator". Test: `python3 scripts/extract.py --check --cached`.

**FR-11 A number is proved at its place.** A row is `machine_verified` only if `scripts/extract.py` finds its low and high at the locator: the pattern is anchored on the words of the row and of the column, not only on the numbers. A number that is merely somewhere in a quotation is not enough.
Why: arch 2, 9.3. Test: the fixture "misleading number in the next cell" fails; O5 is 0.

**FR-12 Original first.** A row taken from another project counts for a decision only after its original was fetched and the numbers found there. Then it is a new revision with `through` unchanged and a locator in the original. A summary by the authors of a guideline, the account that a body gives of its own earlier opinion, and a copy of an official document on another site are stored as such. They answer only when the original is not at hand, and then say so beside the value. A source that is superseded is kept and never answers as current. Two numbers that are the range in which a source puts one limit are shown as that, never as a band of values, and answer no question.
Why: old rule S3; arch 6; owner. Test: gate PROVENANCE gives `unknown` with `ORIGINAL_NOT_READ` for every row with `through` other than `own` and no artifact.

**FR-13 Primary sources of the first set.** For each of the 20 markers and each of the four regions, the primary harmonised sources and official standards are read in the original, and every interval is stored with source, cohort, stratum, locator and hash. Where nothing is found, a written "not found" with the search is stored.
Why: arch 6, 12 phase 2: "20 of 20 evidence inventory with explicit gaps; do not promise 20 of 20 validated selection". Test: O2; `coverage.json` has a cell for each marker, region and decided kind, and no cell is `not_searched` when the release is tagged.

**FR-14 Four states for what is missing.** Sex, age, specimen, fasting and assay say `not_reported`, `unknown`, `not_applicable` or `all` in words. An empty field is not allowed. A missing lower bound is never zero. A missing age is never "adult". An age that the document prints as a word ("adults", "children", "older persons") is stored as that word, read at its place, and never turned into a number. A source that names its people without a sex and prints one value holds for women and men, and says so beside the value; for a reference interval the reference people must be stated to include both. What stays unknown makes an answer conditional and is named in it.
Why: arch 3; policy NO_MISSING_INFERENCE; owner. Test: schema; invariant NO_MISSING_INFERENCE; `tests/test_gates.py`, `tests/test_extract.py`.

**FR-15 Kind as printed, kind assigned, and what the limit is for.** Each row keeps what the source calls its number (`kind_source_label`), the kind we assign (`kind`), and what the document uses it for (`purpose`): to name a disease, as a band of a scale, to mark a risk, as a goal, as a reference, for screening, as one sign of a syndrome, as a flag of the laboratory, for referral to a specialist, or because the value asks for urgent action. A sign of a syndrome, a flag and a referral never answer a general question; they are shown beside the answer with their purpose. A critical limit answers only when the document asks for urgent action at that value. A band of a scale is shown as a band, not as a disease. A number whose purpose nobody read answers nothing.
Why: arch 1; the second reading found limits shown without what they are for. Test: schema; gates KIND and SCOPE; `tests/test_gates.py`, class `Purpose`.

**FR-15b The conditions printed around a number are part of it.** Each row carries `use_notes`: what the document prints in a note under the table, in the sentence before or after, in the title, and in its own warnings. Each note has a type (only for, not for, to be adjusted for, to be confirmed with, only when it lasts, read together with, warning), the words in short and the place, which a program finds again. Whoever adds a source says so also when there are none. The notes travel with the value to every page and to the export. A limit that holds only for a disease or a syndrome does not answer the general question; a value only for a risk group, and a goal for a disease or a group, is an answer by situation with the group named first.
Why: the second reading by an independent AI found every number, unit and sign right, and many rows without a condition printed nearby. Test: `tests/test_extract.py` (a row without its notes is refused; a note is found again); `tests/test_gates.py`; `tests/test_export.py`.

**FR-16 Steps between normal and disease.** A decision limit that is one step of a scale carries `stage`: its name, its kind (risk of a disease, disease without symptoms, band of a scale, disease, normal) and its order. The steps of one source for one marker form one set.
Why: owner's earlier wish; `knowledge/stages.json` already has them. Test: `tests/test_migrate.py`: every row of `knowledge/stages.json` with a source is an evidence record with `stage`.

**FR-17 Optimal values by name.** A value that a person or a body holds to be best is `stated_optimal` and always carries `stated_by`. For a person, the source carries what they sell or are paid for, as they state it. No decision is made among them.
Why: owner's earlier wish; arch 1. Test: checks X6; export rows of this kind have `decision_id` null.

**FR-18 ApoB and Lp(a) with the lipids.** Every page, dashboard and export that shows a lipid shows ApoB and Lp(a) too, also when there is no value. Lp(a) in mass and in moles are two measures and are never converted.
Why: owner's earlier wish (`measures/panels.json`); KB v0.2 section 5. Test: check X11; `tests/test_dashboards.py` finds both in the lipid rows; gate IDENTITY fails with `FORBIDDEN_CONVERSION`.

**FR-19 Rights are kept apart from merit.** Each source has `rights`. A file under copyright is never committed. A quotation is stored only when the terms allow it. Otherwise the row has the numbers, the locator and the hash.
Why: owner; KB README_FIRST; arch 4. Test: check X8; `git ls-files` holds no artifact whose source is not `open`.

### Methods

**FR-20 Published methods only.** The methods of the Knowledge Base that need only published endpoints are implemented as the papers write them: Lahti distances, Haeckel equivalence limits, the two SDR of the IFCC study for a limit, the Bias Ratio, and the HbA1c master equation. Each threshold has its source and locator in `method/partition/registry.json`. There is no index of our own.
Why: KB v0.2 section 4; README_FIRST. Test: `tests/test_methods.py` gives the numbers that the papers print (O7). A method without a published numeric example that we could read is marked `not_reproduced` and cannot be `approved`.

**FR-21 A method says when it does not apply.** A run has status `completed`, `not_applicable`, `indeterminate` or `error`, with reasons. Without the inputs that the method asks for (the spread of the population, a pooled interval, single values of people) the run is `not_applicable`. Nothing is estimated to fill the gap.
Why: KB v0.2 section 4 "do not simulate"; arch 5. Test: `tests/test_methods.py`: SDR by nested ANOVA on two published endpoints returns `not_applicable` with `METHOD_INPUTS_MISSING`.

**FR-22 Runs do not decide yet.** No method is `approved` until a benchmark on real people's data exists. Runs are stored and shown, lower and upper limit apart.
Why: policy `benchmark_status: pending`, `preselected_winner: null`. Test: `registry.json` has no method with `approved: true`; invariant in `tests/test_gates.py`.

### Decisions

**FR-23 Gates.** For each scope, `scripts/decide.py` answers the gates of `method/rules-v2.json` for each evidence row of the measure and stores the answers with reason codes.
Why: arch 4; policy. Test: `tests/test_gates.py`, one invented fixture for each gate and each answer.

**FR-24 States.** The decision table of `rules-v2.json` gives the state. A set with a gate that fails never answers; neither does a number that no program found in the original, a superseded source, one study, one laboratory, a survey or a copied list. A full set gives `machine_candidate`; a set with unknown answers gives `conditional_candidate`. They become `selected`, `multiple_contextual` or `conditional` when one signature in `method/signoffs.jsonl` carries the hash of the method files. A change of the method makes the signature void; a change of the data does not.
Why: owner: people review the method, not each value; the Knowledge Base tells an unresolved question from a failed one. Test: `tests/test_gates.py`: without a signed method no decision is `selected`; a signature on another version of the method gives `METHOD_SIGNOFF_OUTDATED`; an unknown gives a conditional answer that carries its condition; a fail always stops.

**FR-25 A set is taken whole.** A decision chooses the rows of one source for the scope, with the age bands that the source publishes. It never joins strata of two sources and never makes a new split.
Why: arch 4 route A "adopt intact", arch 5, policy PARTITION. Test: invariant NO_AVERAGE; gate PARTITION.

**FR-26 No choice between sources that differ.** When eligible sets of independent sources differ and no approved method settles it, the state is `conflict` and all are alternatives, each given with what its document leaves unsaid. Like is compared with like: the same situation, a sex and ages that meet, units with a stored factor or another name of the same unit, and steps of a scale as scales. A longer scale that holds every cut point of a shorter one, with the exact value on the same side, agrees with it, and the longer is given. Two scales that put the exact value on different sides disagree, also for one point. One source that prints different values by situation gives one answer, the whole set.
Why: old rule D1; policy CONFLICT; owner. Test: `tests/test_gates.py`: two invented standards; scales with a step more; the same value on another side.

**FR-26c One body, one voice; no source vanishes.** Inside one independence cluster the document that states a limit first answers; a document that repeats it (it derives from, adopts, quotes or translates the first, or shares its issuer) is listed as repeating, also when it is the better filled one. The same number with another wording of the sign ("less than" beside "or less") is not a conflict: the other wording is a caveat. Every source that could answer is in the decision: chosen, one of those that disagree, or listed beside the answer as repeating, saying the same, or not comparable (D-40).

**FR-26d The longer scale and the original come first.** Among sources that say the same, the longer scale is given, then an original before a summary, also when that one is the source with a condition: the answer is then one with a condition, and the fuller form is listed as saying the same (D-35, D-31).

**FR-26b A better filled form does not win.** A full answer comes before one with a condition only when the two say the same, or speak of other people. A conditional source that says something else than a full one, for the same question, is shown beside it as a disagreement.
Why: owner: a summary must not hide a consensus of specialists because its form is better filled. Test: `tests/test_gates.py`, class `Conditional`.

**FR-27 AI agreement changes nothing.** No state depends on `ai_review`.
Why: owner; policy NO_AI_VOTE. Test: invariant NO_AI_VOTE.

**FR-28 Regions.** Scopes are made for WORLD, EU, US and CN. Evidence keeps its real countries. A source of another country is kept and shown, and does not answer one of the four. A study of some countries of Europe answers for Europe with the countries named. A report signed by bodies of two regions answers for those two, not for the world. One document has one source record; two records of the same paper share their independence cluster.
Why: owner; arch 2. Test: gate TRANSFER gives `REGION_NOT_COVERED` for an invented Canadian source in an EU scope; a joint report answers for its regions only; check X1.

### Dashboards

**FR-29 Static dashboards.** `make dashboards` writes HTML pages under `dash/` from the release, with no server and no script from another site. They are part of the GitHub Pages site.
Why: owner asks for intermediate dashboards; the Knowledge Base only says they are not required. Test: `python3 scripts/dashboards.py --check` fails when a page is older than the data.

**FR-30 What they show.** Coverage (marker by region and kind, with the state), evidence (rows by status, kind, origin, cluster), decisions (state and reasons for each scope), gates (which gate stops how many rows), sources (rights, hash, in force or not, reached or not), methods (runs by status), migration (old rows by fate), outcomes O1 to O11.
Why: arch 7. Test: `tests/test_dashboards.py`: every number on a page equals the number in `coverage.json`.

**FR-31 Readable by everybody.** Pages work from 320 px, say nothing by colour alone, and each state is a word. Each page says at the top: not medical advice; "Found and checked by a program in the original document. People review the method, not each value."; and whether this version of the method is signed, and by whom.
Why: rules of biohack.it, which this site shares. Test: `tests/test_dashboards.py` looks for the notice and for the word of each state beside its mark.

**FR-31d The phone is the main layout.** On a marker page the answers come first, each as a card at every width: question, state, values with their warning and notes, source with its link; the reasons, the words of the rules and the ids are folded under "Why this answer". The questions without a result follow in one short list by region with the main reason. Below 800 px every table that holds a value becomes cards; nothing of a value or of its warning is cut or scrolled sideways. The first page says in one line how many values were read a second time, how many changed since, and how many never were.

**FR-31c What a reader sees first.** Under a reference interval of LDL cholesterol, total cholesterol or triglycerides the page says, in the size of the text, "This is where people of that group fall. It is not a goal.", and lists beside it the flags and goals of the same region with their purpose, also when they do not answer; the same caveat is the first of the export. A value is shown in the unit that its source prints. The chosen values are in order: adults first, then the other ages, and the steps of a scale from the lowest. A note shared by every value is written once. The reasons of a question without a result come only from sources of its region. "The document warns" is only for what the document says; what we remark is "Our remark". A conflict shows the notes of each side.

**FR-31b Written so that it cannot be misread.** A value that is not included is written so: "from 3.4 to below 4.1", never "3.4 to 4.1". "Not pregnant" is written once and in positive words. The reference interval of LDL cholesterol, total cholesterol and triglycerides says where healthy people fall, with the warning that it is not a goal. A critical limit is only one that asks for urgent action. Each value says whether it was read a second time by an independent AI; a revision changed after that reading says that it is not yet read a second time, and a remark on an older revision does not stop the newer one.
Why: owner; the remarks of the second reading. Test: `tests/test_dashboards.py`.

### Export to biohack.it

**FR-32 One file.** `make export` writes `export/biohackit/ranges.json`, valid against `schema/biohackit_export.schema.json`. It holds only rows whose evidence is `machine_verified`, and never a row of the voice `commercial`.
Why: owner; `docs/research/biomarkers-range.md` of biohack.it. Test: `tests/test_export.py`; O4.

**FR-33 True review state.** Each row says `review_state`: `machine_verified`, or `method_approved` when a named person signed the version of the method that made its decision; then `signed_by` is set. A row with a condition, and each value of a conflict, carries in `caveats` and `caveat_words` what its document leaves unsaid.
Why: owner. Test: `tests/test_export.py`: without a signed method no row is `method_approved`; a conditional row without its condition breaks the contract.

**FR-34 What biohack.it can load.** The row has the fields that its tables and its loader take: LOINC code, bounds as text with `low_included` and `high_included`, unit as printed and UCUM code, sex as `F`, `M` or null, age limits in whole years with `age_from_included` and `age_to_included`, population, method, and a source with name, version, licence, address and day.
Why: `backend/terminology/models.py`, `seed/README.md` and MVP 1 design 4 of biohack.it. Test: the contract test in `tests/test_export.py` repeats, on the fixture, the checks that need only the file: one code for one measure, bounds in order, at least one bound, age below age, no two rows of one region that fit the same person equally well.

**FR-35 Abstentions are exported.** Scopes without a value are in `abstentions`, with state and reasons, so that the site can say why nothing is shown.
Why: MVP 1 design 8 of biohack.it: a missing row is a state with a code. Test: `tests/test_export.py`: rows and abstentions together cover every scope of the first set.

**FR-36 Fixed version.** biohack.it reads the file at a commit. The export holds the release and the rules version. A change of shape raises `schema_version` and is announced in an issue first.
Why: METHOD, boundary with biohack.it. Test: `tests/test_export.py` compares `schema_version` with the schema.

### AI dossiers

**FR-37 Deterministic dossier.** `make dossier MARKER=<id>` writes `dossiers/<id>.json` from the release: identity, every evidence row with locator and state, the coverage, the decisions with reasons, the runs, the open gaps, the hashes. Same input, same bytes.
Why: arch 9; `pipeline/AI4L_Consensus_Dossier_Contract_v0.1.md`. Test: `tests/test_dossier.py` builds twice and compares; no field holds a time.

**FR-38 What an AI returns is a lead.** An AI answer is stored under `method/ask/runs/` with model, prompt hash and dossier hash. A finding becomes evidence only when `extract.py` proves it in the original. No AI is called in a build, a query or a test.
Why: arch 1, 9; REPRODUCIBILITY rule 8. Test: `tests/test_build.py` (no network); invariant NO_AI_VOTE.

**FR-39 No AI run without a yes.** The repository holds the dossier, the prompt and the shape of the answer. It starts no model. Runs wait for the owner's yes, because of the pause on consumption.
Why: owner's pause; AGENTS. Test: none by program; stated in AGENTS.md.

## 6. Data requirements

| # | Statement | Why | Test |
|---|---|---|---|
| DR-1 | A measure has an exact identity: LOINC codes with their release, property, specimen, unit, UCUM code | arch 3 | `schema/measure.schema.json`; X1 |
| DR-2 | A source has a type, a voice, a status, the region of its issuer, the countries of its people, its jurisdiction, an independence cluster, its relations and its rights | arch 3 | `schema/source.schema.json` |
| DR-3 | An artifact has an address, a SHA-256, a size, the day it was taken and the hash of its text | arch 3; REPRODUCIBILITY 2 | `schema/artifact.schema.json`; `extract.py --check` |
| DR-4 | A cohort says who the people are, how they were chosen, how many, and its strata | arch 3 | `schema/cohort.schema.json` |
| DR-5 | An evidence row has bounds as printed, inclusion of each bound, unit, quantiles and confidence limits when the source gives them, sex, age, context, purpose, use notes, locator, status. The words of a context and of a note are positive, and a flag says "not": "pregnant" with `negated`, never "nonpregnant" or "without". An age that the document gives in completed years says so, and "12 to 14" then holds until the 15th birthday | arch 3; owner | `schema/evidence.schema.json`; X3, X4, X10, X13 |
| DR-6 | A derived row names one parent and a stored factor with its source | arch 3; old rule N1 | X9 |
| DR-7 | An id is stable through corrections; a correction is a new revision; the old one stays | arch 3, 11 | X1; `tests/test_diff.py` |
| DR-8 | A decision holds every candidate with gates and reasons, and a hash of its content | arch 3, 11 | `schema/decision.schema.json`; X12 |
| DR-9 | Ethnicity and ancestry stay in the words of the source, for research only | policy DESCRIPTORS | invariant DESCRIPTORS |
| DR-10 | Test data are visibly invented: "Marker B", "Standard A", `0000-0` | rules of biohack.it | `tests/test_fixtures.py`: no id of `data/` appears under `tests/` |
| DR-11 | No date of a build is in any generated file. Days that are data (taken on, checked on, signed on) are inputs | arch 11 | FR-4 |
| DR-12 | A search for a marker, region and kind is a record: where, with which words, which day, and the result. "Not found" and "not reachable" are results | GOALS 7; arch 7 | `schema/search.schema.json`; FR-13 |

## 7. Non-goals

- No API, no server, no account, no database service. The release is files.
- No medical advice, no reading of one person's result, no score of health, no single "right" value.
- No index of our own to measure how much sources differ, and no weight by journal, country or fame.
- No new reference interval computed by us from people's data. We reuse what was published for its exact scope.
- No correction of a value by ethnicity or ancestry.
- No optimal range computed by us from mortality data. What is published is stored as `outcome_association` with its study.
- No import of labNorm models, of the Manchester handbook table or of other sets whose rights are not clear. They stay leads in the register of sources.
- No audit of 500 software projects. What the Knowledge Base found is kept in `research/`.
- No monthly automatic update by AI agents now.
- No claim of novelty, of conformity to a regulation, or of clinical safety.

## 8. The old project: kept, migrated, replaced

### Kept
| What | Why |
|---|---|
| `scripts/fetch.py`, `imports/PINS.json` | imports at a fixed commit with a hash already work |
| The way of `scripts/sources.py`: download, hash, find again | it is the base of `extract.py`, which adds the place |
| `scripts/units.py`, `measures/molar-masses.json` | conversions with a stored factor |
| The ids of `measures/measures.json` | biohack.it and every old row use them |
| `measures/panels.json` | the owner's rule on ApoB and Lp(a) |
| `market/`, `eu/`, `inventory/`, `knowledge/` | pages of knowledge; they are not the database and do not change |
| `ai4l-biomarkers/`: prompts, tools, 27 reviews | the method of audit; its rows are leads |
| REPRODUCIBILITY rules 1 to 9, licences, English only, GitHub Pages | they agree with the Knowledge Base |
| The rule that nothing is averaged and every claim stays | old D1, now the evidence layer |

### Migrated
| What | To | Note |
|---|---|---|
| 912 rows of `catalog/catalog.json` | `data/evidence/legacy/` | 897 `imported_unverified`; 13 `machine_verified`; 2 on a scanned page |
| 510 rows of LifeFrom lab-reference-ranges | `data/evidence/legacy/lifefrom-ri.jsonl` | `imported_unverified`; the New Zealand rows keep their Crown copyright notice |
| `sources/*.json` | `data/sources/`, `data/artifacts/` | same hashes |
| `measures/measures.json` | `data/measures.jsonl` | plus property, specimen, UCUM, panel, first set. The old file stays until biohack.it no longer reads the old catalog |
| `knowledge/stages.json` | evidence rows with `stage` | the page is then written from the data |
| `method/rules.json` 1.0 | `method/rules-v2.json` | the list of changes is in the file |
| `measures/priorities.json` | same file, plus `first_set` | see DECISIONS D-12 |
| Rows of the 27 AI reviews | `method/ask/leads/` | not evidence until proved in the original |

### Replaced
| What | By | Why |
|---|---|---|
| `catalog/catalog.json` as the product | the release and the export | it had no scope, no gate and no review state that a program can read |
| "We do not choose" for every kind | a scoped decision for four kinds; still no choice for the other five | the Knowledge Base asks for a selected range or an honest abstention |
| "The number is in the quotation" | the number is at the locator | a number can be elsewhere in the same sentence |
| "adults" written when the age is missing | `not_reported` | missing is not adult |
| The voice guessed from the words of the source | `source.type` and `source.voice` as data | the guess was approximate |
| Four region codes for every source | real countries on the evidence; four regions on the scope | a source of Canada or Brazil had no place |
| The kind `optimal` | three kinds | a goal of a guideline, a band of a study and an opinion are three things |
| Two people for a review of each value | one named person who signs one exact version of the method | nobody reads the single values; the signed method is what judges the data |
| The state table of the roadmap, counted from reviews | counted from decisions and coverage | one source of truth |
| biohack.it reads `catalog.json` | biohack.it reads `export/biohackit/ranges.json` | a contract with a schema and a fixture |

## 9. Risks

| Risk | What we do |
|---|---|
| A reader takes `machine_candidate` for a medical judgement | the word is on every row, page and export; the notice is fixed in the schema |
| Few scopes get a candidate: most sources are a study, a laboratory or a survey, not a standard for a region | expected and honest. The dashboards show which gate stops them. The United States has no national set of reference intervals that we know of |
| The text taken out of a PDF changes with the version of pdftotext | the manifest holds the version; CI fixes it; the check is on the numbers at the locator, the text hash is information |
| A table is an image, or is only in a supplement | `scanned_page` with two readers, or "not found" with the reason; never typed as verified |
| A source changes or disappears | hash and mirror; a changed file never changes a number by itself (REPRODUCIBILITY 6) |
| Terms of a source forbid reuse | rights gate; numbers and locator only; or the row stays unpublished |
| The Knowledge Base holds errors | each fact on which a requirement rests is read again in the original; errors found are in DECISIONS |
| The schema grows with each new source | a field enters only with a requirement that uses it |
| biohack.it cannot hold what the export gives | the changes needed there are listed in PLAN, package G, before any code here depends on them |
| Nobody signs the method | the release is useful without a signature; O10 says "not signed" and every result stays a candidate |

## 10. Open questions for the owner

Each has a default, so that work goes on.

1. **Answered.** biohack.it may show these values, with the sentence "Found and checked by a program in the original document. People review the method, not each value." No value waits for a person.
2. **Answered.** A person signs one exact version of the method, not a value. Who may sign is listed in `method/reviewers.json`, each with name and role. The file is empty, so the method is not signed.
3. **Quotations of sources that are not open.** The old catalog printed short quotations of any source. The Knowledge Base asks for a quotation only where the licence allows it. *Default: quotation only for open licences, public standards and public-domain pages; for the others numbers, locator and hash. biohack.it then needs to accept a row without a quotation.*
4. **Sources of other countries** (Canada, Australia and New Zealand, Brazil, Israel, Kenya). The Knowledge Base gives them high priority; you asked for world, Europe, United States and China first. *Default: they are stored and shown as evidence of their country, after the four regions are done for the first set, and they never answer a scope of the four.*
5. **Order after the first set.** *Default: the four blood tests of priority 1 that are not in the first set (total cholesterol, creatinine, cystatin C, potassium), then the eight measures of priority 1 that are not blood tests, then priority 2.*
