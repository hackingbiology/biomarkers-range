# How a reference value is made

The method of Biomarkers Range, what we have today and what is missing. The numbers on this page are taken from the data of the project.

Written by `scripts/overview.py`; the same page, also in Italian: https://hackingbiology.github.io/biomarkers-range/how/

## The problem

A blood test is read against a number. But the number changes with who says it, for whom and in which country. Sometimes it is the value of healthy people, sometimes the limit of a disease, sometimes the opinion of a famous doctor, and often nobody says which of the three it is.

We collect all the voices, with their source and the exact sentence. **We do not choose the right value**: we say who states it, what it rests on and whether it was copied from someone else.

## From discovery to definition, in eight steps

1. **Inventory.** All that already exists, used or not, with strengths and limits: 64 entries. If somebody has already collected data with care, we import them instead of doing it again.
2. **General questions.** For each country we ask which national documents exist. The same question goes to search engines and to an AI, in two ways: from memory and with the web.
3. **Taxonomy.** From the test to its diseases, and from the diseases to the bodies that set the limit: diabetes leads to the diabetes societies, blood fats to those of the heart.
4. **Specific questions.** A program fills a template with test, disease and place. The order is always: world, Europe, United States, China, single countries.
5. **Extraction.** For each value the original sentence is kept. A program checks that the number is in the sentence and the sentence in the document.
6. **Classification.** Which kind of value it is, for whom, who says it, what it rests on, whether it is original or copied.
7. **Review.** For each test an AI writes the synthesis, another audits it without knowing who wrote it, a third corrects it. It is the open method AI4L, which we extended to biomarkers.
8. **Definition.** A value becomes final only when **a person** has read the source again. No value has reached this step yet.

**Who does what.** Programs count, compare and verify. AIs search, read and explain. No number comes from an AI: it must be in a document.

## The knowledge in between

Between the search and the final value there are tables that stay public. They save us from starting again each time and prepare the dossier of each review. They are **leads to open again, not sources**.

| What it holds | How much | State |
|---|---|---|
| [Catalog of values](../catalog/README.md) | 912 values for 174 tests; 15 read by us, the others imported | in use, to be read again |
| [Test, disease, body](../knowledge/diseases.md) | 46 pairs, 86 bodies, 181 links | draft from the memory of an AI: 0 confirmed |
| [Steps between normal and disease](../knowledge/stages.md) | 20 read in the documents, others in draft | growing |
| [Compounds and tests](../knowledge/evipedia-spread.md) | 5422 rows from the reviews of Evipedia | imported, as leads |
| [European countries](../eu/README.md) | 193 values, 31 comparisons | first version |
| [Answers of the AIs](../method/search/LEADS.md) | 34 searches on the web, 41 from memory, each with the full question | leads |
| [Complete reviews](../ai4l-biomarkers/creation) | 6 tests, 493 values | 0 passed, 0 read by a person |

## Six kinds of value, never to be mixed

| Kind | What it says | Example | In the catalog |
|---|---|---|---|
| Reference interval | where the central 95% of healthy people lies | ApoB in healthy Korean adults: 50–131 mg/dL in men | 122 |
| Population percentiles | what everybody has, the ill included | ApoB in the United States: 50–150 mg/dL in men | 573 |
| Limit for a decision | from where one speaks of disease, or acts | HbA1c from 6.5%: diabetes | 24 |
| Optimal value | what somebody calls ideal | ApoB not above 60 mg/dL, according to Peter Attia | 192 |
| Goal for who is ill or treated | where to bring the value in a precise situation | HbA1c below 7% in people with diabetes | 1 |
| Effect of a situation | what moves the value or disturbs the measure | pregnancy lowers HbA1c | 0: for now only in the reviews |

For an **optimal** value we also say what it rests on: somebody calls it ideal, it is the group with the lowest risk, or it is only the band that a study compares with.

## The values before the disease

Between normal and ill there is often a step in between, like prediabetes. There are four sorts, and mixing them up frightens or reassures people wrongly:

