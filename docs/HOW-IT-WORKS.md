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
| [Complete reviews](../ai4l-biomarkers/creation) | 27 tests, 2300 values | 0 passed, 0 read by a person |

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

The table is built from the documents read so far, only with public bodies, medical societies and international bodies. It is for adults: the limits for pregnancy and for children are in the [big table](../table/index.html). The last column matters: **two equal values are not two confirmations, if one copied the other.**

| Test | Where | Who | Normal | Mild step | Risk factor | Disease | Taken from |
|---|---|---|---|---|---|---|---|
| Fasting glucose | World | World Health Organization, 1999 | < 6.1 mmol/l | 6.1–<7.0 mmol/l | — | ≥ 7.0 mmol/l | — |
| Fasting glucose | Europe | European Diabetes Epidemiology Group, 2006 | — | 6.1–6.9 mmol/l | — | — | — |
| Fasting glucose | United States | American Diabetes Association, 2026 | — | 100–125 mg/dL | — | ≥ 126 mg/dL | — |
| Fasting glucose | China | Guideline for the Management of Diabetes Mellitus in the Elderly in China (Guo et al.), 2024 | — | — | — | ≥ 7.0 mmol/L | World Health Organization |
| Fasting glucose | China | Office for Primary Diabetes Care of the National Basic Public Health Service Program and Chinese Diabetes Society (Jia et al.), 2025 | — | 6.1–<7.0 mmol/L; ≥ 5.6 mmol/L; ≥ 6.1 mmol/L | — | ≥ 7.0 mmol/L | World Health Organization |
| Fasting glucose | United Kingdom | National Institute for Health and Care Excellence (NICE), 2012 | — | 5.5–6.9 mmol/l; < 5.5 mmol/l | — | ≥ 7.0 mmol/l | — |
| Fasting glucose | Germany | German Diabetes Association (DDG), 2020 | — | 5.6–6.9 mmol/L | — | ≥ 7.0 mmol/L | — |
| HbA1c | World | International Diabetes Federation (IDF), 2025 | — | — | — | ≥ 6.5 % | — |
| HbA1c | World | International Expert Committee, 2009 | — | 6.0–<6.5 % | — | ≥ 6.5 % | — |
| HbA1c | World | World Health Organization (WHO), 2011 | — | — | — | ≥ 6.5 % | — |
| HbA1c | United States | American Diabetes Association (ADA), 2027 | < 5.7 % | 5.7–6.4 %; > 6.0 % | — | ≥ 6.5 % | — |
| HbA1c | China | Chinese Diabetes Society, 2025 | — | ≥ 5.7 % | — | ≥ 6.5 % | — |
| HbA1c | United Kingdom | Diabetes UK, 2026 | — | 42–47 mmol/mol | — | — | NICE |
| HbA1c | United Kingdom | National Institute for Health and Care Excellence (NICE), 2017 | — | 42–47 mmol/mol; < 42 mmol/mol; 44–47 mmol/mol | — | ≥ 48 mmol/mol | World Health Organization |
| HbA1c | Germany | German National Disease Management Guideline for Type 2 Diabetes (NVL), 2023 | < 5.7 % | 5.7–<6.5 % | — | ≥ 6.5 % | American Diabetes Association |
| Total cholesterol | World | World Health Organization, 2021 | — | — | ≥ 5.0 mmol/L | — | — |
| Total cholesterol | World | World Health Organization, Global Health Observatory | < 5.0 mmol/L | — | — | — | — |
| Total cholesterol | Europe | European Atherosclerosis Society and European Federation of Clinical Chemistry and Laboratory Medicine, 2016 | — | — | ≥ 5 mmol/L | — | desirable cut-points of guidelines and consensus statements |
| Total cholesterol | Europe | European Atherosclerosis Society, 2013 | — | — | ≥ 8 mmol/L | — | — |
| Total cholesterol | Europe | European Society of Cardiology and European Atherosclerosis Society, 2019, 2020 | — | — | > 8 mmol/L | — | — |
| Total cholesterol | United States | Centers for Disease Control and Prevention (CDC), 2024 | — | — | > 200 mg/dL | — | — |
| Total cholesterol | United States | MedlinePlus, National Library of Medicine | < 200 mg/dL | — | — | — | — |
| Total cholesterol | United States | NHLBI Expert Panel on children and adolescents, 2011 | < 190 mg/dL | 190–224 mg/dL | ≥ 225 mg/dL | — | Lipid Research Clinics Prevalence Study |
| Total cholesterol | United States | National Center for Health Statistics (CDC), 2024 | — | — | ≥ 240 mg/dL | — | — |
| Total cholesterol | United States | National Cholesterol Education Program, Adult Treatment Panel III (NHLBI), 2001 | < 200 mg/dL | 200–239 mg/dL | ≥ 240 mg/dL | — | — |
| Total cholesterol | China | Joint Committee on the 2023 Chinese guideline for lipid management, 2023 | < 5.2 mmol/L | 5.2–<6.2 mmol/L | ≥ 6.2 mmol/L; ≥ 7.2 mmol/L | — | — |
| Total cholesterol | United Kingdom | National Health Service (NHS), 2026 | < 5 mmol/L | — | — | — | — |
| Total cholesterol | United Kingdom | National Institute for Health and Care Excellence (NICE), 2023 | — | — | > 7.5 mmol/l; > 9.0 mmol/l; > 9.0 mmol per litre | — | — |
| LDL cholesterol | Europe | ESC/EAS, 2019 | — | — | > 190 mg/dl | — | — |
| LDL cholesterol | Europe | European Atherosclerosis Society and European Federation of Clinical Chemistry and Laboratory Medicine, joint consensus, 2016 | — | ≥ 3 mmol/L | — | — | earlier guidelines and consensus statements |
| LDL cholesterol | Europe | European Atherosclerosis Society, 2023 | — | — | — | > 10 mmol/L | — |
| LDL cholesterol | United States | ACC/AHA and nine other US societies, 2026 | — | — | 160–189 mg/dL | ≥ 190 mg/dL | — |
| LDL cholesterol | United States | MedlinePlus, US National Library of Medicine | — | 130–159 mg/dL | 160–189 mg/dL; ≥ 190 mg/dL | — | NCEP Adult Treatment Panel III |
| LDL cholesterol | China | Chinese Society of Cardiology (atherosclerosis and coronary heart disease group), 2018 | — | — | ≥ 3.8 mmol/L | ≥ 4.7 mmol/L | — |
| LDL cholesterol | China | Joint Committee on the Chinese Guidelines for Lipid Management, 2023 | < 3.4 mmol/L | 3.4–<4.1 mmol/L | ≥ 4.1 mmol/L; ≥ 4.9 mmol/L | — | — |
| LDL cholesterol | United Kingdom | National Institute for Health and Care Excellence (NICE), 2008 | — | — | — | > 13 mmol/l | — |
| HDL cholesterol | World | Harmonized Definition (joint interim statement of 2009), 2009 | — | — | < 40 mg/dL; < 50 mg/dL | — | — |
| HDL cholesterol | World | International Diabetes Federation, 2021 | — | — | < 1.04 mmol/L; < 1.29 mmol/L | — | — |
| HDL cholesterol | World | World Health Organization, 2018 | — | — | < 35 mg/dL; < 39 mg/dL | — | — |
| HDL cholesterol | Europe | European Group for the Study of Insulin Resistance (EGIR), 2018 | — | — | < 39 mg/dL | — | — |
| HDL cholesterol | Europe | European Society of Cardiology and European Atherosclerosis Society, 2019 | — | — | > 2.3 mmol/L | — | — |
| HDL cholesterol | United States | MedlinePlus (US National Library of Medicine), 2024 | — | — | < 40 mg/dL; < 50 mg/dL | — | — |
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
| Triglycerides | United States | US National Heart, Lung, and Blood Institute, 2023 | < 150 mg/dL | 150–199 mg/dL | > 175 mg/dL; 200–499 mg/dL | ≥ 150 mg/dL | — |
| Triglycerides | China | Chinese Diabetes Society, 2013 | — | — | ≥ 1.7 mmol/L | — | — |
| Triglycerides | China | Chinese lipid guideline committee, 2023 | < 1.7 mmol/L | 1.7–<2.3 mmol/L | ≥ 2.3 mmol/L | — | — |
| Triglycerides | United Kingdom | National Institute for Health and Care Excellence, 2023 | — | — | 4.5–9.9 mmol per litre | — | — |
| Kidney function (eGFR) | World | KDIGO 2024, 2025 | ≥ 90 mL/min per 1.73 m^2 | 60–89 mL/min per 1.73 m^2 | — | < 60 mL/min per 1.73 m^2 | — |
| Kidney function (eGFR) | United States | AHA/ACC/ADA/ASN, 2026 | — | — | — | < 60 mL/min/1.73 m^2 | — |
| Kidney function (eGFR) | United States | American Diabetes Association, 2026 | — | 60–<90 mL/min/1.73 m2 | — | < 60 mL/min/1.73 m2 | ADA and KDIGO consensus report of 2022 |
| Kidney function (eGFR) | United States | National Kidney Foundation, 2026 | ≥ 90  | 60–89  | — | — | — |
| Kidney function (eGFR) | China | Clinical practice guidelines working group of the Kidney Disease Dialysis Special Committee of the China Association of Non-Public Medical Institutions (中国非公立医疗机构协会肾脏病透析专委会临床实践指南工作组), 2026 | — | 60–89 ml·min⁻¹·(1.73 m²)⁻¹ | — | < 60 ml·min⁻¹·(1.73 m²)⁻¹ | KDIGO |
| Kidney function (eGFR) | United Kingdom | NICE, 2021 | ≥ 90 ml/min/1.73 m2 | 60–89 ml/min/1.73 m2 | — | 45–59 ml/min/1.73 m2; 30–44 ml/min/1.73 m2 | KDIGO 2012 |
| Kidney function (eGFR) | Germany | German societies of general practice (DEGAM) and nephrology (DGfN), 2025 | — | — | — | < 60 mL/min/1.73 m² | KDIGO 2024 and NICE 2021 |
| Albumin in urine | World | KDIGO, 2024 | < 30 mg/g | 30–300 mg/g | — | > 300 mg/g; ≥ 30 mg/g | — |
| Albumin in urine | Europe | European Society of Hypertension, 2023 | < 30 mg/g | 30–300 mg/g | — | > 30 mg/g | KDIGO 2012 |
| Albumin in urine | United States | AHA/ACC/ADA/ASN, 2026 | — | — | — | ≥ 30 mg/g | — |
| Albumin in urine | United States | American Diabetes Association, 2026 | < 30 mg/g | 30–<300 mg/g | — | ≥ 300 mg/g; > 30 mg/g | — |
| Albumin in urine | United States | National Kidney Foundation, 2023 | — | 30–299 mg/g | — | — | — |
| Albumin in urine | China | Chinese clinical practice guideline on chronic kidney disease 2026, 2026 | — | 30–300 mg/g | — | ≥ 30 mg/g | — |
| Albumin in urine | China | Chinese expert consensus on diabetic kidney disease in primary care, 2024 | — | — | — | ≥ 30 mg/g | — |
| Albumin in urine | China | Guideline for the Management of Diabetes Mellitus in the Elderly in China, 2024 | — | — | — | > 30 mg/g | — |
| Albumin in urine | United Kingdom | NICE, 2021 | < 3 mg/mmol | 3–30 mg/mmol | — | > 30 mg/mmol; ≥ 3 mg/mmol | KDIGO 2012 |
| Creatinine | World | Acute Disease Quality Initiative (ADQI) and International Club of Ascites (ICA), 2024 | — | — | — | ≥ 0.3 mg/dl | KDIGO |
| Creatinine | World | International Myeloma Working Group (IMWG) | — | — | — | > 177 micro mol/L | — |
| Creatinine | World | Kidney Disease: Improving Global Outcomes (KDIGO), 2024 | — | — | — | ≥ 0.3 mg/dl; ≥ 1.5 times baseline; 1.5–1.9 times baseline; 2.0–2.9 times baseline; < 60 ml/min per 1.73 m2 | RIFLE and AKIN criteria |
| Creatinine | Europe | European Renal Best Practice (ERBP), 2012 | — | — | — | > 0.3 mg/dl | KDIGO |
| Creatinine | United States | National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK), 2015 | — | — | — | < 60 mL/min/1.73 m2 | — |
| Creatinine | United Kingdom | National Institute for Health and Care Excellence (NICE), 2024 | — | 60–89 ml/min/1.73 m2 | — | ≥ 26 micromol/litre; ≥ 50 % rise; < 60 ml/min/1.73 m2; > 20 % rise; 45–59 ml/min/1.73 m2 | KDIGO 2012 |
| Ferritin | World | World Health Organization, 2024 | — | — | > 150 µg/L; > 200 µg/L | < 15 ng/mL; < 15 ug/L | an earlier WHO recommendation |
| Ferritin | Europe | European Association for the Study of the Liver, 2022 | — | — | — | > 200 μg/L; > 300 μg/L | — |
| Ferritin | Europe | Iolascon et al., in collaboration with the European Hematology Association, 2024 | — | — | — | < 30 ug/L | — |
| Ferritin | United States | American Gastroenterological Association, 2020 | — | — | — | < 45 ng/mL | — |
| Ferritin | United States | American Society of Hematology, 2026 | — | — | — | ≤ 30 ng/mL; ≤ 50 ng/mL | — |
| Ferritin | China | Chinese Society of Hepatology, Chinese Medical Association, 2024 | — | — | — | > 200 ng/ml; > 300 ng/ml | EASL 2022 and ACG 2019 |
| Ferritin | China | Red Blood Cell Diseases (Anemia) Group, Chinese Society of Hematology, Chinese Medical Association, 2019 | — | — | — | < 20 µg/L | — |
| Ferritin | United Kingdom | British Society of Gastroenterology, 2021 | — | 15–<30 µg/L | — | < 15 µg/L; < 45 µg/L | — |
| Haemoglobin | World | International Consensus Classification (Gianelli et al.), 2022 | — | — | — | > 16.0 g/dL; > 16.5 g/dL; > 18.5 g/dL | WHO classification of 2017 |
| Haemoglobin | World | International consensus statement on chronic mountain sickness (read through Zubieta-Calleja et al., who reject a fixed value), 2025 | — | — | — | > 21 gm %; > 19 gm % | — |
| Haemoglobin | World | KDIGO, 2026 | — | — | — | < 12 g/dL; < 13 g/dL | WHO 1968 |
| Haemoglobin | World | World Health Organization (read through the Guideline Central summary), 2024 | — | 110–119 g/L; 110–129 g/L | — | < 120 g/L; < 130 g/L; 80–109 g/L | — |
| Haemoglobin | Europe | European LeukemiaNet, 2018 | — | — | — | > 16.5 g/dl; > 18.5 g/dl | WHO 2016 diagnostic criteria |
| Haemoglobin | Europe | Iolascon et al., with the European Hematology Association, 2024 | — | — | — | < 120 g/L; < 130 g/L | WHO 2011 |
| Haemoglobin | United States | American Gastroenterological Association (read through American Family Physician), 2021 | — | — | — | < 12 g per dL; < 13 g per dL | — |
| Haemoglobin | China | Leukemia and Lymphoma Group, Chinese Society of Hematology, 2022 | — | — | — | > 160 g/L; > 165 g/L | WHO 2016 |
| Haemoglobin | China | Red Blood Cell Diseases (Anemia) Group, Chinese Society of Hematology, 2019 | — | — | — | < 110 g/L; < 120 g/L | the "Chinese standard" |
| Haemoglobin | China | State standard WS/T 441-2013 of China (read through the Hubei health commission), 2025 | — | — | — | < 120 g/L; < 130 g/L | — |
| TSH | Europe | European Thyroid Association, 2025 | — | 4.0–10.0 mU/l; > 10 mU/l; 0.1–0.39 mIU/l; < 0.1 mIU/l; > 10 mU/L; 7–10 mU/L | — | — | — |
| TSH | United States | AACE and ATA, 2012 | — | < 10 mIU/L | — | — | — |
| TSH | United States | American Thyroid Association, 2016 | — | 0.1–0.4 mIU per L; < 0.1 mIU per L | — | — | — |
| TSH | China | Chinese Society of Endocrinology and partners, 2022 | — | < 0.1 mU/L | — | — | — |
| TSH | China | Chinese Society of Endocrinology, 2017 | — | < 10 mIU/L; ≥ 10 mIU/L | — | — | — |
| TSH | United Kingdom | NICE, 2019 | — | ≥ 10 mlU/litre; < 0.1 Miu/litre; < 10 mlU/litre | — | — | — |
| Vitamin D | Europe | Central and Eastern European expert consensus (Pludowski et al.), 2022 | 30–50 ng/mL | 20–<30 ng/mL | — | < 20 ng/mL | — |
| Vitamin D | United States | Endocrine Society 2011, withdrawn in 2024, 2011 | — | — | — | < 50 nmol/L | — |
| Vitamin D | United States | Institute of Medicine, written by its committee members (Ross et al.), 2011 | ≥ 20 ng/ml | — | — | — | — |
| Vitamin D | United States | The clinician's guide to prevention and treatment of osteoporosis (LeBoff et al.), 2022 | ≥ 20 ng/mL | — | — | — | — |
| Vitamin D | China | 2025 consensus of the Chinese Medical Association, 2026 | > 30 ng/ml | 20–30 ng/ml | — | < 20 ng/ml | — |
| Vitamin D | China | National Health Commission of China, 2020 | ≥ 20 ng/mL | 12–<20 ng/mL | — | < 12 ng/mL | — |
| Vitamin D | United Kingdom | Royal Osteoporosis Society, 2020 | > 50 nmol/L | 25–50 nmol/L | — | < 25 nmol/L | — |
| Vitamin D | United Kingdom | Scientific Advisory Committee on Nutrition, 2024 | — | — | < 25 nmol/L | — | — |
| Vitamin B12 | World | World Health Organization, 2016 | > 221 pmol/L | 148–221 pmol/L | — | < 148 pmol/L | — |
| Vitamin B12 | China | National Health and Family Planning Commission of China, 2016 | — | — | — | < 74-103 pmol/L | 《血液病诊断及疗效标准》 |
| Vitamin B12 | United Kingdom | NICE, 2024 | > 258 pmol per litre | 133–258 pmol per litre; 25–70 pmol per litre | — | < 133 pmol per litre; < 25 pmol per litre | — |
| hs-CRP | Europe | European Society of Cardiology / European Atherosclerosis Society, 2025 | — | — | > 2 mg/L | — | — |
| hs-CRP | United States | ACC/AHA and partner societies, 2026 | — | — | ≥ 2 mg/L | — | — |
| hs-CRP | United States | American College of Cardiology / American Heart Association, 2019 | — | — | ≥ 2.0 mg/L | — | 2018 AHA/ACC cholesterol guideline |
| hs-CRP | United States | CDC and AHA (statement of 2003), 2003 | < 1.0 mg/L | — | > 3.0 mg/L | — | — |
| hs-CRP | China | Committees of the Chinese Medical Doctor Association (中国医师协会) and the evidence-based medicine branch of 中国医疗保健国际交流促进会, with others, 2026 | < 1.0 mg/L | — | > 3.0 mg/L | — | — |
| hs-CRP | China | Joint committee of the Chinese guideline for lipid management, 2023 | — | — | ≥ 2.0 mg/L | — | — |
| hs-CRP | Canada | Canadian Cardiovascular Society, 2021 | — | — | ≥ 2.0 mg/L | — | — |
| Homocysteine | Europe | DACH-LIGA Homocysteine (German, Austrian and Swiss Homocysteine Society), 2003 | — | > 12 micromol/l | — | — | — |
| Homocysteine | Europe | Huemer et al., guideline on remethylation disorders, 2017 | — | — | — | > 50 μmol/L | Carrillo-Carrasco et al. 2009 |
| Homocysteine | Europe | Morris et al., 2017 | — | — | — | > 100 μmol/L | — |
| Homocysteine | United States | American Society of Human Genetics / American College of Medical Genetics working group, 1998 | — | 10–15 microM | > 15 microM | — | — |
| Homocysteine | United States | Association for Diagnostics & Laboratory Medicine (ADLM), 2023 | — | — | — | > 100 uM | — |
| Homocysteine | China | Shanghai Municipal Center for Disease Control and Prevention, 2023 | 5–15 μmol/L | 15–30 μmol/L | — | > 15.0 μmol/L; 31–100 μmol/L; > 100 μmol/L | — |
| Uric acid | World | ACR and EULAR, 2015 | — | — | — | ≥ 10 mg/dl | — |
| Uric acid | United States | American College of Rheumatology (ACR), 2020 | — | ≥ 6.8 mg/dl | — | — | — |
| Uric acid | China | Chinese Rheumatology Association and the Committee for Rheumatologists and Immunologists of Chinese Primary Health Care Foundation, 2026 | — | > 420 μmol/L | — | — | — |
| Uric acid | China | Expert panel of the 2024 Chinese guideline update (Sun et al.), 2025 | — | > 420 μmol/L | ≥ 9 mg/dL | — | the 2019 Chinese guideline |
| Uric acid | United Kingdom | NICE, 2022 | — | — | — | ≥ 360 micromol/litre | — |
| Uric acid | Japan | Guideline group for renal hypouricemia (Nakayama et al.), 2019 | — | 2.1–3.0 mg/dl | — | ≤ 2.0 mg/dl | — |
| Uric acid | Japan | Japanese guideline on hyperuricemia and gout, 3rd edition, 2021 | — | > 7 mg/dL | ≥ 9 mg/dL | — | — |
| ALT | Europe | EASL, EASD and EASO (European societies for liver, diabetes and obesity), 2024 | — | — | > 33 U/L; > 25 U/L | — | Prati 2002 |
| ALT | United States | American Association for the Study of Liver Diseases (AASLD), 2023 | — | — | — | > 5 × ULN | — |
| ALT | United States | American College of Gastroenterology (ACG), 2017 | ≤ 33 IU/l; ≤ 25 IU/l | — | — | — | — |
| ALT | United States | American College of Gastroenterology (ACG), Kwo et al., 2017 | — | < 2 X ULN; 2–5 X ULN | — | — | — |
| ALT | China | Chinese Medical Biotechnology Association and Chinese Society of Hepatology, drug-induced liver disease groups (read in the reprint of cn-healthcare.com), 2023 | — | — | — | ≥ 5 ×ULN; ≥ 3 ×ULN | — |
| ALT | United Kingdom | British Society of Gastroenterology (BSG), Gleeson et al., 2025 | — | — | — | ≥ 5 × ULN | the Paris criteria |
| ALT | United Kingdom | British Society of Gastroenterology (BSG), McPherson et al., 2026 | — | < 5 × ULN | — | — | — |
| Potassium | World | Lindner et al., summary of a KDIGO conference, 2020 | — | — | — | ≥ 5.5 mmol/l | European Resuscitation Council 2015 |
| Potassium | Europe | Working Group on Cardiovascular Pharmacotherapy of the European Society of Cardiology, 2018 | — | 5.0–<5.5 mEq/L | — | > 5 mmol/L; 5.5–6.0 mEq/L | — |
| Potassium | United States | American Heart Association, 2005, 2005 | — | 5.1–5.9 mmol/L | — | 6.0–7.0 mmol/L | — |
| Potassium | United States | US National Kidney Foundation, 2014, 2014 | — | 5.1–5.5 mmol/L | — | 5.6–6.0 mmol/L | — |
| Potassium | China | Chinese multidisciplinary expert consensus on hyperkalaemia, 2026 | — | 5.0–5.5 mmol/L | — | > 5.0 mmol/L; 5.5–<6.5 mmol/L | — |
| Potassium | United Kingdom | NHS Specialist Pharmacy Service, 2026 | — | 3.0–3.5 mmol/L | — | < 3.5 mmol/L; 2.5–2.9 mmol/L | — |
| Potassium | United Kingdom | Resuscitation Council UK, 2025 | — | — | — | 6.0–6.4 mmol L-1 | European Resuscitation Council 2025 |
| Potassium | United Kingdom | UK Kidney Association, 2026 | — | 5.5–5.9 mmol/l | — | ≥ 5.5 mmol/l; 6.0–6.4 mmol/l | European Resuscitation Council |
| Potassium | Canada | Canadian Cardiovascular Society, 2016, 2016 | — | 5.0–5.5 mmol/L | — | 5.6–5.9 mmol/L | — |
| Calcium | United Kingdom | NHS Lothian, 2021 | — | — | — | > 2.6 mmol/L | — |
| Calcium | United Kingdom | NICE, 2019 | — | — | — | ≥ 2.6 mmol/litre | — |
| Calcium | United Kingdom | Society for Endocrinology, 2016 | — | < 3.0 mmol/L; > 1.9 mmol/L | — | 3.0–3.5 mmol/L | — |
| Sodium | Europe | European Society of Intensive Care Medicine, European Society of Endocrinology and European Renal Association, 2014 | — | — | — | < 135 mmol/l | — |
| Sodium | China | Electrolyte disorders group, Chinese Society of Endocrinology (Chinese Medical Association), 2023 | — | 130–135 mmol/L | — | < 135 mmol/L; 125–129 mmol/L | — |
| Sodium | United Kingdom | NHS Highland, 2026 | — | 146–149 mmol/L | — | > 145 mmol/L; 150–159 mmol/L | — |
| Sodium | United Kingdom | Society for Endocrinology, 2016 | — | 130–135 mmol/L | — | 125–129 mmol/L | — |
| Platelets | World | International Consensus Classification (Arber and colleagues), 2022 | — | — | — | ≥ 450 ×10^9/L | — |
| Platelets | China | Chinese Society of Hematology, Chinese Medical Association, 2026 | — | — | — | < 100 ×10^9/L; ≥ 450 ×10^9/L | International Consensus Classification 2022 |
| Platelets | United Kingdom | UK guidance, 2020 | — | — | > 400 ×10^9/L | — | — |
| Platelets | Germany | DGHO with the Austrian and Swiss haematology societies (Onkopedia), 2024 | — | — | — | < 100 x 10^9/L | internationally accepted criteria |
| PSA | Europe | European Association of Urology (with EANM, ESTRO, ESUR, ISUP, SIOG), 2026 | — | 3–10 ng/mL | ≥ 3.0 ng/mL; > 100 ng/mL | — | — |
| PSA | United States | American Cancer Society, 2026 | — | — | ≥ 3.0 ng/mL; ≥ 6.5 ng/mL | — | — |
| PSA | United States | American Urological Association / Society of Urologic Oncology, 2023 | — | 1–3 ng/mL | > 4 ng/mL; ≥ 3 ng/mL; > 2.5 ng/mL; > 3.5 ng/mL; > 4.5 ng/mL; > 6.5 ng/mL | — | early studies of patients thought to be free of prostate cancer |
| PSA | United States | National Cancer Institute, 2026 | — | — | > 4.0 ng/mL | — | — |
| PSA | United States | National Comprehensive Cancer Network, 2026 | — | 1–3 ng/mL; 4–10 ng/mL | ≥ 4 ng/mL | — | — |
| PSA | China | National Cancer Center of China, guideline commissioned by the National Health Commission; read in the reprint on cn-healthcare.com, 2022 | < 1.0 ng/ml | 4.0–10.0 ng/ml | > 4.0 ng/ml; > 10.0 ng/ml | — | Chinese treatment standard for prostate cancer |
| PSA | United Kingdom | National Institute for Health and Care Excellence, 2026 | — | — | > 2.5 micrograms/litre; > 3.5 micrograms/litre; > 4.5 micrograms/litre; > 6.5 micrograms/litre | — | studies of people with symptoms |
| PSA | Germany | German S3 guideline on prostate cancer, 2025 | < 1.5 ng/ml | 1.5–2.99 ng/ml | ≥ 3 ng/ml | — | — |
| IGF-1 | World | Acromegaly Consensus Group (14th conference), 2024 | — | — | — | > 1.3 times the upper limit of normal (ULN) for age | — |
| IGF-1 | World | GH Research Society, with European, Japanese, Australian and paediatric endocrine societies, 2007 | — | — | — | < None low; no figure given | — |
| IGF-1 | World | Growth Hormone Research Society, Delphi survey (Arlien-Søborg et al.), 2025 | — | — | — | < None subnormal; no figure given in the abstract | — |
| IGF-1 | United States | American Association of Clinical Endocrinologists and American College of Endocrinology, 2019 (read through Aversa et al. 2024), 2024 | — | — | — | < −2 SDS | — |
| IGF-1 | United States | Endocrine Society (read through the Acromegaly Consensus Group, 2024), 2014 | — | — | — | < None above normal for age; no figure given | — |
| Total testosterone | World | Fifth International Consultation on Sexual Medicine (ICSM 2024), 2025 | — | — | — | < 12 nmol/L | — |
| Total testosterone | World | International Society for Sexual Medicine, 2025 | — | — | — | < 350 ng/dL | — |
| Total testosterone | World | International Society for the Study of the Aging Male, 2025 | — | — | — | < 350 ng/dL | — |
| Total testosterone | World | International expert panel for general practitioners, sponsored by the Androgen Society, 2026 | — | — | — | < 12 nmol/L | — |
| Total testosterone | Europe | European Academy of Andrology, 2025 | > 12 nmol/L | 8–12 nmol/L | — | < 8 nmol/L | — |
| Total testosterone | Europe | European Association of Urology, 2026 | — | < 12 nmol/L | — | ≤ 12 nmol/L; < 8 nmol/L | — |
| Total testosterone | United States | American Association of Clinical Endocrinology, 2025 | — | — | — | < 200 ng/dL | — |
| Total testosterone | United States | American Urological Association 2018, 2018 | — | — | — | < 300 ng/dL | — |
| Total testosterone | United States | Endocrine Society, 2026 | — | 200–400 ng/dL | — | < 264 ng/dL; < 300 ng/dL | Travison et al. 2017 |
| Total testosterone | China | China Association for Health Care of the Elderly, committee on growth and gonadal disease (中国老年保健协会生长发育和性腺疾病专业委员会), 2025 | — | — | — | ≤ 3.5 ng/ml | — |
| Total testosterone | United Kingdom | British Society for Sexual Medicine, 2023 | — | 8–14 nmol/L; 8–12 nmol/L | — | < 12 nmol/L | — |
| Total testosterone | United Kingdom | Society for Endocrinology 2022, 2022 | > 12 nmol/L | — | — | < 8 nmol/L | — |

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

