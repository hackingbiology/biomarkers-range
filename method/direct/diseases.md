From memory, without searching. For each blood test below: which diseases is it officially used for, and which scientific or medical bodies set the value used for a decision on that disease?

TESTS: fasting glucose, HbA1c, LDL cholesterol, apolipoprotein B, lipoprotein(a), triglycerides, creatinine with eGFR, urine albumin/creatinine, uric acid, ALT, ferritin, haemoglobin, TSH, vitamin D (25-OH), calcium, potassium, sodium, high-sensitivity CRP, homocysteine, PSA, total testosterone, IGF-1, vitamin B12, platelets.

For each pair of test and disease:
- "role": "diagnosis" (names the disease), "danger" (asks for action at once), "follow_up" (goal for who has it), "risk" (predicts it)
- "mesh": the exact English heading of the disease in MeSH, without a code
- "bodies": the bodies that publish a value: for the world, Europe, the United States and China, one by one; then up to three national bodies of single European countries that you know. For each: full name, short name, region ("world", "europe", "us", "china", or the country code), the document you remember, year, and "relation": "own value", "adopts the value of X", or "not known".

Do not write any value. Only diseases for which the test is really used in guidelines: at most three for each test. If you do not know a body for a region, leave it out and name the region in "gaps". Say how sure you are: "sure", "probable", "guess".

Answer with one JSON object and nothing else:
{"tests": [{"test": "", "diseases": [{"mesh": "", "role": [""], "bodies": [{"name": "", "short": "", "region": "", "document": "", "year": 0, "relation": "", "sure": ""}], "gaps": [""]}]}]}
