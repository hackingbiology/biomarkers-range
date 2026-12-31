# Roadmap

## Done on 2026-12-31
- State of the art: five kinds of value, who is authoritative, what changes a value, which open data exist
- 897 rows imported from two open projects; 15 rows of our own for China, the Nordic countries and the United States
- Everything rebuilt by one command; 13 of our 15 rows extracted from the source by a program
- 185 measures listed, also those that are not in blood
- The same question for several AIs, tried on one marker with two models
- First version of the measure review, on the method of AI4L (not tried yet)
- The method declared as numbered rules; every row carries the rules that brought it there
- Inventory of institutions, guidelines, open data, software and experts, also those not used, with the reason
- Written to the authors of Longevity Ranges

## Wave 1: blood
- [ ] Our rules compared one by one with IFCC, EFLM, CLSI, GRADE, AGREE II, PRISMA and FAIR, before the first reviewed row
- [ ] **Trial of the method on 3 markers**: hematocrit, creatinine, HbA1c. Errors counted against sources already read
- [ ] The first 10 markers for biohack.it, then the 40: for each region a row, or a written "not found"
- [ ] All parts of the Chinese standards WS/T 404 and 405
- [ ] All 25 markers and the blood cells of the Nordic project; then other European countries that have a standard
- [ ] Guidelines in force: replace the old ones among the imported rows (NCEP 2001, ESC/EAS 2019, AHA/ACC 2018)
- [ ] Limits and effects with medicines, hormones, peptides, supplements and diseases
- [ ] Named experts: only from their own pages
- [ ] Second reading by a person with medical training

## Wave 2: body
- [ ] Weight, body composition, waist, blood pressure, bone density and lean mass by DEXA. The device is part of the value
- [ ] Function: grip, gait, oxygen uptake, sleep

## Wave 3: clocks
- [ ] Epigenetic age (DunedinPACE, GrimAge, OMICmAge and others) and glycan age. A result is compared **only within the same test of the same provider**; first the published population data, then the claims
- [ ] Telomeres, clinical PhenoAge

## The big table, on the web
- [ ] All sources and all values in one place: for each measure a line for each source, what is equal and what differs, source by source, value by value. Filters by sex, age, region, voice and situation ([#2](https://github.com/hackingbiology/biomarkers-range/issues/2))

## Last, when all the rest is done
- [ ] What differs between the United States, Europe and China, and by population ([#3](https://github.com/hackingbiology/biomarkers-range/issues/3))

## Always
- [ ] The [inventory](../inventory/README.md) kept up to date: what each source holds, for and against, whether we use it
- [ ] Weekly check of sources and of the projects we import
- [ ] Export to FHIR `ObservationDefinition`
- [ ] An MCP server, so that any assistant can ask
- [ ] Give back: errors and rows to Longevity Ranges; the measure review to AI4L and Evipedia, when it works
- [ ] Follow the global database of reference intervals of the IFCC, when it opens
