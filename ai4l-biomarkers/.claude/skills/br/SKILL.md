---
name: br
description: Create, check, audit and correct a Biomarker Review - which values of a blood test are usual, optimal or a limit, for whom and according to whom. Use for "/br full <test>", "/br create", "/br audit", "/br fix".
---
# AI4L Biomarkers

The same commands as `/er` of AI4L. Every step runs in a clean session, so that who audits never saw who wrote.

* `/br full <test>`: `python3 tools/run.py full <test>`: dossier, create, check, then audit and fix until an audit has no fail, at most three rounds
* `/br create|audit|fix <test>`: one step only
* `/br blind <test>`: like `full`, without the dossier, to measure how much the method finds by itself
* The result is in `creation/<test>/<day>_<way>_<n>/`: `review.md`, `rows.json`, `check.json`, one `audit_<round>.json` for each round, `log.json` with model, prompt fingerprints, time and cost.

Tell the person how many items passed, how many rows a program confirmed, and that a person has not read it yet.
