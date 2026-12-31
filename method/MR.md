# Measure review: audit list

Version 0.1, 2026-12-31. After the evidence review of [AI4L](https://github.com/forever-healthy/AI4L), copyright Forever Healthy, MIT licence.

This is a list for an **auditor**. A writer uses it the other way round: write a review that passes. Each item is `pass`, `fail` or `not applicable`, with the reason. One fail means that the review does not pass. Open each source yourself: do not trust the review, and do not trust your memory.

## 1. The measure
- 1.1 Name, other names, specimen or site, LOINC code or "none"
- 1.2 What it measures, in two plain sentences
- 1.3 Units in use, and conversions with their source
- 1.4 Says whether results of different laboratories, devices or providers can be compared, with a source
- 1.5 Says what is needed before the measure (fasting, hour, rest) only if a source says so
- 1.6 For a clock or a score of one provider: names provider and version, and says that other tests are not comparable

## 2. Search
- 2.1 Lists where it searched, with words and day
- 2.2 Official bodies searched for the United States, Europe, China and international, one by one
- 2.3 For China, the search was made in Chinese and includes the standards WS/T of the National Health Commission
- 2.4 For Europe, looks for common intervals across countries first, then for single countries
- 2.5 For each region without a result says "not found", never "does not exist"
- 2.6 The guidelines are the version in force; an old one is used only if no newer exists, and it is said

## 3. Each row
- 3.1 One of the five kinds; the kinds are not mixed
- 3.2 The source exists, opens, and is the original, not a page that quotes it
- 3.3 The quotation is word for word and holds every number of the row
- 3.4 The pattern finds the number in the text of the source, or the row is marked `image`
- 3.5 The unit is the one of the source, not converted
- 3.6 Strict limits stay strict: "below 55" is not 54
- 3.7 Sex and age are those of the source; groups are not invented
- 3.8 Region, country and population are those of the people studied, not of the authors
- 3.9 The method is given when the source ties the value to it
- 3.10 Voice is right: official, research or named expert

## 4. Reference intervals and decision limits
- 4.1 Says how many people, and how they were chosen
- 4.2 A distribution of a survey is not called a reference interval
- 4.3 A decision limit says what follows: a name, a test, a treatment

## 5. Optimal values
- 5.1 Each has a name: "according to …". None is presented as the optimal value
- 5.2 All authoritative views found are there, also when they disagree; the disagreement is explained
- 5.3 For a study: outcome, number of people, years, country, size of the effect, and that observation is not proof of cause
- 5.4 For an expert: only the person's own words, with page and day, and interests in tests or products
- 5.5 No commercial or functional medicine list without a method
- 5.6 If nobody states one: "no optimal value with a source"

## 6. Situations
- 6.1 Diseases, medicines, hormones, peptides, supplements, pregnancy, menopause, exercise and altitude were searched
- 6.2 Each effect is one of four: another goal, another limit of danger, an expected shift, a disturbed measurement
- 6.3 A situation adds a row and never removes the general one
- 6.4 An expected shift never says that all is well

## 7. Words
- 7.1 Plain words, short sentences, no advice, no dose, no "start" or "stop" except inside a quotation
- 7.2 Says what is not known
- 7.3 Every statement has a source beside it
- 7.4 Nothing in the review contradicts the rows

## 8. Trace
- 8.1 Model, day, version of this list, and number of the round are written
- 8.2 The proposed rows have the shape of `rows/*.json`, and `scripts/build.py` accepts them
- 8.3 The auditor did not write the review
