# Migration report

Written by `scripts/migrate.py` (package B of [PLAN](PLAN.md)). Do not edit: run the program.

The old catalog and LifeFrom lab-reference-ranges became evidence records. **Every record is `imported_unverified`: no number was found again in its original by the new program yet, and no person with medical training has read any value.** Nothing was filled in: what the old row does not say is `not_reported`.

## Inputs

| Input | SHA-256 |
|---|---|
| catalog/catalog.json | 29ebd22c4fa7396cd6824c1d369b8fdd2317c47695008b9a34efcadba35351ea |
| imports/PINS.json | a314e970a182436442ce7ab25ac9fa2df1450e967fdfc525c3d4e354b2ba4a60 |
| imports/remarks.json | 7e61f0e890e8ec5467f1c6f074cb63f0ba68d81bed3671868475c0ba16039aed |
| knowledge/stages.json | a1032219a476168c4df8aca92e817c90ef532cbe9d48f11bdcde25c4f6fb25d3 |
| measures/measures.json | 97506f6425afd63bcc3527ea1a4b707e4152a6eba5aba121cdee5cb11e3107b4 |
| measures/panels.json | 5fb7566d021fb6de4d6f70681e9096a20fe5ebfda9affe7386a6a9f801135d06 |
| measures/priorities.json | 756c45211d6f6284714ac50a1c06a859412e24a705f6f3f9a34331740c160249 |
| method/rules-v2.json | fe3ff45c0232180276ae702147444736bc7127058584e800a8cac389052e4859 |
| sources/china.json | 959e640fcd1a9f8fa869cc197dbd13f24c37f9fdaaf72504e9c58cba2df12814 |
| sources/europe.json | ece304f48a85af8b0d1c7ca1a14c126c549949735dba055ea8c69e80e229ca62 |
| sources/international.json | 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a |
| sources/people.json | 44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a |
| sources/us.json | 98c0463b53041c030a007e9ab721a4636a13ff350355404e16b9689cc8666781 |
| LifeFrom lab-reference-ranges, data/ranges.csv at commit 4fda6882f47343fb9df2f34bf77a6a69262f642e | 0dfda7c5904ecdcafae5b68383c91163246b9b0c10ea3d70a96e6f12f1cb13f2 |

## Every old row is accounted for

| Origin | Old rows | Became one record | Listed below with a reason |
|---|---|---|---|
| own | 15 | 15 | 0 |
| longevity-ranges | 324 | 324 | 0 |
| nhanes-lab-percentiles | 573 | 573 | 0 |
| lifefrom-ri | 510 | 510 | 0 |
| **all** | 1422 | 1422 | 0 |

## Where the rows went

For each origin, old state and old kind: the file, the new kind, and how many rows.

