From memory, without searching: which documents do you know that give reference intervals of blood tests for ADULTS in {{country}} ({{code}}), valid beyond one single laboratory? Think also in the languages of the country: {{languages}}.

Go through them one by one: laws or standards of the ministry of health; recommendations of the national societies of laboratory medicine, clinical chemistry and haematology; national or multicentre studies, health surveys and biobanks; open data; national catalogues of laboratory tests. Say also whether laboratories there usually take the values from another country, from a handbook or from the maker of the instrument.

For each document say how sure you are that it exists: "sure", "probable", "guess". If you know nothing, leave the list empty: it is a useful answer. Do not write any reference value and do not write a web address, because from memory they are often wrong.

Name also the bodies, journals and exact words, in the local language, with which a person should search.

Answer with one JSON object and nothing else:
{"country": "{{code}}", "documents": [{"kind": "mandatory_list | recommended_list | national_study | regional_study | open_data | survey_of_laboratories", "title": "", "body": "", "year": 0, "tests": "", "people": "", "origin": "", "sure": ""}], "usual_practice": "", "where_to_search": [""], "words_to_search": [""], "remarks": ""}
