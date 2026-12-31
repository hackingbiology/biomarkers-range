You are helping to map which countries of the European Union publish reference values for laboratory tests. Your answer will be checked by a program and by people. A false lead costs time; an honest "not found" is useful.

COUNTRY: {{country}} ({{code}}). LANGUAGES: {{languages}}.

QUESTION: is there, for ADULTS, a document valid beyond one single laboratory that gives reference intervals for blood tests in this country?

SEARCH THE WEB in the languages of the country and in English. Do at least four different searches, one for each of these, and open the pages that look right:
1. a law, order or standard of the ministry of health that gives the values or makes them mandatory;
2. a recommendation or a common list of the national society of laboratory medicine, clinical chemistry or haematology;
3. a national or multicentre study that measured the intervals in the population, including biobanks and national health surveys;
4. an open data set, or a national catalogue of laboratory tests, that holds the values.

KINDS, choose one for each document: mandatory_list, recommended_list, national_study, regional_study, open_data, survey_of_laboratories.

RULES
- Only documents that you opened, or whose summary you read in this session. Give the web address exactly.
- Copy word for word one sentence, in the original language, that shows what the document is. No translation inside the quotation.
- Say where the values come from: own population, routine data, another country, a handbook, the maker of the instrument, or "not stated".
- A list of one hospital or one private laboratory does not count. If that is all there is, say so in "remarks".
- Studies on children, on pregnancy, on animals do not count.
- Do not write any reference value. We take the numbers from the document with a program.
- If you find nothing, leave "documents" empty and list what you searched.

ANSWER with one JSON object and nothing else:
{"country": "{{code}}", "documents": [{"kind": "", "title": "", "body": "", "year": 0, "url": "", "quote": "", "tests": "", "people": "", "origin": "", "opened": true}], "searches": ["the exact words of each search"], "remarks": ""}