- **Risk of the disease:** prediabetes. Many people never get diabetes.
- **Disease without symptoms:** a thyroid that works too little, seen only in the blood.
- **Only a band of the scale:** a slightly lower kidney function. By itself, says KDIGO, it is not a disease.
- **Risk factor for another disease:** high Lp(a) for the heart. It is not a mild disease.

## What each organisation says

The table is built from the documents read so far, only with public bodies, medical societies and international bodies. The last column matters: **two equal values are not two confirmations, if one copied the other.**

| Test | Where | Who | Normal | Mild step | Risk factor | Disease | Taken from |
|---|---|---|---|---|---|---|---|
| Fasting glucose | United States | ADA, 2025 | — | 100 to 125 mg/dL (5.6 to 6.9 mmol/L) | — | 126 or more mg/dL (7.0 mmol/L) | — |
| HbA1c | World | International Diabetes Federation (IDF), 2025 | — | — | — | ≥ 6.5 % | — |
| HbA1c | World | International Expert Committee, 2009 | — | 6.0–<6.5 % | — | ≥ 6.5 % | — |
| HbA1c | World | World Health Organization (WHO), 2011 | — | — | — | ≥ 6.5 % | — |
| HbA1c | United States | American Diabetes Association (ADA), 2027 | < 5.7 % | 5.7–6.4 %; > 6.0 % | — | ≥ 6.5 % | — |
| HbA1c | China | Chinese Diabetes Society, 2025 | — | ≥ 5.7 % | — | ≥ 6.5 % | — |
| HbA1c | United Kingdom | Diabetes UK, 2026 | — | 42–47 mmol/mol | — | — | NICE |
| HbA1c | United Kingdom | National Institute for Health and Care Excellence (NICE), 2017 | — | 42–47 mmol/mol; < 42 mmol/mol; 44–47 mmol/mol | — | ≥ 48 mmol/mol | World Health Organization |
| HbA1c | Germany | German National Disease Management Guideline for Type 2 Diabetes (NVL), 2023 | < 5.7 % | 5.7–<6.5 % | — | ≥ 6.5 % | American Diabetes Association |
| Total cholesterol | China | Chinese lipid guideline committee, 2023 | — | 5.2 to below 6.2 mmol/L | 6.2 or more mmol/L | — | — |
| LDL cholesterol | Europe | ESC/EAS, 2019 | — | — | > 190 mg/dl | — | — |
| LDL cholesterol | Europe | European Atherosclerosis Society and European Federation of Clinical Chemistry and Laboratory Medicine, joint consensus, 2016 | — | ≥ 3 mmol/L | — | — | earlier guidelines and consensus statements |
| LDL cholesterol | Europe | European Atherosclerosis Society, 2026 | — | — | — | > 4.5 mmol/L; > 3.5 mmol/L; > 3.0 mmol/L; > 10 mmol/L | — |
| LDL cholesterol | United States | ACC/AHA and nine other US societies, 2026 | — | — | 160–189 mg/dL | ≥ 190 mg/dL | — |
| LDL cholesterol | United States | MedlinePlus, US National Library of Medicine | — | 130–159 mg/dL | 160–189 mg/dL; ≥ 190 mg/dL | — | NCEP Adult Treatment Panel III |
| LDL cholesterol | China | Chinese Society of Cardiology (atherosclerosis and coronary heart disease group), 2018 | — | — | ≥ 3.8 mmol/L; ≥ 2.9 mmol/L | ≥ 4.7 mmol/L; ≥ 3.6 mmol/L | — |
| LDL cholesterol | China | Joint Committee on the Chinese Guidelines for Lipid Management, 2023 | < 3.4 mmol/L | 3.4–<4.1 mmol/L | ≥ 4.1 mmol/L; ≥ 4.9 mmol/L | — | — |
| LDL cholesterol | United Kingdom | National Institute for Health and Care Excellence (NICE), 2008 | — | — | — | > 13 mmol/l; > 11 mmol/l | — |
| HDL cholesterol | World | Harmonized Definition (joint interim statement of 2009), 2009 | — | — | < 40 mg/dL; < 50 mg/dL | — | — |
| HDL cholesterol | World | International Diabetes Federation, 2021 | — | — | < 1.04 mmol/L; < 1.29 mmol/L | — | — |
| HDL cholesterol | World | World Health Organization, 2018 | — | — | < 35 mg/dL; < 39 mg/dL | — | — |
| HDL cholesterol | Europe | European Group for the Study of Insulin Resistance (EGIR), 2018 | — | — | < 39 mg/dL | — | — |
| HDL cholesterol | Europe | European Society of Cardiology and European Atherosclerosis Society, 2019 | — | — | > 2.3 mmol/L | — | — |
| HDL cholesterol | United States | MedlinePlus (US National Library of Medicine), 2024 | > 45 mg/dL | — | < 40 mg/dL; < 50 mg/dL | — | — |
| HDL cholesterol | United States | NCEP Adult Treatment Panel III, 2002 | ≥ 60 mg per dL | — | < 40 mg per dL; < 40 mg/dL; < 50 mg/dL | — | — |
| HDL cholesterol | United States | National Center for Health Statistics (CDC), 2024 | — | — | < 40 mg/dL | — | — |
| HDL cholesterol | China | Chinese Diabetes Society (CDS criteria), 2021 | — | — | < 1.04 mmol/L | — | — |
| HDL cholesterol | China | Joint expert committee of the Chinese guideline for lipid management, 2023 | — | — | < 1.0 mmol/L | — | — |
| ApoB | Europe | European Atherosclerosis Society and European Federation of Clinical Chemistry and Laboratory Medicine, 2016 | — | — | ≥ 1.0 g/L | — | earlier guidelines and consensus statements |
| ApoB | United States | American College of Cardiology, American Heart Association and nine partner societies, 2026 | — | — | ≥ 120 mg/dL | — | — |
| ApoB | United States | American Heart Association, American College of Cardiology and partner societies, 2018 | — | — | ≥ 130 mg/dL | — | — |
| ApoB | United States | Endocrine Society, 2020 | — | — | ≥ 130 mg/dL | — | — |
| ApoB | United States | National Lipid Association, 2024 | — | — | — | ≥ 120 mg/dL (inherited disorders of blood fats) | the classification papers it cites |
| ApoB | China | Joint Committee on the Chinese Guidelines for Lipid Management, 2023 | — | — | ≥ 1.3 g/L | — | Sniderman 2011 and Emerging Risk Factors Collaboration 2012 |
| ApoB | Canada | Canadian Cardiovascular Society, 2021 | — | — | > 1.05 g/L | — | — |
| Lp(a) | Europe | ESC/EAS guideline, 2021 | — | — | > 180 mg/dL | — | — |
| Lp(a) | Europe | European Atherosclerosis Society (EAS), 2022 | < 30 mg/dL | 30–50 mg/dL | > 50 mg/dL | — | — |
| Lp(a) | Europe | European Society of Cardiology / European Atherosclerosis Society, 2025 | — | — | > 50 mg/dL | — | — |
| Lp(a) | United States | American College of Cardiology / American Heart Association and nine other bodies, 2026 | — | — | ≥ 125 nmol/L; ≥ 250 nmol/L | — | — |
| Lp(a) | United States | National Lipid Association (NLA), 2024 | < 75 nmol/L | 75–<125 nmol/L | ≥ 125 nmol/L | — | — |
| Lp(a) | China | Beijing Heart Society, 2022 | — | — | ≥ 30 mg/dL | — | — |
| Lp(a) | China | Joint Committee on the Chinese Guidelines for Lipid Management, 2023 | < 300 mg/L | — | ≥ 300 mg/L; ≥ 500 mg/L | — | Yan 2003 |
| Lp(a) | United Kingdom | HEART UK, 2020 | — | 32–90 nmol/L | 90–200 nmol/L; 200–400 nmol/L; > 400 nmol/L | — | — |
| Lp(a) | Canada | Canadian Cardiovascular Society (CCS), 2024 | — | — | ≥ 50 mg/dL | — | — |
| Lp(a) | Japan | Lp(a) Task Force, Japan Atherosclerosis Society, 2026 | < 25 nmol/L | 25–<125 nmol/L | ≥ 125 nmol/L | — | international guidelines |
| Triglycerides | World | International Diabetes Federation, AHA, NHLBI, World Heart Federation and two others, 2009 | — | — | ≥ 150 mg/dL | — | — |
| Triglycerides | Europe | European Atherosclerosis Society and European Federation of Clinical Chemistry and Laboratory Medicine, 2016 | — | — | ≥ 1.7 mmol/L; ≥ 2 mmol/L | — | Women's Health Study |
| Triglycerides | Europe | European Atherosclerosis Society consensus panel, 2021 | — | 1.2–1.7 mmol/L | 1.7–5.7 mmol/L | — | previous guidelines |
| Triglycerides | Europe | European Society of Cardiology and European Atherosclerosis Society, 2019 | < 1.7 mmol/L | — | — | — | — |
| Triglycerides | United States | ACC/AHA and nine other US societies, 2026 | — | 150–499 mg/dL | ≥ 150 mg/dL; ≥ 175 mg/dL | — | — |
| Triglycerides | United States | American College of Cardiology, 2021 | — | 150–<500 mg/dl; 175–<500 mg/dl | — | — | — |
| Triglycerides | United States | Endocrine Society, 2012 | — | 150–199 mg/dl | 200–999 mg/dl | — | NCEP ATP III |
| Triglycerides | United States | NCEP Adult Treatment Panel III (US), 2001 | < 150 mg/dl | 150–199 mg/dl | 200–499 mg/dl | — | — |
| Triglycerides | United States | National Lipid Association and American Society for Preventive Cardiology, 2025 | — | — | — | ≥ 1000 mg/dL | — |
| Triglycerides | United States | US National Heart, Lung, and Blood Institute, 2023 | < 150 mg/dL; < 90 mg/dL | 150–199 mg/dL | > 175 mg/dL; 200–499 mg/dL | ≥ 150 mg/dL | — |
| Triglycerides | China | Chinese Diabetes Society, 2013 | — | — | ≥ 1.7 mmol/L | — | — |
| Triglycerides | China | Chinese lipid guideline committee, 2023 | < 1.7 mmol/L | 1.7–<2.3 mmol/L | ≥ 2.3 mmol/L | — | — |
| Triglycerides | United Kingdom | National Institute for Health and Care Excellence, 2023 | — | — | 4.5–9.9 mmol per litre | — | — |
| Kidney function (eGFR) | World | KDIGO, 2024 | — | 60 to 89 mL/min/1.73 m² | — | 45 to 59 mL/min/1.73 m² | — |
| Albumin in urine | World | KDIGO, 2024 | — | 30 to 300 mg/g (3 to 30 mg/mmol) | — | — | — |

