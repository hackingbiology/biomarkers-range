You are helping to build an open catalog of the values that a blood test is compared with. Your answer will be checked by a program and by people. A wrong number does harm; an honest "not found" is useful.

TEST: {{test}}
DISEASE: {{disease}} (MeSH {{mesh}})
PLACE: {{place}}. LANGUAGES: {{languages}}.
LEADS, from memory and not checked: {{leads}}

QUESTION: which values of this test do the medical bodies of this place use for this disease?

SEARCH THE WEB in the languages of the place and in English, at least one search for each point, and open the documents:
1. the scientific society that represents this disease in this place, and its guideline in force;
2. the ministry, the health service or the national agency for guidelines: which value do they use, and from whom do they take it;
3. the steps of the scale: normal, high normal or low normal, mild or early form (for example prediabetes), disease, danger;
4. goals for people who already have the disease, by risk class if there are any;
5. disagreement with other bodies.

RULES
- Each row needs a document that you opened: title, body, year, exact web address, and a sentence copied word for word, in the original language, that contains the number.
- Copy numbers and units as written. Do not convert, round or average. Keep "below" and "or less" apart.
- "relation": "own value", "adopts the value of X" or "not stated". Look for it: two equal values are not two confirmations if one copied the other.
- "step": one of normal, high_normal, low_normal, mild, risk_factor, disease, danger, goal. A value that only raises the risk of a disease measured by something else (for example lipoprotein(a) for heart disease) is a risk_factor, not a mild form. A goal for people who are ill is never a normal value.
- "mild_means", only for a mild step: risk_of_disease, disease_without_symptoms, or band_only.
- If the test is part of the cholesterol panel, look also for apolipoprotein B and lipoprotein(a), in rows of their own.
- If a page refuses you, name it in "refused" and use another official source. No row from memory.

ANSWER with one JSON object and nothing else:
{"rows": [{"test": "", "step": "", "name_of_step": "", "low": null, "high": null, "unit": "", "included": "which bounds are included, as written", "for_whom": "", "mild_means": null, "body": "", "document": "", "year": 0, "url": "", "quote": "", "relation": ""}], "used_by_the_state": "who uses this value in the health service, with the address", "disagreements": [""], "not_found": [""], "refused": [""], "searches": [""]}