They prove that the path works from beginning to end, with a single AI, Claude. In all 2300 values, 2215 with the sentence found in the document by a program, for 235 dollars of consumption. **0 of 27 passed every point, and 0 were read by a person.**

| Test | Version | Values | Proved by the program | Points passed | Wrong at the end |
|---|---|---|---|---|---|
| ALT | 0.3.0 | 96 | 90 | 50 / 57 | 0 |
| ApoB | 0.2.0 | 84 | 77 | 53 / 56 | 0 |
| Calcium | 0.3.0 | 94 | 82 | 49 / 57 | 3 |
| Creatinine | 0.3.0 | 76 | 75 | 52 / 57 | 1 |
| Kidney function (eGFR) | 0.3.0 | 73 | 64 | 50 / 57 | 0 |
| Fasting glucose | 0.3.0 | 75 | 75 | 53 / 57 | 0 |
| Ferritin | 0.3.0 | 105 | 100 | 51 / 57 | 2 |
| HbA1c | 0.1.0 | 79 | 77 | 47 / 53 | 2 |
| HDL cholesterol | 0.2.0 | 76 | 76 | 50 / 56 | 1 |
| Haemoglobin | 0.3.0 | 115 | 106 | 53 / 57 | 1 |
| Homocysteine | 0.3.0 | 84 | 83 | 53 / 57 | 0 |
| hs-CRP | 0.3.0 | 62 | 59 | 52 / 57 | 0 |
| IGF-1 | 0.3.0 | 79 | 71 | 56 / 57 | 0 |
| LDL cholesterol | 0.2.0 | 84 | 84 | 50 / 56 | 5 |
| Lp(a) | 0.2.0 | 67 | 67 | 51 / 56 | 0 |
| Platelets | 0.3.0 | 73 | 71 | 50 / 57 | 3 |
| Potassium | 0.3.0 | 78 | 78 | 55 / 57 | 0 |
| PSA | 0.3.0 | 97 | 97 | 50 / 57 | 0 |
| Sodium | 0.3.0 | 97 | 97 | 53 / 57 | 1 |
| Total cholesterol | 0.3.0 | 85 | 82 | 54 / 57 | 0 |
| Total testosterone | 0.3.0 | 94 | 93 | 53 / 57 | 2 |
| Triglycerides | 0.2.0 | 103 | 96 | 48 / 56 | 0 |
| TSH | 0.3.0 | 79 | 78 | 52 / 57 | 2 |
| Albumin in urine | 0.3.0 | 61 | 60 | 50 / 57 | 0 |
| Uric acid | 0.3.0 | 107 | 105 | 54 / 57 | 1 |
| Vitamin B12 | 0.3.0 | 79 | 74 | 52 / 57 | 0 |
| Vitamin D | 0.3.0 | 98 | 98 | 51 / 57 | 1 |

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
