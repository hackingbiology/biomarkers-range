# The method

**This is the page that people review.** Nobody reads the single values one by one: a person reads this method, objects or signs it, and programs apply it to every value. One signature holds for one exact version of the rules. If the rules change, it lapses ([D-29](DECISIONS.md)).

The rules that the programs read are in [`method/rules-v2.json`](../method/rules-v2.json). This page says the same in plain words. If the two differ, the file wins and it is a mistake to report.

> Found and checked by a program in the original document. People review the method, not each value. Not medical advice, and nothing here is clinically validated.

## 1. The question
We never ask "what is the normal value?". We ask an exact question: **which test, which kind of value, which region, which sex**. The ages are those that the source prints.

Kinds are never mixed:

| Kind | It answers | Do we give one answer? |
|---|---|---|
| Reference interval | where does the central part of a defined healthy group fall? | yes |
| Decision limit | from which value is a disease, or a step before it, named? | yes |
| Goal | which value does a guideline aim at for a treated person or a risk group? | yes |
| Critical limit | which value asks for urgent action? | yes |
| Percentiles of a survey | where do the people of a country fall? | no, shown as they are |
| Limit in a situation | what changes with pregnancy, a medicine, a disease? | no, shown with the situation |
| Band of a study | which values go with the lowest rate of an outcome? | no, shown with the study |
| Stated optimal | which value does a named person hold to be best? | no, shown with the name |

## 2. From a document to a number
1. We look for the official document or the first study, not for a page that quotes it. What we searched, and did not find, is written down.
2. The file is fixed by its fingerprint.
3. A person or an AI writes **where** to read: page, table, row, column. Never the number.
4. A program reads the number there. If it finds nothing, or finds two places, no value is stored.
5. The conditions printed around the number (notes under the table, the sentence after it: "not in pregnancy", "only at low risk", "confirm with a second test") are stored with it and travel with it.
6. What the document does not say about sex, age, tube or people stays "not reported". It is never filled in.

Values that came from other projects are kept, and count for nothing until their original has been read in this way.

## 3. The gates
Each value meets the same questions. The answers are pass, fail, unknown or does not apply. There are no points, and the fame of a journal or a country does not count.

| Gate | The question |
|---|---|
| Kind | is it the kind of value we are asking for? |
| Identity | is it the same test, in a unit and a material we can compare? |
| Provenance | did a program find the number in the original? is there an open remark on it? |
| Current | is the document the version in force? |
| Scope | does it state the sex, the ages and the situation? |
| Transfer | is it meant for the region, or is it the value of one laboratory or one study? |
| Partition | is the split by sex and age the one that the source printed? |
| Conflict | do independent sources that pass agree? |
| Review | is this version of the method signed? |

When documents repeat each other, the one that said it first answers.

## 4. The answer
- **One source passes, or those that pass agree:** we give its values, whole, as it prints them.
- **Sources that pass disagree:** we say "sources disagree" and show them all. We never average and never vote.
- **The source is right but leaves something unsaid**, for example for which people a limit holds: we give the values as "conditional", with what is missing in words.
- **The source gives values by situation** (fasting, analyser, risk group): we give the whole set, each with its situation.
- **None passes:** we say "no result yet", and which gate stopped each value.

## 5. The second reading
Since nobody reads each number, an independent AI reads again each document and each stored row, and looks for mistakes: the wrong kind, the wrong people, a wrong unit, a sign turned round, an old version. It can only **stop** a value, never let one in. The first time, on 2 January 2027, it read 253 values: every number, unit and sign was right, and 163 lacked a condition that the document prints nearby. All were corrected. A value that changes is read again. A remark is closed by reading the document again at that place. An AI that agrees proves nothing.

## 6. The choices that are ours: please look here first
No method removes every choice. These can be wrong, and a reviewer should weigh them one by one.

| # | Our choice | The doubt |
|---|---|---|
| 1 | "Adults", with one value for all, is read as women and men (D-26). For a healthy group the document must say that both were in it | a limit may hold for one sex in practice |
| 2 | A guideline that names the test but not the material (serum, plasma, blood) is accepted with a warning, except for glucose (D-27) | the Knowledge Base is stricter |
| 3 | An interval of one study or one laboratory does not answer for a region, even when the study is large | good studies stay out; many questions stay without an answer |
| 4 | A document whose current version we could not confirm is accepted with a warning | it may be out of date |
| 5 | When sources that pass disagree we stop, because no published method is ready to settle it: four of six give the numbers of their papers again, none was tried on data of real people | a specialist could often settle it |
| 6 | World, Europe, United States and China come first | other countries have good work (Canada, Australia, Japan) |
| 7 | A reading by a program and a second one by an AI replace a person for each value (D-29) | a mistake that both make stays |
| 8 | "Adults" printed without a number is an accepted age; no number is added (D-30) | 16, 18 or 21 years are not the same |
| 9 | A summary by the authors, or a copy of a standard on another site, is accepted with a warning when the original refuses our program (D-31) | a summary leaves things out |
| 10 | What a guideline or a standard leaves unsaid makes the answer conditional, it does not stop it (D-32) | a reader may miss the condition |
| 11 | Which 20 markers come first | it is a list of work, not of importance for one person |

## 7. To review, and to sign
1. Read this page and, if you want, [the decisions](DECISIONS.md) with their reasons.
2. Open three markers on the [dashboard](https://hackingbiology.github.io/biomarkers-range/dash/), follow a value to its document, and say whether the method led to the right place.
3. Write what is wrong in an [issue](https://github.com/hackingbiology/biomarkers-range/issues). A wrong rule is changed for every value at once, and a program lists what changes.
4. To sign: name, role, day and the version. It is stored in `method/signoffs.jsonl` with the fingerprint of the rules. **Today nobody has signed.**

## Boundary with biohack.it
**Here**: which values exist, who says so, which one answers a question and why. **There**: how a person's result is compared and shown. biohack.it reads [`export/biohackit/ranges.json`](../export/biohackit/README.md) at a fixed commit.
