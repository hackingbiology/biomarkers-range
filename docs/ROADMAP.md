# Roadmap

What is there, what is missing, and what comes first. No dates: the order is what counts. The state below is counted from the data by a program, never written by hand.

**In one line:** much is collected, nothing is confirmed yet. Programs found the quotations again in their sources; no person with medical training has read the values.

## Three priorities
The list is in [`measures/priorities.json`](../measures/priorities.json), with the rule. It is our choice, not a ranking taken from a study, and it says what we work on first, not how important a test is for one person. Do you disagree? [Open an issue](https://github.com/hackingbiology/biomarkers-range/issues).

| Priority | Which measures | When one is complete |
|---|---|---|
| **1. Health and length of life** | used to name, grade or prevent the conditions that take the most healthy years, or that describe fitness and sleep as a whole; easy to measure; something can be done | official values for the world, Europe, the United States and China, or a written "not found"; by sex and age where they differ; the mild steps before a disease; optimal values, each with a name and what it rests on; every link to a disease read in a document; the review passes the audit; a person has read it |
| **2. The full picture** | explain a result of priority 1, find a lack or an excess, follow hormones, bone and muscle, or check the safety of medicines and supplements | a review that passes the audit; official values from at least two of the four regions; limits that medicines and supplements change; optimal values when somebody states one |
| **3. Everything else** | specialised, rarely measured, without an agreed method, or not comparable between providers | at least one value with its source and quotation, and its limits stated |

## State
"Catalog" counts imported rows too. "Review" is a search on one test written by an AI, checked by a program and audited by another AI. "Official" is a law, a standard, or a guideline of a medical society.

<!-- state: written by scripts/roadmap.py -->
| Priority | Measures | With a value in the catalog | With a review | Official values for all four regions | With an optimal value | Review passed the audit |
|---|---|---|---|---|---|---|
| **1** | 25 | 25 | 16 | 8 | 16 | 0 |
| **2** | 50 | 47 | 11 | 4 | 11 | 0 |
| **3** | 110 | 102 | 0 | 0 | 0 | 0 |

### Priority 1, one by one

| Measure | Catalog | Review | Official values: still missing | Optimal | Links to diseases read | Audit |
|---|---|---|---|---|---|---|
| **Heart and vessels** | | | | | | |
| Systolic blood pressure | yes | – | not searched yet | – | – | – |
| Diastolic blood pressure | yes | – | not searched yet | – | – | – |
| Apolipoprotein B | yes | yes | World | yes | 3 of 4 | open remarks |
| LDL cholesterol | yes | yes | World | yes | 7 of 9 | open remarks |
| Lipoprotein(a) | yes | yes | World | yes | 6 of 6 | open remarks |
| Total cholesterol | yes | yes | none | yes | – | open remarks |
| HDL cholesterol | yes | yes | none | yes | – | open remarks |
| Triglycerides | yes | yes | none | yes | 8 of 8 | open remarks |
| Resting heart rate | yes | – | not searched yet | – | – | – |
| **Sugar** | | | | | | |
| Glycated hemoglobin | yes | yes | Europe | yes | 10 of 13 | open remarks |
| Fasting glucose | yes | yes | none | yes | 11 of 15 | open remarks |
| **Kidney** | | | | | | |
| Estimated glomerular filtration rate | yes | yes | Europe | yes | 4 of 10 | open remarks |
| Creatinine | yes | yes | none | yes | – | open remarks |
| Cystatin C | yes | – | not searched yet | – | – | – |
| Urine albumin-to-creatinine ratio | yes | yes | none | yes | 5 of 9 | open remarks |
| **Liver** | | | | | | |
| Alanine aminotransferase | yes | yes | World | yes | 5 of 9 | open remarks |
| **Inflammation, blood, thyroid, salts** | | | | | | |
| High-sensitivity C-reactive protein | yes | yes | World | yes | 4 of 4 | open remarks |
| Hemoglobin | yes | yes | none | yes | 2 of 8 | open remarks |
| Thyroid-stimulating hormone | yes | yes | World | yes | 10 of 11 | open remarks |
| Potassium | yes | yes | none | yes | 3 of 6 | open remarks |
| **Body, fitness, sleep** | | | | | | |
| Waist circumference | yes | – | not searched yet | – | – | – |
| Body mass index | yes | – | not searched yet | – | – | – |
| VO2max | yes | – | not searched yet | – | – | – |
| Handgrip strength | yes | – | not searched yet | – | – | – |
| Total sleep time | yes | – | not searched yet | – | – | – |

### Priority 2, one by one

| Measure | Catalog | Review | Official values: still missing | Optimal | Links to diseases read | Audit |
|---|---|---|---|---|---|---|
| **Heart and vessels** | | | | | | |
| N-terminal pro-B-type natriuretic peptide | yes | – | not searched yet | – | – | – |
| Homocysteine | yes | yes | World | yes | 1 of 2 | open remarks |
| Omega-3 Index | yes | – | not searched yet | – | – | – |
| Coronary artery calcium score | yes | – | not searched yet | – | – | – |
| Pulse wave velocity (carotid-femoral) | yes | – | not searched yet | – | – | – |
| **Sugar** | | | | | | |
| Fasting insulin | yes | – | not searched yet | – | – | – |
| **Kidney** | | | | | | |
| Blood urea nitrogen | yes | – | not searched yet | – | – | – |
| Uric acid | yes | yes | none | yes | 6 of 7 | open remarks |
| **Liver** | | | | | | |
| Aspartate aminotransferase | yes | – | not searched yet | – | – | – |
| Gamma-glutamyl transferase | yes | – | not searched yet | – | – | – |
| Alkaline phosphatase | yes | – | not searched yet | – | – | – |
| Total bilirubin | yes | – | not searched yet | – | – | – |
| Albumin | yes | – | not searched yet | – | – | – |
| **Blood count and iron** | | | | | | |
| Hematocrit | yes | – | not searched yet | – | – | – |
| Red blood cells | yes | – | not searched yet | – | – | – |
| Mean corpuscular volume | yes | – | not searched yet | – | – | – |
| Red cell distribution width | yes | – | not searched yet | – | – | – |
| White blood cells | yes | – | not searched yet | – | – | – |
| Neutrophils | yes | – | not searched yet | – | – | – |
| Lymphocytes | yes | – | not searched yet | – | – | – |
| Platelets | yes | yes | Europe | yes | 9 of 13 | open remarks |
| Ferritin | yes | yes | none | yes | 6 of 9 | open remarks |
| Serum iron | yes | – | not searched yet | – | – | – |
| Total iron-binding capacity | yes | – | not searched yet | – | – | – |
| **Vitamins and minerals** | | | | | | |
| 25-hydroxyvitamin D | yes | yes | none | yes | 3 of 8 | open remarks |
| Vitamin B12 | yes | yes | Europe, US, China | yes | 2 of 3 | open remarks |
| Serum folate | yes | – | not searched yet | – | – | – |
| Sodium | yes | yes | World, US | yes | 3 of 3 | open remarks |
| Calcium | yes | yes | World, Europe, US | yes | 4 of 7 | open remarks |
| Magnesium | yes | – | not searched yet | – | – | – |
| Zinc | yes | – | not searched yet | – | – | – |
| Phosphorus | yes | – | not searched yet | – | – | – |
| Parathyroid hormone | yes | – | not searched yet | – | – | – |
| **Hormones and prostate** | | | | | | |
| Free thyroxine | yes | – | not searched yet | – | – | – |
| Free triiodothyronine | yes | – | not searched yet | – | – | – |
| Total testosterone | yes | yes | none | yes | 6 of 8 | open remarks |
| Free testosterone | yes | – | not searched yet | – | – | – |
| Sex hormone-binding globulin | yes | – | not searched yet | – | – | – |
| Estradiol | yes | – | not searched yet | – | – | – |
| Insulin-like growth factor 1 | yes | yes | China | yes | 2 of 3 | open remarks |
| DHEA sulfate | yes | – | not searched yet | – | – | – |
| Cortisol | yes | – | not searched yet | – | – | – |
| Total prostate-specific antigen | yes | yes | World | yes | 5 of 6 | open remarks |
| **Muscle, bone, body** | | | | | | |
| Creatine kinase | yes | – | not searched yet | – | – | – |
| Body weight | – | – | not searched yet | – | – | – |
| Body fat percentage (DXA) | yes | – | not searched yet | – | – | – |
| Visceral adipose tissue area | yes | – | not searched yet | – | – | – |
| Appendicular lean mass index (DEXA) | – | – | not searched yet | – | – | – |
| Bone mineral density (T-score) | yes | – | not searched yet | – | – | – |
| Gait speed | – | – | not searched yet | – | – | – |

### Priority 3, 110 measures

Adiponectin, Aldosterone, Alpha-linolenic acid (RBC), Aluminum (serum), Apolipoprotein A1, Arachidonic acid (RBC), Arsenic (whole blood), Asymmetric dimethylarginine, Basophils, Bioavailable testosterone, C-peptide, C-reactive protein, Calcitonin, Cancer antigen 125, Carbon dioxide (bicarbonate), Ceruloplasmin, Chloride, Clinical PhenoAge (nine blood tests and age), Coenzyme Q10, Complement component 3, Complement component 4, Copper, D-dimer, DNAm PhenoAge (DNA methylation), Dehydroepiandrosterone, Dihomo-gamma-linolenic acid (RBC), Dihydrotestosterone, Direct bilirubin, Docosahexaenoic acid (RBC), Docosapentaenoic acid (RBC), DunedinPACE (pace of aging, DNA methylation), Eicosapentaenoic acid (RBC), Eosinophils, Erythrocyte sedimentation rate, Estrone, Fat-free mass index, Fibrinogen, Follicle-stimulating hormone, Free PSA, Free-to-total PSA ratio, Fructosamine, Galectin-3, Gamma-linolenic acid (RBC), Globulin, Glucose (continuous monitoring), GlycA, Glycan age (IgG glycosylation), GrimAge (DNA methylation), Growth differentiation factor 15, High-sensitivity cardiac troponin T, Holotranscobalamin (active vitamin B12), Immunoglobulin A, Immunoglobulin G, Immunoglobulin M, Insulin-like growth factor-binding protein 3, Interleukin-6, Iodine, LDL particle number, Lactate dehydrogenase, Lead (whole blood), Leptin, Linoleic acid (RBC), Lipase, Lipoprotein(a), molar concentration, Lipoprotein-associated phospholipase A2, Luteinizing hormone, Matrix metalloproteinase-9, Mean corpuscular hemoglobin, Mean corpuscular hemoglobin concentration, Mean platelet volume, Mercury (whole blood), Methylmalonic acid, Monocytes, Myeloperoxidase, Nickel (blood), OMICmAge (DNA methylation), Oleic acid (RBC), Omega-6 to omega-3 ratio, Oxidized LDL, Palmitic acid (RBC), Progesterone, Prolactin, Red blood cell folate, Red blood cell magnesium, Reverse triiodothyronine, Rheumatoid factor, Salivary cortisol (late night), Salivary cortisol (morning), Selenium, Sleep efficiency, Sleep regularity index, Small dense LDL cholesterol, Soluble alpha-klotho, Soluble urokinase plasminogen activator receptor, TSH receptor antibodies, Telomere length, Thyroglobulin antibodies, Thyroid peroxidase antibodies, Total protein, Transferrin, Trimethylamine N-oxide, Tumor necrosis factor alpha, VLDL cholesterol, Visceral adipose tissue mass (DXA), Vitamin A (retinol), Vitamin B1, Vitamin B6, Vitamin K2 (MK-7), Waist-to-height ratio, Waist-to-hip ratio.
<!-- end of state -->

## What has to be done, in this order

### 1. Make priority 1 solid
- [ ] Correct the open remarks of the reviews already written, until they pass the audit ([#8](https://github.com/hackingbiology/biomarkers-range/issues/8))
- [ ] Reviews of the measures of priority 1 that have none: see the table ([#8](https://github.com/hackingbiology/biomarkers-range/issues/8))
- [ ] Each missing region: an official value, or a written "not found" ([#8](https://github.com/hackingbiology/biomarkers-range/issues/8))
- [ ] The links between test, disease and body that are not proved yet ([#9](https://github.com/hackingbiology/biomarkers-range/issues/9))
- [ ] The mild steps before a disease for every test that has them; done for glucose, HbA1c, blood fats and kidney ([#10](https://github.com/hackingbiology/biomarkers-range/issues/10))
- [ ] Old guidelines among the imported rows replaced with those in force

### 2. Check it with other eyes
- [ ] The same questions to other AIs, medical and Chinese ones included, and a comparison made by a program ([#8](https://github.com/hackingbiology/biomarkers-range/issues/8))
- [ ] Our rules compared with those of IFCC, EFLM, CLSI, GRADE, AGREE II, PRISMA and FAIR
- [ ] Reading by a person with medical training. The work does not wait for it, but nothing is called confirmed without it

### 3. Optimal values
- [ ] What scientists, doctors and well-known voices say, person by person, with their exact words and what they sell ([#7](https://github.com/hackingbiology/biomarkers-range/issues/7))
- [ ] The value that studies link to the lowest risk, with the type of study ([#7](https://github.com/hackingbiology/biomarkers-range/issues/7))

- [x] First version: what 159 services that sell or explain blood tests show, and whether they say where their values come from, in [`market/`](../market/README.md) ([#12](https://github.com/hackingbiology/biomarkers-range/issues/12))
- [ ] The same for the services that did not let our program read them, among them some of the best known, read by a person ([#12](https://github.com/hackingbiology/biomarkers-range/issues/12))

### 4. Priority 2
- [ ] The reviews that are missing, with the same method
- [ ] What medicines, hormones and supplements change in a result

### 5. Make it easy to use
- [ ] In the big table: filter by priority, when two values count as equal, the largest differences, the catalog and the European values beside those of the reviews ([#2](https://github.com/hackingbiology/biomarkers-range/issues/2))
- [ ] European Union: the numbers of France, Belgium, the Netherlands and Ireland ([#5](https://github.com/hackingbiology/biomarkers-range/issues/5))
- [ ] The values used inside [biohack.it](https://biohack.it)
- [ ] Export to FHIR `ObservationDefinition`, and an MCP server so that any assistant can ask

### 6. Priority 3
- [ ] At least one value with its source for each. Clocks of age are compared only within the same test of the same provider

### Last
- [ ] What differs between the United States, Europe and China, and by population, and why ([#3](https://github.com/hackingbiology/biomarkers-range/issues/3))

## Always
- [ ] Sources and imported projects checked again every week; the [inventory](../inventory/README.md) kept up to date ([#1](https://github.com/hackingbiology/biomarkers-range/issues/1), [#4](https://github.com/hackingbiology/biomarkers-range/issues/4))
- [ ] Errors and useful rows given back to the projects we build on

What has already been done is told in the [dev log](https://biohack.it/log/).
