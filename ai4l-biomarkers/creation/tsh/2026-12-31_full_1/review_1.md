# TSH

## In short

TSH is a blood test of how hard the brain drives the thyroid gland. The European Thyroid Association gives a usual adult range of 0.4 to 4.0 mIU/L [ri_eta]. Measured ranges differ by country, age and analyser.

In the documents opened, no TSH value alone names a full thyroid disease; the hormone free T4 must be known too. A raised TSH with normal free T4 is a mild form, called subclinical hypothyroidism. Europe sets its milder group at 4.0 to 10.0 mIU/L [eta_mild]. Several bodies change their advice on treatment at 10 mIU/L [eta_severe] [cse_severe] [nice_10] [aace_10]. On the low side, values below 0.1 mIU/L are taken more seriously [eta_low2] [ata_low2].

An "optimal" TSH is debated; no band is an agreed standard.

## What it measures

TSH means thyroid-stimulating hormone, also called thyrotropin. The pituitary, a small gland under the brain, releases it to make the thyroid produce its hormones, T4 and T3. When these run low, TSH normally rises. When there is too much of them, it falls.

The specimen is serum or plasma, the liquid part of blood. The LOINC code, an international test number, is 3016-3 ([code page](https://www.findacode.com/loinc/3016-3--tsh-serpl-acnc.html)).

Reports use mIU/L, mU/L or µIU/mL. The numbers are the same: a [US data file](https://raw.githubusercontent.com/caraulani/nhanes-lab-percentiles/main/web/markers/tsh.json) gives a factor of 1. This text writes mIU/L; the rows keep each source's unit.

Laboratories cannot always be compared. A [study with 14 manufacturers](https://pubmed.ncbi.nlm.nih.gov/28522444/) found differences between tests, which shrank after a common adjustment.

## Usual values

A usual range normally covers the middle 95% of healthy people. It does not show which value is best.

- **North-east Germany:** 0.49 to 3.29 mIU/L, from 1,596 people without thyroid disease or findings [ri_de_north].
- **South Germany:** 0.52 to 3.60 mIU/L, from 710 thyroid-healthy people out of 3,080 [ri_de_south].
- **United States:** 0.45 to 4.12 mIU/L, offered by the specialist societies AACE and ATA to laboratories without their own range [ri_us_aace]. It comes from the survey NHANES III and was read through a laboratory company.
- **China, state standard:** 0.75 to 5.60 mIU/L on a Roche analyser [ri_cn_roche], 0.60 to 4.40 mIU/L on an Abbott one [ri_cn_abbott]. Number of people: not stated in the reprint read.
- **China, national survey:** 0.74 to 7.04 mIU/L in a strictly chosen group [ri_cn_tide]. Its size was not stated in the text read.

**Age.** The US upper end was 3.56 mIU/L at 20 to 29 years [ri_us_young] and 7.49 mIU/L from 80 years [ri_us_old]. In ten Chinese cities the range was 0.76 to 6.57 mIU/L under 65 years [ri_cn_young] and 0.75 to 8.86 mIU/L from 65 years [ri_cn_old].

**Sex.** A [review of many studies](https://pubmed.ncbi.nlm.nih.gov/33662155/) found slightly higher values in women.

**Ancestry.** In [NHANES III](https://pubmed.ncbi.nlm.nih.gov/11836274/), average TSH was lower in black people than in white people and Mexican Americans.

**The whole population** includes ill people, so these values are not "normal". The middle 95% ran from 0.38 to 6.01 mIU/L in 841 US women [pct_us_f] and from 0.47 to 5.5 mIU/L in 859 US men [pct_us_m].

## Limits for a decision

**Underactive thyroid (hypothyroidism).** The full disease, called overt, means high TSH and low free T4. A high TSH leads to a free T4 test. If free T4 is normal, the test is repeated after two to three months.

From 10 mIU/L, NICE in Britain considers treatment [nice_10] and the Chinese Society of Endocrinology advocates it [cse_severe]. Europe recommends it above 10 mIU/L for people under about 65 to 70 years [eta_severe]. AACE and ATA say that below 10 mIU/L the decision depends on the person [aace_10].

**Overactive thyroid (hyperthyroidism).** The overt disease means low TSH and high thyroid hormones. When the hormones are normal and TSH stays below 0.1 mIU/L, the European [eta_low2] and US [ata_low2] associations advise treatment from about 65 years. NICE considers specialist advice after two such readings, with thyroid disease or symptoms [nice_low]. China also recommends treatment below 0.1 mIU/L, according to a news report [cse_low].

**Newborns.** European experts start treatment above 20 mIU/L at the confirming blood test, and call this limit arbitrary [ch_eu_20]. A US report, read through a news article, names a lasting value above 10 mIU/L [ch_us_10]. China recalls babies for a second test from 8-10 mIU/L [ch_cn_screen]. The World Health Organization uses the share of newborns above 5 mIU/L to judge a population's iodine supply, not to diagnose a child [who_iodine].

**Pregnancy.** The US association sees overt disease, particularly from 6 mIU/L, as a reason to start treatment [preg_us_6].

**Goals for patients under treatment.** Europe names 0.4 to 2.5 mIU/L for most adults treated for the mild form [goal_eta]. China names 0.1 to 2.5 mIU/L for the first three months of pregnancy [goal_cn_t1]. Before pregnancy, the US association allows a target below 2.5 mIU/L as a safety margin [goal_us_preg].

**When TSH misleads.** In central hypothyroidism the pituitary or the brain is at fault, and TSH can be low or normal although hormone is lacking [fx_central]. NICE says not to test during an acute illness, unless the thyroid is the suspected cause. Fasting was not a condition in the guidelines opened.

**Danger.** No numeric limit was found. A [review of thyroid emergencies](https://pmc.ncbi.nlm.nih.gov/articles/PMC6721612/) says they are recognised by the patient's state, not by laboratory tests alone.

## Mild forms

"Subclinical" means that TSH is outside the range while the thyroid hormones are normal. It is a laboratory finding, usually with few or no symptoms. It can lead to overt disease or go away.

**High side.** Europe calls 4.0 to 10.0 mIU/L mildly increased [eta_mild] and higher values more severe [eta_severe]. China says mild below 10 mIU/L [cse_mild] and severe from 10 mIU/L [cse_severe]. Both groups are still subclinical. China and NICE start this step at the upper end of the reference range, without one fixed number.

**Low side.** Europe has grade 1, from 0.1 to 0.39 mIU/L [eta_low1], and grade 2, below 0.1 mIU/L [eta_low2]. The US association considers treatment from 65 years at 0.1 to 0.4 mIU/L [ata_low1].

**Newborns.** Between 6 and 20 mIU/L after 21 days, with normal free T4, European experts leave two ways open: treat, or wait and retest [ch_eu_mild].

## Optimal values

**According to Xu and colleagues (2023),** the lowest risk of heart disease and death lay between 1.90 and 2.90 mIU/L [opt_xu]. They joined 26 cohorts with 134,346 adults, followed for a median of 11.5 years. The lowest fifth of values had slightly more deaths, so low values are also linked to harm.

**According to Teng and colleagues (2006),** later abnormal thyroid function was rarest at 1.0 to 1.9 mIU/L [opt_teng]. They followed 3,018 people in China for five years.

Both studies only observed people. This is not proof of cause.

**According to Chris Kresser,** the "functional range" is 0.5 to 2.0 mIU/L (web article, 7 August 2020) [opt_kresser]. His pages advertise supplements and paid training.

**According to Dale Bredesen,** as reported by his critics, optimal is 0.4 to 2.0 mIU/L for the protection of memory [opt_bredesen]. His own words with this number were not found. The critics found no link between higher-normal TSH and poorer thinking in 688 people.

In people taking thyroid hormone, a Scottish study linked both ends to more heart disease and fractures: 0.03 mIU/L or less [treated_low], and more than 4.0 mIU/L [treated_high].

## What changes it

**The true value goes up:**

- recovery from serious illness, to 5 to 20 mIU/L [fx_ill_up]
- lithium and the heart medicine amiodarone [fx_lithium]
- untreated failure of the adrenal glands [fx_adrenal]
- obesity, where values above 3.5 mIU/L are common [fx_obesity]
- estrogen, in women who already take thyroid hormone [fx_estrogen]
- better iodine supply of a population [fx_iodine]
- evening and night [fx_clock]

**The true value goes down:**

- critical illness, at times below 0.1 mIU/L [fx_ill_down]
- dopamine and high doses of cortisone-like medicines [fx_drugs_down]
- early pregnancy; in Chinese women the upper limit fell to about 4.0 mIU/L [fx_pregnancy]
- smoking, in some people; low values are also more frequent in black people [fx_smoke_black]
- extreme altitude, but not clearly lower down [fx_altitude]

**Exercise** to exhaustion raised TSH at once; a day later it was below the starting value [fx_exercise].

**Only the measurement changes:** the vitamin biotin can make TSH look too low in some tests [fx_biotin]. Macro-TSH, which is TSH bound to other proteins, makes it look too high [fx_macro].

## Disagreements

- **Upper end of usual.** It is 3.29 mIU/L in north-east Germany [ri_de_north] and 7.04 mIU/L in the Chinese survey [ri_cn_tide]. The Chinese state standard for Roche ends at 5.60 mIU/L [ri_cn_roche]. Iodine, age, choice of people and analyser play a part; the share of each is not known.
- **Narrow or wide.** Leonard Wartofsky argued in 2005 that more than 95% of normal people lie below 2.5 mIU/L [ri_wartofsky], against 4.12 mIU/L of the US societies [ri_us_aace]. He holds that hidden thyroid disease pushed the limit up.
- **Exactly 10 mIU/L** is severe in China [cse_severe], but mild in Europe [eta_mild]. No reason was found.
- **Low side.** The mild step ends at 0.39 mIU/L in Europe [eta_low1] and 0.4 mIU/L in the US [ata_low1]. The reason is not known.
- **Newborns.** Europe names 20 mIU/L [ch_eu_20], the US report 10 mIU/L [ch_us_10]. Both rest on expert opinion.
- **Optimal.** Xu's band begins at 1.90 mIU/L [opt_xu], where Teng's ends [opt_teng]. The two studies looked at different outcomes.

## What is not known

- Whether treating a mildly raised TSH prevents heart disease. For quality of life and symptoms, a [review of 21 trials](https://pubmed.ncbi.nlm.nih.gov/30285179/) found no benefit.
- Whether bringing TSH into an "optimal" band improves health.
- Whether limits for a decision should rise with age, and by how much.
- Which adult limit a world body would set. None was found; one may exist.

## Searches

Searches covered the world, Europe, the United States and China, the last also in Chinese. Several guidelines did not open, among them the French one of 2022; the rows name the source each value was read through. The European guidelines on the mild forms date from 2013 and 2015, the Chinese adult one from 2017; no newer version was found. The search words and the leads that did not hold are in `rows.json`.
