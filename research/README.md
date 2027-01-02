# Research base

[`kb-v0.3/`](kb-v0.3/README_FIRST.md) is the Knowledge Base of 2 January 2027: a detailed analysis of how reference intervals are made, compared and chosen, with a proposed architecture, a register of 32 sources, a check of 1,159 software projects and a working prototype. Where it differs from the first catalog or its rules, **the Knowledge Base wins**. How it becomes a product: ticket [#13](https://github.com/hackingbiology/biomarkers-range/issues/13).

It is kept as it was received. We do not edit it: corrections and decisions go in `docs/`.

## Three differences from the archive received
| What | Why |
|---|---|
| `pipeline/prototype/biomarker_evidence_staging.sqlite` is not here | the Knowledge Base itself asks not to publish it before the rights of each source are checked. Anybody can make it again, see below |
| the e-mail address of a researcher in `Biohackit_Biomarker_Ranges_KnowledgeBase_v0.2.md` is replaced by "on the IFCC page" | we do not publish addresses of people |
| sentences such as "private research package" are no longer true | published here on Fabio's decision, 2 January 2027 |

So `MANIFEST.json` lists one file that is absent and one whose fingerprint differs. All 28 files matched it on arrival. Fingerprint (SHA-256) of the archive: `835b5a855472547fde4c3b41af1cfbc903d8e934810966f86cb427d74f8a829e`.

## Made again on 2 January 2027
The prototype was run from its two fixed inputs: 1,422 claims, its own tests pass, and the contents of every data table are identical to those received. The file as a whole differs only because it also records the version of SQLite (3.45.1 here). The commands are in [its README](kb-v0.3/pipeline/prototype/README.md).

## What was not checked yet
The figures, quotations and links inside the Knowledge Base come from its authors' work and are leads until each is read again in its original. Some say so themselves ("to be verified").

`software_audit/lifefrom_endpoint_comparisons.csv` is worked out from [lab-reference-ranges](https://github.com/caraulani/lab-reference-ranges) by LifeFrom, CC BY 4.0; its New Zealand rows are Crown copyright, Health New Zealand | Te Whatu Ora.