| Origin | Old state | Old kind | Fate | New kind | Rows |
|---|---|---|---|---|---|
| lifefrom-ri | lifefrom | decision_limit | data/evidence/legacy/lifefrom-ri.jsonl | decision_limit | 22 |
| lifefrom-ri | lifefrom | reference_interval | data/evidence/legacy/lifefrom-ri.jsonl | reference_interval | 478 |
| lifefrom-ri | lifefrom | target | data/evidence/legacy/lifefrom-ri.jsonl | therapeutic_target | 10 |
| longevity-ranges | contested | optimal | data/evidence/legacy/longevity-ranges.jsonl | outcome_association | 1 |
| longevity-ranges | imported | decision_limit | data/evidence/legacy/longevity-ranges.jsonl | decision_limit | 20 |
| longevity-ranges | imported | optimal | data/evidence/legacy/longevity-ranges.jsonl | outcome_association | 54 |
| longevity-ranges | imported | optimal | data/evidence/legacy/longevity-ranges.jsonl | stated_optimal | 68 |
| longevity-ranges | imported | optimal | data/evidence/legacy/longevity-ranges.jsonl | therapeutic_target | 20 |
| longevity-ranges | imported | reference_interval | data/evidence/legacy/longevity-ranges.jsonl | reference_interval | 110 |
| longevity-ranges | imported, bound derived from the quotation | decision_limit | data/evidence/legacy/longevity-ranges.jsonl | decision_limit | 1 |
| longevity-ranges | imported, bound derived from the quotation | optimal | data/evidence/legacy/longevity-ranges.jsonl | outcome_association | 41 |
| longevity-ranges | imported, bound derived from the quotation | optimal | data/evidence/legacy/longevity-ranges.jsonl | stated_optimal | 7 |
| longevity-ranges | imported, bound derived from the quotation | optimal | data/evidence/legacy/longevity-ranges.jsonl | therapeutic_target | 1 |
| longevity-ranges | imported, bound derived from the quotation | reference_interval | data/evidence/legacy/longevity-ranges.jsonl | reference_interval | 1 |
| nhanes-lab-percentiles | imported | population_percentiles | data/evidence/legacy/nhanes-lab-percentiles.jsonl | population_percentiles | 573 |
| own | draft | context_limit | data/evidence/legacy/own.jsonl | context_limit | 1 |
| own | draft | decision_limit | data/evidence/legacy/own.jsonl | decision_limit | 3 |
| own | draft | reference_interval | data/evidence/legacy/own.jsonl | reference_interval | 11 |

## Status and reasons of the records

| Status | Records |
|---|---|
| imported_unverified | 1422 |

| Origin | Reason | Records |
|---|---|---|
| lifefrom-ri | BOUND_DERIVED_FROM_QUOTATION | 2 |
| lifefrom-ri | BOUND_INCLUSION_UNKNOWN | 464 |
| lifefrom-ri | KIND_TO_BE_READ | 10 |
| longevity-ranges | BOUND_DERIVED_FROM_QUOTATION | 52 |
| longevity-ranges | BOUND_INCLUSION_UNKNOWN | 303 |
| longevity-ranges | KIND_TO_BE_READ | 7 |
| nhanes-lab-percentiles | BOUND_INCLUSION_UNKNOWN | 573 |
| own | LOCATOR_TO_BE_WRITTEN | 13 |
| own | SCANNED_PAGE_ONE_READER | 2 |
| steps | BOUND_INCLUSION_UNKNOWN | 9 |
| steps | KIND_TO_BE_READ | 14 |
| steps | LOCATOR_TO_BE_WRITTEN | 18 |

`LOCATOR_TO_BE_WRITTEN`: the row was proved by `scripts/sources.py` with a pattern on the whole text; it becomes `machine_verified` when `scripts/extract.py` proves it at a row and a column. `BOUND_DERIVED_FROM_QUOTATION`: a bound of the row is not a number of its own quotation or printed range. `KIND_TO_BE_READ`: the table of the rules cannot tell the kind; for a step, the old word (`mild`, `high`) does not say which kind of step it is, and the record says `band_of_a_scale` until it is read. `BOUND_INCLUSION_UNKNOWN`: nobody said whether the bound itself is inside.

## Rows that did not become a record

None.

## Words that were not carried over

A missing sex or age stays missing. The old word is kept here.