A dash means that we did not find it, not that it does not exist. Some documents were read through others: the review of each test says which.

## How much a source weighs

Two separate scales, never added up. A famous person can be widely heard and rest only on an opinion.

| Who says it | What it rests on |
|---|---|
| W1 law or standard of a state | E1 more than one trial with real outcomes |
| W2 medical society or international body | E2 large studies over time, or a single trial |
| W3 published study | E3 measures on healthy people |
| W4 named expert | E4 opinion, or not stated |
| W5 laboratory or company | — |

## The differences within Europe

**The Union has no common reference values.** Of the 27 countries, 6 have a national list, 8 a partial list, 4 national studies, 4 only local studies; for 5 we found nothing. [Page with every country](https://hackingbiology.github.io/biomarkers-range/eu/)

We compared the limits of the national documents for an adult aged 40: 31 comparisons, and in 0 cases the limits are identical everywhere. These are the ten widest gaps:

| Test | Lower limit | Upper limit | Unit | Widest gap |
|---|---|---|---|---|
| bilirubin | 3 – 5 | 20 – 25 | µmol/L | 40.0% |
| lymphocytes, men | 1.0 – 1.5 | 3.0 – 4.5 | 10^9/L | 33.3% |
| lymphocytes, women | 1.0 – 1.5 | 3.0 – 4.5 | 10^9/L | 33.3% |
| neutrophils | 1.50 – 2.06 | 6.49 – 7.40 | 10^9/L | 27.2% |
| urea, women | 2.6 – 2.8 | 6.4 – 8.3 | mmol/L | 22.9% |
| uric acid, men | 182 – 230 | 403 – 480 | µmol/L | 20.9% |
| iron, men | 9 – 11 | 32 – 34 | µmol/L | 18.2% |
| platelets, men | 145 – 158 | 348 – 424 | 10^9/L | 17.9% |
| wbc, men | 3.4 – 4.1 | 8.8 – 10.0 | 10^9/L | 17.1% |
| wbc, women | 3.4 – 4.1 | 8.8 – 10.0 | 10^9/L | 17.1% |

Part of the differences comes from different laboratory methods, not from people. Much depends on **where each country took its numbers**:

| Origin | Countries |
|---|---|
| measured on the own population | Croatia, Estonia, France, Belgium, Italy, Bulgaria, Hungary |
| study shared by several countries | Denmark (NORIP), Finland (NORIP), Sweden (NORIP) |
| taken by comparing with other countries | Ireland (UK, AU, NZ) |
| agreement among experts | Germany, Czechia |
| copied | Spain (Dacie and Lewis, UK), Slovenia (Dacie and Lewis, and Bain, UK), Malta (centres abroad, not named), Slovakia (EAS and EFLM, for blood fats only) |
| computed from laboratory results | Netherlands, Latvia, Romania |
| the document does not say | Portugal |
| taken from books and articles | Poland, Austria |
| collected from laboratories | Luxembourg |

## The first complete reviews

They prove that the path works from beginning to end, with a single AI, Claude. In all 493 values, 477 with the sentence found in the document by a program, for 53 dollars of consumption. **0 of 6 passed every point, and 0 were read by a person.**

| Test | Version | Values | Proved by the program | Points passed | Wrong at the end |
|---|---|---|---|---|---|
| ApoB | 0.2.0 | 84 | 77 | 53 / 56 | 0 |
| HbA1c | 0.1.0 | 79 | 77 | 47 / 53 | 2 |
| HDL cholesterol | 0.2.0 | 76 | 76 | 50 / 56 | 1 |
| LDL cholesterol | 0.2.0 | 84 | 84 | 50 / 56 | 5 |
| Lp(a) | 0.2.0 | 67 | 67 | 51 / 56 | 0 |
| Triglycerides | 0.2.0 | 103 | 96 | 48 / 56 | 0 |

A trial without our knowledge in between, on HbA1c, got almost the same score at the first audit, but found partly different documents. So the next version will join two independent searches.

## What is not solid yet

- No person has read the values again. It is the most important limit.
- The map between tests, diseases and bodies is a draft from memory.
- Several national documents were only reported, not read: the European page says which.
- The American goals of 2026 on blood fats are read from a university page, because the original does not open to programs.
- A single AI did everything: it can always be wrong in the same way.
- The opinions of well-known experts were searched only for the three tests of the reviews.

## What comes next

1. A person reads the first three reviews and signs what was checked.
2. The panel of blood fats is completed, then glucose, kidneys and iron.
3. The bodies of the map are confirmed on their documents, starting from the same tests.
4. The other AIs, the medical ones included, answer the same questions and a program compares them.
5. Everything flows into one big table: test by test, each voice beside the others.

**To do it all again:** data, questions, programs and failed attempts are public in the [project](https://github.com/hackingbiology/biomarkers-range). `make all` rebuilds the catalog, `make eu` reads the European documents again, `run.py full <test>` repeats a review.

This is not medical advice. For your own tests, the interval printed on your report is the one that counts.
