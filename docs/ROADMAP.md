# Roadmap

What is there, what is missing, and what comes first. No dates: the order is what counts. The state below is counted from the data by a program, never written by hand.

**In one line:** every claim of every source is kept; for the first 20 markers a program reads the values in the original documents and, for each exact question, names the values of one source or says why it cannot. Found and checked by a program in the original document. People review the method, not each value.

## Three priorities
The list is in [`measures/priorities.json`](../measures/priorities.json), with the rule. It is our choice, not a ranking taken from a study, and it says what we work on first, not how important a test is for one person. Do you disagree? [Open an issue](https://github.com/hackingbiology/biomarkers-range/issues).

| Priority | Which measures | When one is complete |
|---|---|---|
| **1. Health and length of life** | used to name, grade or prevent the conditions that take the most healthy years, or that describe fitness and sleep as a whole; easy to measure; something can be done | for the world, Europe, the United States and China: an answer read in the original document, or a written "not found"; by sex and age where they differ; the mild steps before a disease; optimal values, each with a name and what it rests on; every value read a second time |
| **2. The full picture** | explain a result of priority 1, find a lack or an excess, follow hormones, bone and muscle, or check the safety of medicines and supplements | an answer from at least two of the four regions; limits that medicines and supplements change; optimal values when somebody states one |
| **3. Everything else** | specialised, rarely measured, without an agreed method, or not comparable between providers | at least one value found again by a program in its source, and its limits stated |

## State
A "question" is one marker, one kind of value (reference interval, decision limit, goal of a guideline, critical limit), one region and one sex. An "answer" names the values of one source; an "answer with a condition" does the same and says what the document leaves unsaid; "sources disagree" shows both and chooses none. A flag of the laboratory, one sign of a syndrome and a limit for referral to a specialist are shown beside the answer and are never the answer. The detail of every question, and which rule stops each stored value, is on the [dashboards](../dash/index.html).

<!-- state: written by scripts/roadmap.py -->
### The first set: 20 markers in four regions

16 of 20 markers have an answer in at least one region. Of 80 pairs of marker and region: 13 with an answer, 15 with an answer that has a condition, 1 where sources disagree, 51 with nothing yet. 252 of 1679 stored values were found again by a program in the original document; 204 of those were read a second time by an independent AI. The method (rules 2.9-draft) is not signed by a person yet.

An answer is found and checked by a program in the original document. People review the method, not each value.

| Marker | World | Europe | United States | China |
|---|---|---|---|---|
| Albumin | nothing yet: no source speaks for this region | **answer**: reference interval | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| Alanine aminotransferase | nothing yet: no source speaks for this region | **answer with a condition**: decision limit; **answer**: reference interval | nothing yet: original not read yet | nothing yet: no source speaks for this region |
| Apolipoprotein B | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| Estimated glomerular filtration rate | **answer**: decision limit | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| Fasting glucose | **answer with a condition**: decision limit (the document does not say: for which sex, for which ages) | **answer**: reference interval | **answer with a condition**: decision limit (the document does not say: for which sex, for which ages) | nothing yet: only local values |
| Fasting insulin | nothing yet: no value stored | nothing yet: no value stored | nothing yet: no value stored | nothing yet: no value stored |
| Ferritin | **answer**: decision limit | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| Gamma-glutamyl transferase | nothing yet: no source speaks for this region | **answer**: reference interval | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| Glycated hemoglobin | **answer with a condition**: decision limit (the document does not say: for which ages) | **answer**: goal of a guideline | **answer with a condition**: decision limit; **answer**: goal of a guideline | **answer with a condition**: reference interval (the document does not say: for which sex, for which ages) |
| HDL cholesterol | nothing yet: no source speaks for this region | **answer with a condition**: reference interval (the document does not say: to which reference method the measurements are traceable) | nothing yet: no source speaks for this region | **answer with a condition**: decision limit (the document does not say: for which ages) |
| Hemoglobin | **answer**: decision limit | **answer with a condition**: reference interval (the document does not say: to which reference method the measurements are traceable) | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| High-sensitivity C-reactive protein | nothing yet: no source speaks for this region | nothing yet: age not reported | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| LDL cholesterol | nothing yet: no source speaks for this region | **answer with a condition**: reference interval (the document does not say: to which reference method the measurements are traceable) | nothing yet: a later version exists | **answer with a condition**: decision limit, goal of a guideline (the document does not say: for which ages) |
| Lipoprotein(a) and Lipoprotein(a), molar concentration | nothing yet: no source speaks for this region | **answer with a condition**: decision limit; **sources disagree**: decision limit (the document does not say: for which sex, for which ages) | **answer with a condition**: decision limit (the document does not say: whether the limit itself is inside) | **answer with a condition**: decision limit (the document does not say: for which ages) |
| Red cell distribution width | nothing yet: no value stored | nothing yet: no value stored | nothing yet: no value stored | nothing yet: no value stored |
| Triglycerides | nothing yet: no source speaks for this region | **answer with a condition**: critical limit, decision limit; **answer**: reference interval | nothing yet: no source speaks for this region | **answer with a condition**: decision limit (the document does not say: for which ages) |
| Thyroid-stimulating hormone | nothing yet: no source speaks for this region | **answer with a condition**: reference interval, goal of a guideline (the document does not say: for which sex, whether the limit itself is inside, to which reference method the measurements are traceable) | nothing yet: no source speaks for this region | **answer**: reference interval |
| Urine albumin-to-creatinine ratio | **answer**: decision limit | nothing yet: no source speaks for this region | **sources disagree**: decision limit | nothing yet: no source speaks for this region |
| 25-hydroxyvitamin D | nothing yet: no source speaks for this region | **answer**: decision limit | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |
| White blood cells | nothing yet: no source speaks for this region | **answer with a condition**: reference interval (the document does not say: to which reference method the measurements are traceable) | nothing yet: no source speaks for this region | nothing yet: no source speaks for this region |

### The three priorities

| Priority | Measures | In the first set | With a stored value | With a value found again by a program |
|---|---|---|---|---|
| **1** | 25 | 13 | 25 | 15 |
| **2** | 50 | 7 | 47 | 6 |
| **3** | 149 | 1 | 141 | 2 |

### Priority 1, one by one

| Measure | First set | Stored values | Found again by a program | Regions with an answer |
|---|---|---|---|---|
| **Heart and vessels** | | | | |
| Systolic blood pressure | – | 2 | 0 | not asked yet |
| Diastolic blood pressure | – | 2 | 0 | not asked yet |
| Apolipoprotein B | yes | 17 | 3 | none yet |
| LDL cholesterol | yes | 41 | 25 | Europe, China |
| Lipoprotein(a) | yes | 19 | 12 | Europe, United States, China |
| Total cholesterol | – | 22 | 4 | not asked yet |
| HDL cholesterol | yes | 40 | 13 | Europe, China |
| Triglycerides | yes | 38 | 17 | Europe, China |
| Resting heart rate | – | 1 | 0 | not asked yet |
| **Sugar** | | | | |
| Glycated hemoglobin | yes | 42 | 16 | World, Europe, United States, China |
| Fasting glucose | yes | 46 | 32 | World, Europe, United States |
| **Kidney** | | | | |
| Estimated glomerular filtration rate | yes | 10 | 6 | World |
| Creatinine | – | 22 | 6 | not asked yet |
| Cystatin C | – | 1 | 0 | not asked yet |
| Urine albumin-to-creatinine ratio | yes | 11 | 8 | World |
| **Liver** | | | | |
| Alanine aminotransferase | yes | 39 | 6 | Europe |
| **Inflammation, blood, thyroid, salts** | | | | |
| High-sensitivity C-reactive protein | yes | 16 | 1 | none yet |
| Hemoglobin | yes | 67 | 42 | World, Europe |
| Thyroid-stimulating hormone | yes | 28 | 16 | Europe, China |
| Potassium | – | 15 | 0 | not asked yet |
| **Body, fitness, sleep** | | | | |
| Waist circumference | – | 8 | 0 | not asked yet |
| Body mass index | – | 2 | 0 | not asked yet |
| VO2max | – | 16 | 0 | not asked yet |
| Handgrip strength | – | 34 | 0 | not asked yet |
| Total sleep time | – | 1 | 0 | not asked yet |

### Priority 2, one by one

| Measure | First set | Stored values | Found again by a program | Regions with an answer |
|---|---|---|---|---|
| **Heart and vessels** | | | | |
| N-terminal pro-B-type natriuretic peptide | – | 1 | 0 | not asked yet |
| Homocysteine | – | 1 | 0 | not asked yet |
| Omega-3 Index | – | 1 | 0 | not asked yet |
| Coronary artery calcium score | – | 1 | 0 | not asked yet |
| Pulse wave velocity (carotid-femoral) | – | 1 | 0 | not asked yet |
| **Sugar** | | | | |
| Fasting insulin | yes | 13 | 0 | none yet |
| **Kidney** | | | | |
| Blood urea nitrogen | – | 15 | 0 | not asked yet |
| Uric acid | – | 17 | 0 | not asked yet |
| **Liver** | | | | |
| Aspartate aminotransferase | – | 15 | 0 | not asked yet |
| Gamma-glutamyl transferase | yes | 36 | 4 | Europe |
| Alkaline phosphatase | – | 15 | 0 | not asked yet |
| Total bilirubin | – | 15 | 0 | not asked yet |
| Albumin | yes | 14 | 3 | Europe |
| **Blood count and iron** | | | | |
| Hematocrit | – | 21 | 3 | not asked yet |
| Red blood cells | – | 2 | 0 | not asked yet |
| Mean corpuscular volume | – | 15 | 0 | not asked yet |
| Red cell distribution width | yes | 2 | 0 | none yet |
| White blood cells | yes | 7 | 1 | Europe |
| Neutrophils | – | 1 | 0 | not asked yet |
| Lymphocytes | – | 1 | 0 | not asked yet |
| Platelets | – | 1 | 0 | not asked yet |
| Ferritin | yes | 63 | 25 | World |
| Serum iron | – | 15 | 0 | not asked yet |
| Total iron-binding capacity | – | 13 | 0 | not asked yet |
| **Vitamins and minerals** | | | | |
| 25-hydroxyvitamin D | yes | 20 | 1 | Europe |
| Vitamin B12 | – | 11 | 0 | not asked yet |
| Serum folate | – | 1 | 0 | not asked yet |
| Sodium | – | 15 | 0 | not asked yet |
| Calcium | – | 1 | 0 | not asked yet |
| Magnesium | – | 1 | 0 | not asked yet |
| Zinc | – | 12 | 0 | not asked yet |
| Phosphorus | – | 15 | 0 | not asked yet |
| Parathyroid hormone | – | 1 | 0 | not asked yet |
| **Hormones and prostate** | | | | |
| Free thyroxine | – | 4 | 0 | not asked yet |
| Free triiodothyronine | – | 4 | 0 | not asked yet |
| Total testosterone | – | 22 | 0 | not asked yet |
| Free testosterone | – | 2 | 0 | not asked yet |
| Sex hormone-binding globulin | – | 14 | 0 | not asked yet |
| Estradiol | – | 2 | 0 | not asked yet |
| Insulin-like growth factor 1 | – | 1 | 0 | not asked yet |
| DHEA sulfate | – | 25 | 0 | not asked yet |
| Cortisol | – | 1 | 0 | not asked yet |
| Total prostate-specific antigen | – | 4 | 0 | not asked yet |
| **Muscle, bone, body** | | | | |
| Creatine kinase | – | 2 | 0 | not asked yet |
| Body weight | – | 0 | 0 | not asked yet |
| Body fat percentage (DXA) | – | 4 | 0 | not asked yet |
| Visceral adipose tissue area | – | 1 | 0 | not asked yet |
| Appendicular lean mass index (DEXA) | – | 0 | 0 | not asked yet |
| Bone mineral density (T-score) | – | 1 | 0 | not asked yet |
| Gait speed | – | 0 | 0 | not asked yet |

### Priority 3, 149 measures

With a value found again by a program: C-reactive protein, Lipoprotein(a), molar concentration.

All of them: Adiponectin, Aldosterone, Alkaline Phosphatase (ALP), Alpha-linolenic acid (RBC), Aluminum (serum), Amylase, Apolipoprotein A1, Arachidonic acid (RBC), Arsenic (whole blood), Aspartate Aminotransferase (AST), Asymmetric dimethylarginine, Basophils, Bicarbonate (Total CO2), Bioavailable testosterone, C-peptide, C-reactive protein, C-Reactive Protein, Calcitonin, Calcium, Corrected for Albumin, Calcium, Total (Serum), Cancer antigen 125, Carbon dioxide (bicarbonate), Ceruloplasmin, Chloride, Chloride, Serum, Clinical PhenoAge (nine blood tests and age), Coenzyme Q10, Complement component 3, Complement component 4, Copper, Cortisol, AM (Morning), Creatine Kinase Total, Creatinine, Serum, D-dimer, Dehydroepiandrosterone, Dihomo-gamma-linolenic acid (RBC), Dihydrotestosterone, Direct bilirubin, DNAm PhenoAge (DNA methylation), Docosahexaenoic acid (RBC), Docosapentaenoic acid (RBC), DunedinPACE (pace of aging, DNA methylation), Eicosapentaenoic acid (RBC), Eosinophils, Erythrocyte sedimentation rate, Estrone, Fat-free mass index, Fibrinogen, Folate (Serum), Follicle-stimulating hormone, Free PSA, Free Thyroxine, Free-to-total PSA ratio, Fructosamine, Galectin-3, Gamma-linolenic acid (RBC), Globulin, Glucose (continuous monitoring), GlycA, Glycan age (IgG glycosylation), GrimAge (DNA methylation), Growth differentiation factor 15, Hematocrit, High-sensitivity cardiac troponin T, Holotranscobalamin (active vitamin B12), Immunoglobulin A, Immunoglobulin G, Immunoglobulin M, Insulin-like growth factor-binding protein 3, Interleukin-6, Iodine, Lactate dehydrogenase, Lactate Dehydrogenase (LDH), LDL particle number, Lead (whole blood), Leptin, Linoleic acid (RBC), Lipase, Lipase, Lipoprotein(a), molar concentration, Lipoprotein-associated phospholipase A2, Luteinizing hormone, Lymphocytes (Absolute), Magnesium, Serum, Matrix metalloproteinase-9, Mean corpuscular hemoglobin, Mean corpuscular hemoglobin concentration, Mean Corpuscular Volume, Mean platelet volume, Mercury (whole blood), Methylmalonic acid, Monocytes, Myeloperoxidase, Neutrophils (Absolute), Nickel (blood), Oleic acid (RBC), Omega-6 to omega-3 ratio, OMICmAge (DNA methylation), Oxidized LDL, Palmitic acid (RBC), Phosphorus/Phosphate, Serum, Platelet Count, Potassium, Serum, Progesterone, Prolactin, Prolactin, Prostate-Specific Antigen, Total (PSA), Red Blood Cell Count, Red blood cell folate, Red blood cell magnesium, Reverse triiodothyronine, Rheumatoid factor, Salivary cortisol (late night), Salivary cortisol (morning), Selenium, Serum Iron, Sex Hormone Binding Globulin, Sleep efficiency, Sleep regularity index, Small dense LDL cholesterol, Sodium, Serum, Soluble alpha-klotho, Soluble urokinase plasminogen activator receptor, Telomere length, Testosterone, Total, Thyroglobulin antibodies, Thyroid peroxidase antibodies, Total Bilirubin, Total Cholesterol, Total Iron Binding Capacity, Total protein, Total Protein, Serum, Transferrin, Transferrin, Transferrin Saturation, Trimethylamine N-oxide, TSH receptor antibodies, Tumor necrosis factor alpha, Urea (Serum), Uric Acid, Serum, Visceral adipose tissue mass (DXA), Vitamin A (retinol), Vitamin B1, Vitamin B12 (Cobalamin), Vitamin B6, Vitamin K2 (MK-7), VLDL cholesterol, Waist-to-height ratio, Waist-to-hip ratio.
<!-- end of state -->

## What has to be done, in this order

### 1. The first set: 20 markers in four regions
- [x] Every row of the first catalog and of LifeFrom kept as a stored value, none lost
- [x] A program that reads a number at its place in a document, and proves it again ([adding a source](adding-a-source.md))
- [x] Rules that a program applies, with a version; answers, answers with a condition, answers by situation, conflicts; each with its reasons
- [x] Dashboards of the present state; a file that biohack.it can load, with its contract
- [ ] For each marker and region still without an answer: the official document read in the original, or a written "not found". The table above says which, and the main reason
- [ ] The guidelines that our program could not reach, or did not try in their journal (ESC/EAS on blood fats, ESC on diabetes and on heart failure, EFSA 2016 on vitamin D, the NLA statement, the ACG guideline), by another way; until then their summaries say that they are summaries
- [ ] The original of each imported row that could answer a question, fetched and read: until then it is shown and answers nothing
- [ ] Which documents are in force: many are stored as "not known", and their answers say so
- [x] A first second reading, by an independent AI, of the values read in the original: the numbers, units and signs were right; the conditions printed around them were missing
- [ ] For every value: what the document uses the limit for, and the conditions printed around it (the notes of the table, the sentences before and after, the document's own warnings), read again at their place
- [ ] A second reading of each new revision: a remark stops the value until the document is read again; a revision not yet read a second time says so on its line
- [ ] One named person reads the method and signs one version of it
- [ ] biohack.it loads the file: the changes needed there are in the [contract](../export/biohackit/README.md)

### 2. The rest of priority 1
- [ ] The four blood tests that are not in the first set: total cholesterol, creatinine, cystatin C, potassium
- [ ] The eight measures that are not blood tests: the two blood pressures, resting heart rate, waist, body mass index, VO2max, grip strength, sleep time. For these a decision limit of a guideline is mostly the right kind, not a reference interval
- [ ] The mild steps before a disease for every test that has them; done for glucose, HbA1c, blood fats and kidney ([#10](https://github.com/hackingbiology/biomarkers-range/issues/10))

### 3. Optimal values
- [ ] What scientists, doctors and well-known voices say, person by person, with their exact words and what they sell ([#7](https://github.com/hackingbiology/biomarkers-range/issues/7)). They are shown by name; no choice is made among them
- [ ] The band that studies link to the lowest risk, with the study ([#7](https://github.com/hackingbiology/biomarkers-range/issues/7))
- [x] First version: what 159 services that sell or explain blood tests show, and whether they say where their values come from, in [`market/`](../market/README.md) ([#12](https://github.com/hackingbiology/biomarkers-range/issues/12))
- [ ] The same for the services that did not let our program read them, read by a person ([#12](https://github.com/hackingbiology/biomarkers-range/issues/12))

### 4. Priority 2
- [ ] The same work, measure by measure
- [ ] What medicines, hormones and supplements change in a result

### 5. Make it easy to use
- [ ] The pages of the first catalog written from the database; then the old `rows/` and `sources/` go
- [ ] European Union: the numbers of France, Belgium, the Netherlands and Ireland ([#5](https://github.com/hackingbiology/biomarkers-range/issues/5))
- [ ] Export to FHIR `ObservationDefinition`, and an MCP server so that any assistant can ask

### 6. Priority 3
- [ ] At least one value with its source for each. Clocks of age are compared only within the same test of the same provider

### Later
- [ ] Sources of other countries (Canada, Australia and New Zealand, Brazil, Israel, Kenya): stored and shown as evidence of their country; they do not answer one of the four regions
- [ ] A test of the published methods on data of real people; until then no method settles a difference between sources
- [ ] What differs between the United States, Europe and China, and by population, and why ([#3](https://github.com/hackingbiology/biomarkers-range/issues/3))

## Always
- [ ] Sources and imported projects checked again every week; the [inventory](../inventory/README.md) kept up to date ([#1](https://github.com/hackingbiology/biomarkers-range/issues/1), [#4](https://github.com/hackingbiology/biomarkers-range/issues/4))
- [ ] Errors and useful rows given back to the projects we build on

What has already been done is told in the [dev log](https://biohack.it/log/).
