# From the test to its diseases, to the bodies that set the limit

Written by `scripts/diseases.py` from `diseases.json`. First draft by an AI from memory (`diseases_2026-12-31_claude-opus-5-6_1.json`): 46 pairs of test and disease, 86 bodies, 181 links, **125 read** (◦: a limit of that body for that disease is in the [big table](../table/index.html), with its quotation; the pairing is by an AI) and **0 confirmed** by a person (✓).

These bodies mostly give limits for a decision and goals for people who are ill. They are not the usual values of healthy people, and not optimal values for everybody.

Names not found in MeSH: Chemical and Drug Induced Liver Injury.

| Test | Disease (MeSH) | Used for | World | Europe | United States | China | Single countries | Not known |
|---|---|---|---|---|---|---|---|---|
| fasting glucose | [Diabetes Mellitus](https://id.nlm.nih.gov/mesh/D003920.html) | diagnosis, follow_up | WHO 2006 ◦ | ESC 2023, takes it from another | ADA 2025 ◦ | CDS 2021, takes it from another ◦ | DE: DDG 2023 ◦ | — |
| fasting glucose | [Prediabetic State](https://id.nlm.nih.gov/mesh/D011236.html) | diagnosis, risk | WHO 2006 ◦ | ESC 2023 | ADA 2025 ◦ | CDS 2021, takes it from another ◦ | GB: NICE 2012 ◦ | — |
| fasting glucose | [Diabetes, Gestational](https://id.nlm.nih.gov/mesh/D016640.html) | diagnosis, follow_up | WHO 2013, takes it from another; IADPSG 2010 ◦ | — | ADA 2025, takes it from another ◦ | CSOG 2022, takes it from another | GB: NICE 2015 ◦ | europe |
| HbA1c | [Diabetes Mellitus](https://id.nlm.nih.gov/mesh/D003920.html) | diagnosis | WHO 2011 ◦ | ESC 2023, takes it from another | ADA 2025 ◦ | CDS 2021, takes it from another ◦ | DE: DDG 2023 | — |
| HbA1c | [Diabetes Mellitus, Type 2](https://id.nlm.nih.gov/mesh/D003924.html) | follow_up | IDF 2025 ◦ | EASD 2022 ◦ | ADA 2025 ◦ | CDS 2021 ◦ | GB: NICE 2015 ◦; FR: HAS 2024 | — |
| HbA1c | [Prediabetic State](https://id.nlm.nih.gov/mesh/D011236.html) | diagnosis, risk | — | — | ADA 2025 ◦ | — | GB: NICE 2012 ◦ | world, europe, china |
| LDL cholesterol | [Cardiovascular Diseases](https://id.nlm.nih.gov/mesh/D002318.html) | risk, follow_up | IAS 2014 | ESC/EAS 2019 ◦ | ACC/AHA 2018 ◦ | JCCGLM 2023 ◦ | GB: NICE 2023 ◦ | — |
| LDL cholesterol | [Hyperlipoproteinemia Type II](https://id.nlm.nih.gov/mesh/D006938.html) | diagnosis, follow_up | — | EAS 2013, takes it from another ◦ | AHA 2015 ◦ | JCCGLM 2023 | GB: NICE 2008, takes it from another ◦ | world |
| apolipoprotein B | [Cardiovascular Diseases](https://id.nlm.nih.gov/mesh/D002318.html) | risk, follow_up | — | ESC/EAS 2019 | ACC/AHA 2018 ◦; NLA 2024 ◦ | JCCGLM 2023 ◦ | — | world |
| lipoprotein(a) | [Cardiovascular Diseases](https://id.nlm.nih.gov/mesh/D002318.html) | risk | — | EAS 2022 ◦; ESC/EAS 2025 ◦ | ACC/AHA 2018 ◦; NLA 2024 ◦ | JCCGLM 2023 ◦ | GB: HEART UK 2019 ◦ | world |
| triglycerides | [Hypertriglyceridemia](https://id.nlm.nih.gov/mesh/D015228.html) | diagnosis, danger, follow_up | — | ESC/EAS 2019 ◦ | ES 2012 ◦; ACC 2021 ◦ | JCCGLM 2023 ◦ | GB: NICE 2023 ◦ | world |
| triglycerides | [Metabolic Syndrome](https://id.nlm.nih.gov/mesh/D024821.html) | diagnosis | IDF 2006, takes it from another ◦ | — | AHA/NHLBI 2005, takes it from another ◦ | CDS 2021 ◦ | — | europe |
| creatinine with eGFR | [Renal Insufficiency, Chronic](https://id.nlm.nih.gov/mesh/D051436.html) | diagnosis, follow_up, risk | KDIGO 2024 ◦ | ESC 2023, takes it from another ◦ | NKF-KDOQI 2014, takes it from another ◦ | CSN 2023, takes it from another | GB: NICE 2021, takes it from another ◦; FR: HAS 2021, takes it from another | — |
| creatinine with eGFR | [Acute Kidney Injury](https://id.nlm.nih.gov/mesh/D058186.html) | diagnosis, danger | KDIGO 2012 | ERBP 2012, takes it from another | NKF-KDOQI 2013, takes it from another | — | GB: NICE 2019, takes it from another | china |
| urine albumin/creatinine | [Renal Insufficiency, Chronic](https://id.nlm.nih.gov/mesh/D051436.html) | diagnosis, risk, follow_up | KDIGO 2024 ◦ | ESH 2023, takes it from another ◦ | NKF-KDOQI 2014, takes it from another | — | GB: NICE 2021, takes it from another ◦ | china |
| urine albumin/creatinine | [Diabetic Nephropathies](https://id.nlm.nih.gov/mesh/D003928.html) | diagnosis, follow_up, risk | KDIGO 2022 | ESC 2023, takes it from another ◦ | ADA 2025 ◦ | CDS 2021 | GB: NICE 2021 | — |
| uric acid | [Gout](https://id.nlm.nih.gov/mesh/D006073.html) | follow_up, diagnosis | — | EULAR 2016 ◦ | ACR 2020 ◦ | CSE 2019 ◦ | GB: NICE 2022 ◦; GB: BSR 2017; FR: SFR 2020 ◦ | world |
| uric acid | [Hyperuricemia](https://id.nlm.nih.gov/mesh/D033461.html) | diagnosis | — | — | — | CSE 2019 ◦ | — | world, europe, us |
| ALT | [Hepatitis B, Chronic](https://id.nlm.nih.gov/mesh/D019694.html) | follow_up, risk | WHO 2024 ◦ | EASL 2025 ◦ | AASLD 2018 ◦ | CSH/CSID 2022 | GB: NICE 2013 ◦ | — |
| ALT | Chemical and Drug Induced Liver Injury | diagnosis, danger | CIOMS 2020 | EASL 2019, takes it from another | ACG 2021 | CMA 2023 ◦ | — | — |
| ferritin | [Anemia, Iron-Deficiency](https://id.nlm.nih.gov/mesh/D018798.html) | diagnosis, follow_up | WHO 2020 ◦ | ECCO 2015 | AGA 2020 ◦ | CSH 2022 ◦ | GB: BSG 2021 ◦ | — |
| ferritin | [Hemochromatosis](https://id.nlm.nih.gov/mesh/D006432.html) | diagnosis, follow_up | — | EASL 2022 ◦ | ACG 2019 ◦ | — | GB: BSH 2018; FR: HAS 2005 | world, china |
| haemoglobin | [Anemia](https://id.nlm.nih.gov/mesh/D000740.html) | diagnosis, danger, follow_up | WHO 2024 ◦ | ECCO 2015, takes it from another | CDC 1998 | NHC 2013, takes it from another | GB: NICE 2015 | — |
| haemoglobin | [Polycythemia Vera](https://id.nlm.nih.gov/mesh/D011087.html) | diagnosis | WHO/IARC 2022 | — | NCCN 2024, takes it from another | CSH 2022, takes it from another ◦ | — | europe |
| TSH | [Hypothyroidism](https://id.nlm.nih.gov/mesh/D007037.html) | diagnosis, follow_up | — | ETA 2013 ◦ | AACE/ATA 2012 ◦ | CSE 2017 ◦ | GB: NICE 2019 ◦; FR: HAS 2023 | world |
| TSH | [Hyperthyroidism](https://id.nlm.nih.gov/mesh/D006980.html) | diagnosis, follow_up, risk | — | ETA 2015 ◦ | ATA 2016 ◦ | CSE 2022 ◦ | GB: NICE 2019 ◦ | world |
| TSH | [Congenital Hypothyroidism](https://id.nlm.nih.gov/mesh/D003409.html) | diagnosis, danger, follow_up | — | ESPE/Endo-ERN 2021 ◦ | AAP 2023 ◦ | — | — | world, china |
| vitamin D (25-OH) | [Vitamin D Deficiency](https://id.nlm.nih.gov/mesh/D014808.html) | diagnosis, follow_up | — | EFSA 2016 | IOM 2011; ES 2011 | NHC 2020 ◦ | GB: SACN 2016; GB: ROS 2018, takes it from another ◦ | world |
| vitamin D (25-OH) | [Rickets](https://id.nlm.nih.gov/mesh/D012279.html) | risk, diagnosis | Global Consensus 2016 ◦ | ESPGHAN 2013 | — | — | — | us, china |
| calcium | [Hyperparathyroidism, Primary](https://id.nlm.nih.gov/mesh/D049950.html) | diagnosis, follow_up | Fifth International Workshop 2022 | — | AAES 2016 | CSOBMR 2014 ◦ | GB: NICE 2019 ◦ | europe |
| calcium | [Hypercalcemia](https://id.nlm.nih.gov/mesh/D006934.html) | danger, diagnosis | — | — | ES 2023 | — | GB: SfE 2016 ◦ | world, europe, china |
| calcium | [Hypocalcemia](https://id.nlm.nih.gov/mesh/D006996.html) | danger, diagnosis | — | — | — | — | GB: SfE 2016 ◦ | world, europe, us, china |
| potassium | [Hyperkalemia](https://id.nlm.nih.gov/mesh/D006947.html) | diagnosis, danger, follow_up | KDIGO 2020 ◦ | ERC 2021 | AHA 2020 ◦ | CSN 2020 | GB: UKKA 2020 ◦ | — |
| potassium | [Hypokalemia](https://id.nlm.nih.gov/mesh/D007008.html) | diagnosis, danger | — | ERC 2021 | — | — | — | world, us, china |
| sodium | [Hyponatremia](https://id.nlm.nih.gov/mesh/D007010.html) | diagnosis, danger, follow_up | — | ESICM/ESE/ERA-EDTA 2014 ◦ | Expert Panel 2013 ◦ | — | GB: SfE 2016 ◦ | world, china |
| high-sensitivity CRP | [Cardiovascular Diseases](https://id.nlm.nih.gov/mesh/D002318.html) | risk | — | ESC/EAS 2025 ◦ | AHA/CDC 2003 ◦; ACC/AHA 2019 ◦ | CSC 2020 ◦ | — | world |
| homocysteine | [Homocystinuria](https://id.nlm.nih.gov/mesh/D006712.html) | diagnosis, follow_up | — | E-HOD 2017 ◦ | — | — | — | world, us, china |
| homocysteine | [Hyperhomocysteinemia](https://id.nlm.nih.gov/mesh/D020138.html) | diagnosis, risk | — | — | — | Chinese Hypertension Guidelines 2018 | — | world, europe, us |
| PSA | [Prostatic Neoplasms](https://id.nlm.nih.gov/mesh/D011471.html) | risk, follow_up | — | EAU 2024 ◦ | AUA/SUO 2023 ◦; NCCN 2024 ◦ | CSCO 2023 | GB: NICE 2015 ◦; DE: DGU 2021 ◦ | world |
| total testosterone | [Hypogonadism](https://id.nlm.nih.gov/mesh/D007006.html) | diagnosis, follow_up | ISSM 2015 ◦ | EAU 2024 ◦ | ES 2018 ◦; AUA 2018 ◦ | — | GB: BSSM 2017 ◦ | china |
| total testosterone | [Prostatic Neoplasms, Castration-Resistant](https://id.nlm.nih.gov/mesh/D064129.html) | diagnosis, follow_up | — | EAU 2024 ◦ | AUA/SUO 2020 | CSCO 2023 | — | world |
| IGF-1 | [Acromegaly](https://id.nlm.nih.gov/mesh/D000172.html) | diagnosis, follow_up | Acromegaly Consensus Group 2024 ◦ | — | ES 2014 | CPASC 2021 ◦ | — | europe |
| vitamin B12 | [Vitamin B 12 Deficiency](https://id.nlm.nih.gov/mesh/D014806.html) | diagnosis | WHO 2008 ◦ | — | — | — | GB: NICE 2024 ◦; GB: BSH 2014 | europe, us, china |
| platelets | [Purpura, Thrombocytopenic, Idiopathic](https://id.nlm.nih.gov/mesh/D016553.html) | diagnosis, danger, follow_up | ICR 2019 ◦ | — | ASH 2019 ◦ | CSH 2020 ◦ | DE: DGHO 2021 ◦; FR: HAS 2017 | europe |
| platelets | [Thrombocythemia, Essential](https://id.nlm.nih.gov/mesh/D013920.html) | diagnosis, follow_up | WHO/IARC 2022 | ELN 2018, takes it from another ◦ | NCCN 2024, takes it from another | CSH 2016, takes it from another ◦ | — | — |
| platelets | [Pre-Eclampsia](https://id.nlm.nih.gov/mesh/D011225.html) | diagnosis, danger | ISSHP 2021 ◦ | — | ACOG 2020 ◦ | CSOG 2020 | GB: NICE 2019, takes it from another ◦ | europe |
