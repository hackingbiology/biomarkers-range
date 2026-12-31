# One question for each test, disease and place

The general questions (`../search`, `../direct`) find where to look. These find the value. A program fills one template from our tables:

| Field | From |
|---|---|
| Test and disease, with its MeSH code | `knowledge/diseases.json` |
| Place: world, Europe, United States, China, then each country of the EU and EEA | `method/search/countries.json` |
| Languages | the same |
| Leads: bodies remembered by an AI | `knowledge/diseases.json` |

```
python3 method/specific/specific.py list                                  every combination, and which are done
python3 method/specific/specific.py prompt "HbA1c" "Diabetes Mellitus" IT      the question, for any AI
python3 method/specific/specific.py ask web "HbA1c" "Diabetes Mellitus" IT     ask Claude, with the web (or: memory)
python3 method/specific/specific.py save web "Gemini 4" "HbA1c" "Diabetes Mellitus" IT < answer.txt
python3 method/specific/specific.py check                                 numbers in their quotation, quotation in its page
```

**Order:** world, Europe, United States, China, then single countries. **Two passes:** `memory` costs little and gives names and words to search; `web` gives rows with their quotation. A row enters the catalog only after `check` and a second reading.

Every answer is stored with the whole question, its fingerprint, the AI, the day and the cost. AI for Longevity Biomarkers ([design](../../docs/ai4l-biomarkers.md)) uses these same questions in its search step.
