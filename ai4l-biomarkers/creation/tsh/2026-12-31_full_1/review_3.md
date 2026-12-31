# TSH

## In short

TSH is a blood test of how hard the brain drives the thyroid gland. The European Thyroid Association gives a usual adult range of 0.4 to 4.0 mIU/L [ri_eta]. Measured ranges differ by country, age and analyser.

Outside pregnancy, no TSH value was found that alone names a full thyroid disease; free T4 must be known too. Free T4 is the part of the thyroid hormone T4 not bound to blood proteins. A raised TSH with normal free T4 is a mild form, called subclinical hypothyroidism. Europe sets its milder group at 4.0 to 10.0 mIU/L [eta_mild]. Several bodies change their advice on treatment at 10 mIU/L [eta_severe] [cse_severe] [nice_10] [aace_10]. On the low side, values below 0.1 mIU/L are taken more seriously [eta_low2] [ata_low2].

An "optimal" TSH is debated; no band is an agreed standard.

## What it measures

TSH means thyroid-stimulating hormone, or thyrotropin. The pituitary, a small gland under the brain, releases it to make the thyroid produce its hormones, T4 and T3. When these run low, TSH normally rises; when there is too much, it falls.

The specimen is serum or plasma, the liquid part of blood. The LOINC code, an international test number, is 3016-3 ([code page](https://www.findacode.com/loinc/3016-3--tsh-serpl-acnc.html)).

Reports use mIU/L, mU/L or µIU/mL. The numbers are the same: a [US data file](https://raw.githubusercontent.com/caraulani/nhanes-lab-percentiles/main/web/markers/tsh.json) gives a factor of 1. This text writes mIU/L; the rows keep each source's unit.

Laboratories cannot always be compared. A [study with 14 manufacturers](https://pubmed.ncbi.nlm.nih.gov/28522444/) found differences between tests, which shrank after a common adjustment.

## Usual values

A usual range normally covers the middle 95% of healthy people.

| Where | Range | Who was measured |
|---|---|---|
| Europe | 0.4 to 4.0 mIU/L [ri_eta] | number and choice of people not stated |
| North-east Germany | 0.49 to 3.29 mIU/L [ri_de_north] | 1,596 people without thyroid disease or findings |
| South Germany | 0.52 to 3.60 mIU/L [ri_de_south] | 710 thyroid-healthy people out of 3,080 |
| United States, survey NHANES III | 0.45 to 4.12 mIU/L [ri_us_aace] | [reference group](https://pubmed.ncbi.nlm.nih.gov/11836274/) of 13,344 people without reported thyroid disease, thyroid antibodies, pregnancy or certain hormones |
| China, state standard, Roche analyser | 0.75 to 5.60 mIU/L [ri_cn_roche] | adults; number not stated in the reprint read |
| China, state standard, Abbott analyser | 0.60 to 4.40 mIU/L [ri_cn_abbott] | adults; number not stated in the reprint read |
| China, national survey | 0.74 to 7.04 mIU/L [ri_cn_tide] | a strictly chosen group; size not stated |
| United States, 20 to 29 years | up to 3.56 mIU/L [ri_us_young] | people without thyroid disease; number not stated |
| United States, from 80 years | up to 7.49 mIU/L [ri_us_old] | people without thyroid disease; number not stated |
| Ten Chinese cities, under 65 years | 0.76 to 6.57 mIU/L [ri_cn_young] | 15,008 randomly selected people of all ages; size of the healthy group not stated |
| Ten Chinese cities, from 65 years | 0.75 to 8.86 mIU/L [ri_cn_old] | same study |

The specialist societies AACE and ATA offer the US range to laboratories without their own; it was read through a laboratory company.

**Age.** In the US and Chinese studies above, the upper end was higher in older people.

**Sex.** A [review of many studies](https://pubmed.ncbi.nlm.nih.gov/33662155/) found slightly higher values in women.

**Ancestry.** In [NHANES III](https://pubmed.ncbi.nlm.nih.gov/11836274/), average TSH was lower in black people than in white people and Mexican Americans.

**The whole population** includes ill people, so these values are not "normal". The middle 95% ran from 0.38 to 6.01 mIU/L in 841 US women [pct_us_f] and from 0.47 to 5.5 mIU/L in 859 US men [pct_us_m].

## Limits for a decision

**Underactive thyroid (hypothyroidism).** The full disease, called overt, means high TSH and low free T4. A high TSH leads to a free T4 test. If free T4 is normal, the test is repeated after two to three months.

From 10 mIU/L, NICE in Britain considers treatment [nice_10]; below that, a six-month trial under 65 years, with symptoms and two raised tests [nice_trial]. From 10 mIU/L the Chinese Society of Endocrinology advocates it [cse_severe]. Europe recommends it above 10 mIU/L under about 65 to 70 years [eta_severe]. AACE and ATA say that below 10 mIU/L the decision depends on the person [aace_10].

**Older people.** Over 80 years, Europe's 2013 guideline sees 4.0 to 7.0 mIU/L as adaptation to ageing [eta_old]. Its 2025 guideline usually suggests treating older people only if TSH stays above 10 mIU/L [eta25_10]; from 7 to 10 mIU/L the decision is individual [eta25_7].

**Overactive thyroid (hyperthyroidism).** The overt disease means low TSH and high thyroid hormones. When the hormones are normal and TSH stays below 0.1 mIU/L, the European [eta_low2] and US [ata_low2] associations advise treatment from about 65 years. NICE considers specialist advice after two such readings, with thyroid disease or symptoms [nice_low]. China also recommends treatment below 0.1 mIU/L, according to a news report [cse_low].

**Newborns.** European experts start treatment above 20 mIU/L at the confirming blood test, and call this limit arbitrary [ch_eu_20]. A US report, read through a news article, names a lasting value above 10 mIU/L [ch_us_10]. China recalls babies for a second test from 8-10 mIU/L [ch_cn_screen]. The World Health Organization uses the share of newborns above 5 U/L to judge a population's iodine supply [who_iodine]; mIU/L is probably meant.

**Children and pregnancy.** These values lead bodies to consider or start treatment:

| Who | TSH | Condition |
|---|---|---|
| 28 days to 2 years, NICE | from 10 mIU/L [nice_infant_10] | free T4 normal |
| From 2 years, NICE | from 20 mIU/L [nice_child_20] | free T4 normal |
| From 2 years, NICE | 10 to 20 mIU/L [nice_child_10] | free T4 normal; measured twice, 3 months apart |
| From 2 years, NICE | 5 to 10 mIU/L [nice_child_5] | as above, and an underdeveloped gland or symptoms |
| Early pregnancy, China | above 4.0 mIU/L [preg_cn_4] | free T4 normal; used when there is no pregnancy range |
| Pregnancy, first trimester (three months), Europe | above 2.5 mIU/L [preg_eta_t1] | free T4 normal; used when there is no pregnancy range |
| Second trimester, Europe | above 3.0 mIU/L [preg_eta_t2] | as above |
| Third trimester, Europe | above 3.5 mIU/L [preg_eta_t3] | as above |
| Pregnancy, Europe | above 10 mIU/L [preg_eta_10] | counts as overt disease whatever the free T4 |
| Pregnancy, US association | particularly from 6 mIU/L [preg_us_6] | overt disease |

**Goals under treatment** apply only to the patients named. In thyroid cancer, low TSH is meant to slow any remaining cancer cells.

| Who | Goal | Said by |
|---|---|---|
| Most adults treated for the mild form | 0.4 to 2.5 mIU/L [goal_eta] | Europe |
| Before pregnancy | up to 2.5 mIU/L [goal_cn_prepreg] | China |
| Before pregnancy | below 2.5 mIU/L [goal_eta_prepreg] | Europe |
| Before ovarian stimulation in fertility treatment, women on thyroid hormone | below 2.5 mIU/L [goal_eta_stim] | Europe |
| Before pregnancy, as a safety margin | below 2.5 mIU/L [goal_us_preg] | US association |
| Pregnancy, when there is no pregnancy range; otherwise its lower half | below 2.5 mIU/L [goal_cn_preg] | China |
| Thyroid cancer, high risk of return | below 0.1 mIU/L [ca_cn_high] | China, state guideline |
| Thyroid cancer, medium risk | 0.1 to 0.5 mIU/L [ca_cn_mid] | China, state guideline |
| Thyroid cancer, low risk, no thyroid protein (thyroglobulin) found in blood | 0.5 to 2 mIU/L [ca_cn_low] | China, state guideline |
| Thyroid cancer, shortly before radioactive iodine | above 30 mIU/L [ca_us_rai] | US association |

**When TSH misleads.** In central hypothyroidism the pituitary or the brain is at fault, and TSH can be low or normal although hormone is lacking [fx_central]. NICE says not to test during an acute illness, unless the thyroid is the suspected cause. Fasting was not a condition in the guidelines opened.

**Danger.** No guideline with a numeric limit was found. One British hospital laboratory telephones a first result of 50 mIU/L or more [lab_phone_50]; this is a local rule, not a diagnosis. A [review of thyroid emergencies](https://pmc.ncbi.nlm.nih.gov/articles/PMC6721612/) says they are recognised by the patient's state, not by laboratory tests alone.

## Mild forms

"Subclinical" means that TSH is outside the range while the thyroid hormones are normal. It is a laboratory finding, usually with few or no symptoms. It can lead to overt disease or go away.

**High side.** Europe calls 4.0 to 10.0 mIU/L mildly increased [eta_mild] and higher values more severe [eta_severe]. China says mild below 10 mIU/L [cse_mild] and severe from 10 mIU/L [cse_severe]. Both groups are still subclinical. China and NICE start this step at the upper end of the reference range, without one fixed number.

**Low side.** Europe has grade 1, from 0.1 to 0.39 mIU/L [eta_low1], and grade 2, below 0.1 mIU/L [eta_low2]. The US association considers treatment from 65 years at 0.1 to 0.4 mIU/L [ata_low1].

**Newborns.** Between 6 and 20 mIU/L after 21 days, with normal free T4, European experts leave two ways open: treat, or wait and retest [ch_eu_mild].

## Optimal values

**According to Xu and colleagues (2023),** the lowest risk of heart disease and death lay between 1.90 and 2.90 mIU/L [opt_xu]. They joined 26 cohorts with 134,346 adults, followed for a median of 11.5 years (half for longer, half for less). The lowest fifth of values had slightly more deaths, so low values are also linked to harm.

**According to Teng and colleagues (2006),** later abnormal thyroid function was rarest at 1.0 to 1.9 mIU/L [opt_teng]. They followed 3,018 people in China for five years.

Both studies only observed people, which does not prove cause.

**According to Chris Kresser,** the "functional range" is 0.5 to 2.0 mIU/L (web article, 7 August 2020) [opt_kresser]. His pages advertise supplements and paid training.

**According to Dale Bredesen,** as reported by his critics, optimal is 0.4 to 2.0 mIU/L to protect memory [opt_bredesen]. His own words with this number were not found. [Apollo Health](https://www.apollohealthco.com/) markets programmes under his name and a blood test; he also writes books.

In people taking thyroid hormone, a Scottish study linked both ends to more heart disease and fractures: 0.03 mIU/L or less [treated_low], and more than 4.0 mIU/L [treated_high].

## What changes it

In most cases the true value moves; in the last two rows only the measurement does.

| What | Direction |
|---|---|
| Recovery from serious illness | up, to 5 to 20 mIU/L [fx_ill_up] |
| Lithium and the heart medicine amiodarone | up [fx_lithium] |
| Untreated failure of the adrenal glands | up [fx_adrenal] |
| End-stage kidney disease | up in about one person in ten [fx_kidney] |
| Obesity | up; values above 3.5 mIU/L are common [fx_obesity] |
| Estrogen, in women who already take thyroid hormone | up [fx_estrogen] |
| Better iodine supply of a population | up [fx_iodine] |
| Evening and night | up [fx_clock] |
| Critical illness | down, at times below 0.1 mIU/L [fx_ill_down] |
| Dopamine and high doses of cortisone-like medicines | down [fx_drugs_down] |
| Early pregnancy | down; in Chinese women the upper limit fell to about 4.0 mIU/L [fx_pregnancy] |
| Smoking, in some people; black ancestry | lower values are more frequent [fx_smoke_black] |
| Extreme altitude, but not clearly lower down | down [fx_altitude] |
| Exercise to exhaustion | up at once, below the starting value a day later [fx_exercise] |
| The vitamin biotin, in some tests | looks too low [fx_biotin] |
| Macro-TSH, which is TSH bound to other proteins | looks too high [fx_macro] |

## Disagreements

- **Usual range.** The lower end is 0.4 mIU/L in Europe [ri_eta], but 0.75 mIU/L in the Chinese standard for Roche, whose upper end is 5.60 mIU/L [ri_cn_roche]. Other upper ends are 3.29 mIU/L in north-east Germany [ri_de_north] and 7.04 mIU/L in the Chinese survey [ri_cn_tide]. Iodine, age and analyser [play a part](https://pubmed.ncbi.nlm.nih.gov/33662155/); the share of each is not known.
- **Narrow or wide.** Leonard Wartofsky argued in 2005 that more than 95% of normal people lie below 2.5 mIU/L [ri_wartofsky], against 4.12 mIU/L of the US societies [ri_us_aace]. He holds that hidden thyroid disease pushed the limit up.
- **Exactly 10 mIU/L** is severe in China [cse_severe], but mild in Europe [eta_mild]. No reason was found.
- **Low side.** The mild step ends at 0.39 mIU/L in Europe [eta_low1] and 0.4 mIU/L in the US [ata_low1]. The reason is not known.
- **Newborns.** Europe treats above 20 mIU/L at the confirming test [ch_eu_20]. For a lasting rise with normal free T4, it leaves treatment open from 6 to 20 mIU/L, for lack of evidence [ch_eu_mild]; the US report favours it above 10 mIU/L, on expert opinion [ch_us_10].
- **Early pregnancy.** Without a local range, the upper limit is 2.5 mIU/L in Europe (2014) [preg_eta_t1] and 4.0 mIU/L in China (2019) [preg_cn_4]. The European text itself notes higher ranges in Chinese studies.
- **Thyroid cancer.** China gives numbers, such as below 0.1 mIU/L [ca_cn_high]. The newer US guideline [gives none](https://www.thyroid.org/patient-thyroid-information/ct-for-patients/march-2026/vol-19-issue-2-p-11-12/) for long-term treatment, because very low TSH showed no added benefit.
- **Optimal.** Xu's band, 1.90 to 2.90 mIU/L [opt_xu], lies mostly above those of Kresser, 0.5 to 2.0 mIU/L [opt_kresser], Bredesen, 0.4 to 2.0 mIU/L [opt_bredesen], and Teng, 1.0 to 1.9 mIU/L [opt_teng]. Xu and Teng looked at different outcomes; for the two persons the reason is not known.

## What is not known

- Whether treating a mildly raised TSH prevents heart disease. For quality of life and symptoms, a [review of 21 trials](https://pubmed.ncbi.nlm.nih.gov/30285179/) found no benefit.
- Whether bringing TSH into an "optimal" band improves health.
- Whether limits for a decision should rise with age, and by how much.
- Which adult limit a world body would set. None was found; one may exist.

## Searches

Searches covered the world, Europe, the United States and China, the last also in Chinese. Several guidelines did not open. Older guidelines used are European (2013 and 2015, mild forms; 2014, pregnancy), Chinese (2017, adults; 2019, pregnancy) and US (2012, AACE and ATA; 2016, ATA, low TSH). No newer versions were found. The European guideline of 2025 covers treatment; the parts read do not say that it replaces the one of 2013. Search words and failed leads are in `rows.json`.