| Origin | Field | Old word | Now | Rows |
|---|---|---|---|---|
| lifefrom-ri | age | 17+ yr [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | 18+ yrs [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | 19+ yrs [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | < 40 Jahre (95% Perzentile) [LifeFrom: – to 39] | not_reported | 1 |
| lifefrom-ri | age | < 50 years [LifeFrom: – to 49] | not_reported | 4 |
| lifefrom-ri | age | > 11yr [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | > 12 years [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | > 12 yrs [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | > 16 yr [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | > 50 years [LifeFrom: 51 to –] | not_reported | 1 |
| lifefrom-ri | age | > 70 Jahre [LifeFrom: 71 to –] | not_reported | 1 |
| lifefrom-ri | age | >10 yrs [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | >11 years [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | >12 yr [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | >16 yrs [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | >17 yr [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | >19 yr [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | >49 yrs [LifeFrom: 50 to –] | not_reported | 1 |
| lifefrom-ri | age | >5 wk [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | Adult Female [LifeFrom: 18 to –] | not_reported | 2 |
| lifefrom-ri | age | Adult Females [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | Adult Male [LifeFrom: 18 to –] | not_reported | 2 |
| lifefrom-ri | age | Adult [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | Adult female [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | Adult male [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | Adult males [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | Adults [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | All (Before 10 am) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | All [LifeFrom: – to –] | not_reported | 26 |
| lifefrom-ri | age | Erwachsene (M) [LifeFrom: 18 to –] | not_reported | 5 |
| lifefrom-ri | age | Erwachsene (W) [LifeFrom: 18 to –] | not_reported | 5 |
| lifefrom-ri | age | Erwachsene 6-10 Uhr [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | Erwachsene [LifeFrom: 18 to –] | not_reported | 40 |
| lifefrom-ri | age | Erwachsene ≤ 60 Jahre [LifeFrom: 18 to 60] | to 60 | 1 |
| lifefrom-ri | age | Female less than 50 years old [LifeFrom: – to 49] | not_reported | 1 |
| lifefrom-ri | age | Frauen < 50 Jahre [LifeFrom: – to 49] | not_reported | 1 |
| lifefrom-ri | age | Frauen < 50 [LifeFrom: – to 49] | not_reported | 1 |
| lifefrom-ri | age | Frauen bis 65 Jahre [LifeFrom: 18 to 65] | to 65 | 7 |
| lifefrom-ri | age | M (ESC 2019 Richtwert) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | M [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | Male less than 50 years old [LifeFrom: – to 49] | not_reported | 1 |
| lifefrom-ri | age | Männer < 50 Jahre [LifeFrom: – to 49] | not_reported | 1 |
| lifefrom-ri | age | Männer < 50 [LifeFrom: – to 49] | not_reported | 1 |
| lifefrom-ri | age | Männer [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | Männer bis 65 Jahre [LifeFrom: 18 to 65] | to 65 | 7 |
| lifefrom-ri | age | Serum (M) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | Serum (W) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | Serum (adult) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | Serum, Erwachsene (M) [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | Serum, Erwachsene (W) [LifeFrom: 18 to –] | not_reported | 1 |
| lifefrom-ri | age | W (ESC 2019 Richtwert) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | W [LifeFrom: – to –] | not_reported | 2 |
| lifefrom-ri | age | adult (ESC 2019 Richtwert) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | adult (Zielbereich) [LifeFrom: – to –] | not_reported | 4 |
| lifefrom-ri | age | adult [LifeFrom: – to –] | not_reported | 140 |
| lifefrom-ri | age | adult without risk factors (Zielbereich) [LifeFrom: – to –] | not_reported | 1 |
| lifefrom-ri | age | männlich bis 50 J [LifeFrom: 18 to 50] | to 50 | 1 |
| lifefrom-ri | age | weiblich bis 50 J [LifeFrom: 18 to 50] | to 50 | 1 |
| lifefrom-ri | age | – [LifeFrom: 18 to –] | not_reported | 18 |
| lifefrom-ri | age | ≤ 50 Jahre [LifeFrom: 41 to 50] | to 50 | 1 |
| lifefrom-ri | age | ≤ 60 Jahre [LifeFrom: 51 to 60] | to 60 | 1 |
| lifefrom-ri | age | ≤ 70 Jahre [LifeFrom: 61 to 70] | to 70 | 1 |
| lifefrom-ri | sex | all | not_reported | 226 |
| longevity-ranges | age | none (the old page wrote adults) | not_reported | 191 |
| longevity-ranges | sex | any | not_reported | 161 |
| own | sex | any | all | 1 |
| own | sex | any | not_reported | 3 |

## Measures

185 measures of the catalog, 21 of them in the first set; 165 with a LOINC code, 165 with property and specimen read in a LOINC release; 108 with a UCUM code (only plain concentrations, which `scripts/units.py` can read).

39 markers of LifeFrom are outside the first set. They keep an id with `lifefrom-` until a person maps them, and are not measures of the catalog:

| Id | Name in LifeFrom | Rows | A measure of the catalog has the same id without the prefix |
|---|---|---|---|
| lifefrom-alp | Alkaline Phosphatase (ALP) | 13 | yes |
| lifefrom-amylase | Amylase | 3 | – |
| lifefrom-ast | Aspartate Aminotransferase (AST) | 14 | yes |
| lifefrom-bicarbonate-co2 | Bicarbonate (Total CO2) | 6 | – |
| lifefrom-calcium-corrected | Calcium, Corrected for Albumin | 5 | – |
| lifefrom-calcium-total | Calcium, Total (Serum) | 7 | – |
| lifefrom-chloride-serum | Chloride, Serum | 9 | – |
| lifefrom-ck-total | Creatine Kinase Total | 21 | – |
| lifefrom-cortisol-am | Cortisol, AM (Morning) | 2 | – |
| lifefrom-creatinine-serum | Creatinine, Serum | 18 | – |
| lifefrom-crp | C-Reactive Protein | 8 | yes |
| lifefrom-folate-serum | Folate (Serum) | 6 | – |
| lifefrom-free-t4 | Free Thyroxine | 7 | yes |
| lifefrom-hematocrit | Hematocrit | 7 | yes |
| lifefrom-ldh | Lactate Dehydrogenase (LDH) | 12 | yes |
| lifefrom-lipase | Lipase | 6 | yes |
| lifefrom-lymphocytes-absolute | Lymphocytes (Absolute) | 4 | – |
| lifefrom-magnesium-serum | Magnesium, Serum | 10 | – |
| lifefrom-mcv | Mean Corpuscular Volume | 7 | yes |
| lifefrom-neutrophils-absolute | Neutrophils (Absolute) | 2 | – |
| lifefrom-phosphorus-serum | Phosphorus/Phosphate, Serum | 12 | – |
| lifefrom-platelet-count | Platelet Count | 6 | – |
| lifefrom-potassium-serum | Potassium, Serum | 10 | – |
| lifefrom-prolactin | Prolactin | 11 | yes |
| lifefrom-psa-total | Prostate-Specific Antigen, Total (PSA) | 22 | yes |
| lifefrom-rbc | Red Blood Cell Count | 7 | – |
| lifefrom-serum-iron | Serum Iron | 13 | yes |
| lifefrom-shbg | Sex Hormone Binding Globulin | 25 | yes |
| lifefrom-sodium-serum | Sodium, Serum | 10 | – |
| lifefrom-testosterone-total | Testosterone, Total | 23 | – |
| lifefrom-tibc | Total Iron Binding Capacity | 4 | yes |
| lifefrom-total-bilirubin | Total Bilirubin | 10 | yes |
| lifefrom-total-cholesterol | Total Cholesterol | 4 | yes |
| lifefrom-total-protein | Total Protein, Serum | 11 | yes |
| lifefrom-transferrin | Transferrin | 8 | yes |
| lifefrom-transferrin-saturation | Transferrin Saturation | 9 | – |
| lifefrom-urea | Urea (Serum) | 12 | – |
| lifefrom-uric-acid | Uric Acid, Serum | 20 | yes |
| lifefrom-vitamin-b12 | Vitamin B12 (Cobalamin) | 6 | yes |

## The steps between normal and disease

`knowledge/stages.json` has 20 steps. They are not part of the old rows counted above.

| Step | Fate |
|---|---|
| ada-2025, fasting-glucose, prediabetes (impaired fasting glucose) | data/evidence/legacy/stages.jsonl |
| ada-2025, fasting-glucose, diabetes | data/evidence/legacy/stages.jsonl |
| ada-2025, hba1c, prediabetes | data/evidence/legacy/stages.jsonl |
| ada-2025, hba1c, diabetes | data/evidence/legacy/stages.jsonl |
| cn-lipids-2023, total-cholesterol, slight elevation | data/evidence/legacy/stages.jsonl |
| cn-lipids-2023, ldl-cholesterol, slight elevation | data/evidence/legacy/stages.jsonl |
| cn-lipids-2023, triglycerides, slight elevation | data/evidence/legacy/stages.jsonl |
| cn-lipids-2023, non-hdl-cholesterol, slight elevation | report: MEASURE_NOT_IN_THE_CATALOG |
| cn-lipids-2023, total-cholesterol, elevation | data/evidence/legacy/stages.jsonl |
| cn-lipids-2023, ldl-cholesterol, elevation | data/evidence/legacy/stages.jsonl |
| cn-lipids-2023, triglycerides, elevation | data/evidence/legacy/stages.jsonl |
| cn-lipids-2023, non-hdl-cholesterol, elevation | report: MEASURE_NOT_IN_THE_CATALOG |
| cn-lipids-2023, lipoprotein-a, elevation | data/evidence/legacy/stages.jsonl |
| eas-lpa-2022, lipoprotein-a, risk ruled out | data/evidence/legacy/stages.jsonl |
| eas-lpa-2022, lipoprotein-a, grey zone | data/evidence/legacy/stages.jsonl |
| eas-lpa-2022, lipoprotein-a, risk present | data/evidence/legacy/stages.jsonl |
| esc-lipids-2025, lipoprotein-a, raises the risk class | data/evidence/legacy/stages.jsonl |
| kdigo-2024, egfr, G2, mildly decreased | data/evidence/legacy/stages.jsonl |
| kdigo-2024, egfr, G3a, mildly to moderately decreased | data/evidence/legacy/stages.jsonl |
| kdigo-2024, uacr, A2, moderately increased | data/evidence/legacy/stages.jsonl |

## What the program noticed

Doubts on the data, found by rule. Nothing was corrected.

### A bound that is not a number of the printed range (LifeFrom). The row says `BOUND_DERIVED_FROM_QUOTATION`.

| Record | Words |
|---|---|
| lifefrom-testosterone-total.lifefrom-mtw.ri.mtw-032 | low 9.5, high 28.3; printed range: 28.3 |
| lifefrom-testosterone-total.lifefrom-mtw.ri.mtw-034 | low 0.1, high 1.4; printed range: 1.4 |

### A lower bound printed as 0 (LifeFrom). It is kept as printed; it may stand for "no lower limit".

| Record | Words |
|---|---|
| lifefrom-testosterone-total.lifefrom-leeds.ri.leeds-045 | printed range: 0 - 2.8 |
| lifefrom-total-bilirubin.lifefrom-oxford.ri.oxford-009 | printed range: 0-21 |
| lifefrom-crp.lifefrom-oxford.ri.oxford-010 | printed range: 0-5 |
| ggt.lifefrom-oxford.ri.oxford-019 | printed range: 18y+ 0-38 |
| ggt.lifefrom-oxford.ri.oxford-020 | printed range: 18y+ 0-55 |
| lifefrom-psa-total.lifefrom-mtw.dl.mtw-036 | printed range: 0-49yrs 0-2.5 |
| lifefrom-psa-total.lifefrom-mtw.dl.mtw-037 | printed range: 50-69yrs 0-3.0 |
| lifefrom-psa-total.lifefrom-mtw.dl.mtw-038 | printed range: 69-79yrs 0-6.5 |
| alt.lifefrom-chl.ri.chl-001 | printed range: Male 0 40 |
| alt.lifefrom-chl.ri.chl-002 | printed range: Female 0 30 |
| lifefrom-ast.lifefrom-iowa.ri.iowa-011 | printed range: Adult Male / 0 – 50 U/L |
| lifefrom-ast.lifefrom-iowa.ri.iowa-012 | printed range: Adult Female / 0 – 35 U/L |
| alt.lifefrom-iowa.ri.iowa-013 | printed range: Adult Male / 0 – 50 U/L / 0 – 50 U/L |
| alt.lifefrom-iowa.ri.iowa-014 | printed range: Adult Female / 0 – 35 U/L / 0 – 35 U/L |

### A later reading by an AI contests the row (`imports/remarks.json`). It is stored in `ai_review` and changes no status.

| Record | Words |
|---|---|
| hba1c.lr-selvin-et-al-2010-n-engl-j-med-aric-hba1-18368b.oa.nr-agenr | contested: The study (ARIC) used this band for comparison, because it held the most people, and does not call it optimal. Diabetes was rarer below it; deaths from any cause were more common both below and above it. |

### The unit printed is not the unit in which the catalog shows the measure. Nothing is converted.

| Words | Rows |
|---|---|
| nhanes-lab-percentiles: alp is printed in IU/L; the catalog shows it in U/L | 14 |
| nhanes-lab-percentiles: copper is printed in ug/dL; the catalog shows it in µg/dL | 11 |
| nhanes-lab-percentiles: fasting-insulin is printed in µU/mL; the catalog shows it in µIU/mL | 12 |
| nhanes-lab-percentiles: ggt is printed in IU/L; the catalog shows it in U/L | 14 |
| nhanes-lab-percentiles: ldh is printed in IU/L; the catalog shows it in U/L | 14 |
| nhanes-lab-percentiles: methylmalonic-acid is printed in nmol/L; the catalog shows it in µmol/L | 10 |
| nhanes-lab-percentiles: progesterone is printed in ng/dL; the catalog shows it in ng/mL | 9 |
| nhanes-lab-percentiles: selenium is printed in ug/L; the catalog shows it in µg/dL | 11 |
| nhanes-lab-percentiles: serum-iron is printed in ug/dL; the catalog shows it in µg/dL | 14 |
| nhanes-lab-percentiles: tibc is printed in ug/dL; the catalog shows it in µg/dL | 12 |
| nhanes-lab-percentiles: tsh is printed in uIU/mL; the catalog shows it in mIU/L | 3 |
| nhanes-lab-percentiles: vitamin-a is printed in ug/dL; the catalog shows it in µg/dL | 12 |
| nhanes-lab-percentiles: vitamin-d is printed in nmol/L; the catalog shows it in ng/mL | 14 |
| nhanes-lab-percentiles: zinc is printed in ug/dL; the catalog shows it in µg/dL | 11 |
| own: creatinine is printed in umol/L; the catalog shows it in mg/dL | 6 |
| own: hematocrit is printed in L/L; the catalog shows it in % | 4 |

## What has no place in the new shape

| Of | Fields | Where they are |
|---|---|---|
| own row | meaning, note, checked_on, checked_how | they stay in rows/blood.json |
| own row | quote, for a source whose terms do not allow a quotation | DECISIONS D-16; the words stay in rows/blood.json |
| own source | the old hash `null` of a web page | no artifact is written for it; package C takes the page and its hash |
| longevity-ranges row | note, read_on, every address after the first | they stay in imports/longevity-ranges.json |
| nhanes-lab-percentiles row | middle (the median) and flags | the shape has no field for them; they stay in imports/nhanes-lab-percentiles.json |
| LifeFrom row | analyte_printed, age_printed, unit_normalised, the values in a common unit, document version, page, archive hash and archive address | they stay in the file at its fixed commit; `legacy_id` is the SHA-256 of the line |
| step | quote, note | the rights of these sources were not checked; the words stay in knowledge/stages.json |
| measure | group, comparable, wave | the shape has no field for them; they stay in measures/measures.json |

