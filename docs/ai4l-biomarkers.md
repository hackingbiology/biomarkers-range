# AI for Longevity Biomarkers: technical analysis

Version 0.1, 2026-12-31. Read: AI4L 3.0.1 (`9f31728`, MIT, Forever Healthy): `ER.md`, skill, agents, `CONTRIBUTING.md`. First runs on 2026-12-31: section 10.

**Aim.** AI4L reviews an *intervention* (a medicine, a supplement). We add the same method for a *biomarker*: which values are minimum, maximum and optimal, for which sex, age and ancestry, who says so, and how much that voice weighs. When it works we offer it to AI4L.

## 0. Does it exist already? Checked on 2026-12-31
| Who | What they have on biomarkers | What is missing |
|---|---|---|
| **Evipedia**, 949 reviews | none is about a test; all are about interventions. Each has a small table of tests: 5,422 rows in all | the values are looked for again each time. HbA1c has a goal in 161 rows, among them below 5.7%, below 5.4%, 4.8–5.4%, 4.8–5.3%; in 51 of them the row has no link. Ferritin: 50–150, 50–100, 70–150 ([table](../knowledge/evipedia-spread.md)) |
| **AI4L 3.0.1** | rules for that table (27.5 to 27.10): name the source, do not mix usual range and target | nothing that reviews a test |
| **Health Plus** (Forever Healthy) | not released: the repository holds three files. It will organise a person's own data | unknown. It may bring ranges with it |
| **Their Longevity Strategy** | about 16 optimal values on web pages | no source beside the value, no age, no ancestry |
| **[Longevity Ranges](https://github.com/Biokub/longevity-ranges)** (Biokub) | **the nearest to us:** optimal values by sex, age and ancestry, each with its quotation. We import it | official values country by country, several voices side by side, audited reviews, interactions |

**So:** the method exists and is theirs; optimal values with a quotation exist and are Biokub's. We do not do either again. What we did not find anywhere: official values of several regions beside optimal ones, each voice kept apart, checked by an audit, and joined to compounds and diseases. That is the value, and its first user is AI4L itself.

**Decided by Fabio on 2026-12-31:** we build it ourselves with their method, without asking first. If something like it comes out in the meantime, we compare and join what is useful.

## 1. How AI4L works, and what we keep
| Part of AI4L | We |
|---|---|
| **Audit-driven prompt:** `ER.md` describes the audit, and the writer must pass it | keep: `BR.md` (Biomarker Review), grown from `method/MR.md` |
| Four agents: creator, auditor, fixer, combiner. The creator never sees other reviews; the auditor starts fresh | keep, same names with `br-` |
| Skill `/er create, audit, fix, iterate, full, compare` | keep: `/br` with the same commands |
| Loop until several audits in a row pass, with a maximum number of rounds | keep |
| `evidence-mcp` checks claims against sources | keep |
| Pinned fields: name, version and address are not changed by a fixer | keep, and add the numbers |
| Files for several AIs, generated from `.claude/` | later: Claude only now |
| Sections on benefits, risks, protocol | replaced by section 3 below |

## 2. Where it joins AI4L
Section 27 of `ER.md` asks each review for a table of tests with an "Optimal Functional Range", a named source and the usual range. Today each review searches for them again. With this extension the table can take them from a review already checked, or from this catalog, with its version. **This is the useful part for AI4L, and the first thing to show them.**

## 3. What a Biomarker Review holds
1. What it is, unit, specimen, code, and whether laboratories can be compared
2. **Usual values:** by region and country, sex, age, ancestry
3. **Limits for a decision:** disease, danger, treatment
4. **Optimal values:** each with its name; official bodies, research, experts
5. What changes it: disease, medicine, hormone, peptide, supplement, exercise, pregnancy
6. How much it moves by itself between two tests
7. Where the voices disagree, and why
8. What is not known
9. The rows, as data

**Two outputs from one run:** the text (`.md`, for people) and the rows (`.json`, in the shape of `rows/`). A program compares them: a number in the text that is not in the rows is an error.

## 4. Two scales, never one mark
"Authoritative" has two meanings. We keep them apart and never add them up. Both follow from facts that a program or an auditor can check, not from taste.

| Who says it | |
|---|---|
| W1 | law or standard of a state |
| W2 | guideline of an official body or an international or national medical society |
| W3 | population study published in a journal with review |
| W4 | named expert, own words |
| W5 | laboratory, company or project |

| What it rests on | |
|---|---|
| E1 | trials on people with a real outcome, more than one |
| E2 | large studies that follow people over time, or one trial |
| E3 | distribution measured in healthy people |
| E4 | opinion, or not stated |

So a famous person can be W4 and E4, and a law can be W1 and E3. The reader sees both. The scales are a proposal: to be tried on three markers, then fixed with a version. AI4L has its own evidence levels (High to Speculative): we write the correspondence, so that the two can be read together.

**Ancestry:** only as the source writes it. If a source does not say it, the row says "not stated". We never move a value from one group to another.

## 4b. Two rules that hold for every step
**An extension that stands by itself.** It works alone, from this project, and it can be taken by AI4L without changes.
- Same folders, names, commands and prompt style as AI4L; our own files only beside theirs, never a changed copy of `ER.md`.
- The AI4L version we follow is fixed (`9f31728`, 3.0.1). A weekly check says when a new one comes out, and what changes for us.
- Nothing here needs biohack.it or this catalog to run: the catalog is an input that can be left out or replaced.
- What we improve in the common method (agents, checks) is offered to them as a small separate change. What they do not take stays here and keeps working.

**Repeatable by anyone.** Each review is stored with: the prompt and its fingerprint, the AI4L version, the model with its exact version, the settings, the day, every search made, every page opened with its fingerprint, the dossier used and its version, all audits also when failed, time and cost.
- For the open models also the commit of the weights, the program that ran them, the machine and the random seed. They are the only ones that can be run again identical years later: a good reason to have them beside the services, which change without notice.
- An AI does not give the same words twice. So what must be the same is the **rows**, and we publish how many are in three runs.
- One command repeats a review, one compares two. Who repeats it and finds something else opens an issue.

## 4c. Every taxonomy has its own questions
Decided by Fabio on 2026-12-31. A table of names is not enough: for each one there is a prompt, filled by a program, that any AI can answer. The skill calls them; it does not invent its own searches.

| Taxonomy | Question about | Where |
|---|---|---|
| Country | which national documents exist | `method/search/` |
| Test to diseases to bodies | who sets the limit | `method/direct/diseases.md` |
| Steps from normal to disease | which mild forms exist | `method/direct/stages.md` |
| **Test, disease and place together** | **which values, for whom, own or copied** | `method/specific/` |
| Test | usual, optimal and special values | `method/ask/` |
| Person | what a scientist, doctor or influencer calls optimal | `method/direct/optimal.md`; one for each person to do (#7) |
| Compound and test | what a medicine or supplement does to it | to do |

Each comes in two ways, both kept: `memory`, cheap, for names and words to search; `web`, for rows with their quotation. **The two are compared**: what the AI remembers and the web does not confirm is a lead still open; what the web finds and memory did not know measures how far we can trust it.

A new taxonomy enters the project only with its question, its checking program and one real trial.

## 5. What the program does, and what the AI does
| Program | AI |
|---|---|
| gives the AI the rows already in the catalog, only to the auditor and after the first draft | searches, opens, quotes |
| checks address, quotation, numbers inside the quotation, unit, strict limits | chooses the kind and explains disagreements |
| assigns W and E from fields that are filled in | fills in those fields, with the quotation that proves them |
| compares two runs and counts what is the same | |
| writes model, day, prompt version, cost | |

The creator works blind, as in AI4L. So we can measure how many of our known values it finds by itself.

## 5b. Knowledge prepared before the review
The skill does not start from zero. For each marker a program builds a **dossier**, `knowledge/<marker>.json`, before any AI is called. It grows at each round.

| Part | From | State |
|---|---|---|
| Values already checked | `catalog/` | ready |
| Differences between countries | `eu/` | first version |
| **Compounds** that Evipedia ties to this test, with the reason (goal of the treatment or safety check) | `imports/evipedia-tests.csv` | imported |
| **How much a supplement moves it**, from trials | LifeFrom, supplement effects, 212 estimates | to import |
| How much it moves by itself | LifeFrom, biological variation | to import |
| **From the test to its diseases, to the bodies that set the limit** ([#9](https://github.com/hackingbiology/biomarkers-range/issues/9), [table](../knowledge/diseases.md)) | AI from memory, names checked in MeSH; each link to be confirmed in a document | draft |
| **Primary diseases** that change the value, the goal or the measurement | guidelines, one row for each with its quotation | to do |
| Medicines that disturb the measurement | labels (FDA DailyMed, EMA) | to do |
| What earlier reviews got wrong | audits | from the first review |

**Compound and disease together.** A row may name both: for example a hormone therapy in a person with a kidney disease. It is written only if a source speaks of both. The program never combines two rows to make a third.

**Which diseases.** Not chosen by us: those named in the guidelines and labels that we read for that marker, with their MeSH code. For each marker the list says which ones were searched and gave nothing.

**It must not teach the AI the answer.** Two ways of working, always written in the result:
- `blind`: the creator does not see the dossier. It measures how good the method is.
- `prepared`: creator and auditor see it, as leads to be checked and never as sources. It is the way for daily use: less cost, fewer things forgotten.

**It grows by itself, with a gate.** After each review the program proposes new rows. They enter the dossier only if the quotation is in the source, and the catalog only after the second reading. When a source changes, the markers that use it are listed for a new review.

## 6. Prototype: Claude only
- **Where:** folder `ai4l-biomarkers/` here, with the same folders as AI4L, so that the difference can be sent as it is. A fork is made only when we propose it.
- **Markers:** hematocrit (sources already read), creatinine (country differences measured), HbA1c (decision limits), then ApoB (opinions of experts) and vitamin D (societies disagree).
- **Model:** Claude Opus 5.6, low effort. Other AIs later, with the same prompt.
- **One at a time**, inside the weekly limit. The cost of the first review is measured before the second starts.

**It passes if**
- 0 numbers without a quotation found in the source
- at least 90% of the values we already checked are found, or it is written why not
- two runs on the same marker give the same rows for official values
- a person reads the first three reviews and signs what was checked

## 6b. Several AIs, compared
Decided by Fabio on 2026-12-31: beside the AIs that AI4L already supports, the medical ones, all the Chinese ones we can reach, and the one made with David Sinclair. The prototype starts with Claude; the others follow with the same prompt. List with facts and addresses: [`method/ais.json`](../method/ais.json), read on 2026-12-31. **None but Claude was tried yet.**

| AI | By | Kind | Licence | Size | Way to use it | State |
|---|---|---|---|---|---|---|
| [Claude Opus 5.6](https://claude.com/claude-code) | Anthropic | general | service | not public | Claude Code | in use |
| [GPT (Codex)](https://github.com/forever-healthy/AI4L) | OpenAI | general | service | not public | Codex, with an account | after the prototype |
| [Gemini (Antigravity)](https://github.com/forever-healthy/AI4L) | Google | general | service | not public | Antigravity, with an account | after the prototype |
| [Grok](https://github.com/forever-healthy/AI4L) | xAI | general | service | not public | Grok Build, with an account | after the prototype |
| [DeepSeek, Kimi, Nemotron, Inkling](https://github.com/forever-healthy/AI4L) | several | general | to read for each | not public | OpenCode | after the prototype |
| [LingSante 3.1 flash](https://huggingface.co/inclusionAI/LingSante-3.1-flash) | Ant Group (inclusionAI) | medical | MIT | 572 billion parameters | machine rented by the hour | first of the medical ones |
| [AntAngelMed](https://huggingface.co/MedAIBase/AntAngelMed) | Ant Group and Zhejiang health information centre (MedAIBase) | medical | Apache 2.0 | 103 billion parameters | machine rented by the hour | first of the medical ones |
| [Baichuan M3](https://huggingface.co/baichuan-inc/Baichuan-M3-235B) | Baichuan | medical | Apache 2.0 | 235 billion parameters | machine rented by the hour | to try |
| [HuatuoGPT 3 (27B)](https://huggingface.co/FreedomIntelligence/HuatuoGPT-3-27B) | FreedomIntelligence | medical | Apache 2.0 | 27 billion, by its name | machine rented by the hour | to try |
| [Hulu-Med](https://huggingface.co/ZJU-AI4H/Hulu-Med-32B) | Zhejiang University (ZJU-AI4H) | medical | Apache 2.0 | from 4 to 235 billion, by their names | machine rented by the hour | to try |
| [Lingshu](https://huggingface.co/lingshu-medical-mllm/Lingshu-32B) | lingshu-medical-mllm | medical, also images | MIT | 7 and 32 billion, by their names | machine rented by the hour | later |
| [MedGemma 2 (26B)](https://huggingface.co/google/medgemma-2-26B-A4B-it) | Google | medical | Google's own terms, to accept | 26 billion parameters | machine rented by the hour | to try |
| [Longevity Grok (PLSI)](https://github.com/Insilico-org/plsi) | Insilico Medicine with David Sinclair | longevity, a set of agents on Grok | MIT for the code | not public | Grok Bot, with an xAI account | needs an account |

**Three jobs, because they are not good at the same thing**
| Job | Who |
|---|---|
| Search, open pages, write and audit the review | AIs with web search and tools |
| **Second reader:** gets the passage of a source and the row taken from it. Same test? Right group? Usual value, limit or goal? Any condition forgotten? | the medical AIs, also without web |
| **Leads:** which diseases, medicines and compounds change this test? | the medical AIs, in English and in Chinese |

A model without web search quotes from memory: its numbers are never used, not even as leads for a value.

**The comparison is made by a program**, on the same five markers, three times for each AI: how many of the values already checked it finds; how many quotations are not in the source; how many wrong rows, put there on purpose, the second reader catches; how many leads hold after reading; whether it says the same thing three times; cost and time. Agreement between AIs is shown and is never a proof. The published result has day and version, because models change.

**Longevity Grok is not Sinclair.** What it says is the answer of a program. Sinclair's own opinion comes only from his words (#7).

**Where they run.** Decided by Fabio on 2026-12-31: rented by the hour when needed, on Hugging Face or a similar service, switched off at the end. None of the medical models is served ready to use by the Hugging Face providers today, so each needs its own machine. Prices of Hugging Face Endpoints read on 2026-12-31; the match of model and machine is a calculation from the size of the files, not yet tried.

| Model | Files | Machine | Dollars per hour |
|---|---|---|---|
| MedGemma 2 (26B), HuatuoGPT 3 (27B) | 52 to 55 GB | one A100, 80 GB | 2.50 |
| Lingshu 32B, Baichuan M2 32B | 67 to 70 GB | one A100, 80 GB, or one RTX PRO 6000, 96 GB | 2.50 to 2.75 |
| AntAngelMed, reduced to 4 bit | 55 GB | one A100, 80 GB | 2.50 |
| LingSante 3.1 flash | 574 GB | eight A100, 640 GB | 20 |

One session for each model, with all the questions ready before the machine starts. We send only questions on published values, never data of a person.

## 7. Steps
| By | Step |
|---|---|
| 4 January | dossiers of the first five markers, by program |
| 5 January | `BR.md` from `MR.md`; fields for W and E; data shape |
| 7 January | agents and skill; the checking program |
| 9 January | hematocrit: full run, cost and defects |
| 12 January | creatinine and HbA1c; two runs compared; prompt corrected |
| 14 January | ApoB and vitamin D; page on the site |
| 15 January | first comparison with the medical AIs on a rented machine |
| 15 January | text of the proposal for AI4L, ready to be read by Fabio |

The dates hold if the weekly limit allows them: the first run will tell.

## 8. Giving it back
AI4L asks to start from its GitHub Discussions. We would offer, in this order: (a) the join with section 27, small; (b) `BR.md` with its agents, as a second kind of review. Nothing is sent without Fabio's yes, and the name is agreed with them, because AI4L is their project. Until then the working name is "AI for Longevity Biomarkers", always with "extension proposed by biohack.it, not a product of Forever Healthy". Their notice and MIT licence stay in every file derived from theirs; what we add to those files is MIT too, so that they can take it.

## 9. Risks
- **The AI remembers our own catalog or the usual web lists.** The creator works blind and every number needs an opened source.
- **The audit passes because writer and auditor make the same mistake.** The program checks numbers; a person reads the first reviews.
- **Cost.** AI4L uses 500 audit items and several rounds. `BR.md` starts with about 60.
- **They are preparing something similar** (Health Plus). We look at their releases every week.

## 10. First runs, 2026-12-31: HbA1c, Claude Opus 5.6, low effort
| | With the dossier | Blind |
|---|---|---|
| Rows after the first draft | 57 | 57 |
| Proved by the program | 55 | 55 |
| Points passed at the first audit, of 53 | 43 | 42 |
| Cost of draft and first audit, dollars of consumption | 4.10 | 4.40 |
| After three rounds | 79 rows, 77 proved, 47 points | not done |

- **The method stands by itself:** without our knowledge the first audit is almost the same. Both runs found the limits of the American, German, English, Chinese and world bodies.
- **Two runs do not find the same things:** of the limits, ranges and optimal values of the blind run, 18 of 32 are also in the final one with the dossier; of its 35 documents, 13. So the best use of two runs is to join them, and to look at what only one has found.
- **The audit is worth its cost:** it questioned a band imported as optimal, which its study uses for comparison.
- **It still does not pass.** What stays open at the end: details of the people studied, cases in which the test must not be used, equal values in two units shown as different.
- **The program and the auditor find different defects.** The program proves quotations; only the auditor sees that a quotation does not mean what the row says.
- One test, one AI, one day: it says that the way works, not how well it works in general.

**Version 0.2** adds `optimal_basis`, `risk_factor`, `same_in`, the cases in which a test must not be used, and a check of the layout. Next: ApoB; then two drafts joined before the audit.

**ApoB, version 0.2, with the dossier, 2026-12-31.** Three rounds, 29 minutes, 8.20 dollars of consumption: 58, 78, 84 rows; 77 proved by the program; points passed 46, 48, **53 of 56**; false rows at the end 0. Open: limits for two rare inherited disorders, medicines that move ApoB, pairs of values that disagree and are not named. The American goals of 2026 are read through a university page, because the guideline does not open. No person has read it.
