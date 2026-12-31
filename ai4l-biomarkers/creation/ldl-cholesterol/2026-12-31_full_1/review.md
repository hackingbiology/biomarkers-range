# LDL cholesterol

## In short

- **Usual value.** In a large study of healthy Chinese adults, the central range was 1.36 to 3.15 mmol/L [ri_cn_fan]. Healthy men in Turkey reached 4.98 mmol/L [ri_tr_m]. The usual range depends on who is studied.
- **Limit of a disease.** LDL cholesterol is mostly a risk factor for heart and artery disease, not a disease itself. US societies speak of "severe hypercholesterolemia", which means very high cholesterol, from 190 mg/dL [acc_190]. This leads to a search for an inherited form.
- **Mild step.** A US health agency calls 130 to 159 mg/dL "borderline high" [us_borderline]. The Chinese guideline calls 3.4 to below 4.1 mmol/L a "slight elevation" [cn_slight]. European societies flag 3 mmol/L or more as "abnormal" [eas_flag]. None of these is called a disease.
- **Optimal is debated.** Proposals run from 50 to 70 mg/dl [opt_okeefe] to below 100 mg/dL [us_optimal]. In a Danish study, deaths from all causes were rarest at 3.6 mmol/L (140 mg/dL) [opt_dk_2020].

## What it measures

LDL means low-density lipoprotein. These are small particles that carry cholesterol, a fat-like substance, in the blood. The test gives the amount of cholesterol inside them, not the number of particles. Too much of it builds up in artery walls and can lead to heart attack and stroke ([WHO](https://www.who.int/news-room/fact-sheets/detail/dyslipidaemia)).

Other names are LDL-C and "bad cholesterol". The specimen is serum or plasma, the liquid part of blood. The LOINC codes (international test codes) are [2089-1](https://www.findacode.com/loinc/2089-1--.html) when no method is named, and [13457-7 for a calculated and 18262-6 for a direct result](https://www.hl7.org/fhir/R4B/valueset-lipid-ldl-codes.html).

Two units are in use, mg/dL and mmol/L. The European Atherosclerosis Society converts mmol/L to mg/dL by [multiplying by 38.67](https://pmc.ncbi.nlm.nih.gov/articles/PMC13337236/).

Results of different laboratories are not fully comparable. Many laboratories calculate the value from other blood fats; others measure it directly. Eight direct methods were checked against a reference method. All missed the accuracy goals in people with disease [fx_direct_assays].

## Usual values

A reference interval is the central range of healthy people. It usually leaves out the lowest and highest 2.5 percent.

| People | Range | Row |
|---|---|---|
| China, 8,268 results, age 18 to 90 | 1.36 to 3.15 mmol/L | [ri_cn_fan] |
| China, healthy part of a study of 22,557 | 1.48 to 3.77 mmol/L | [ri_cn_yang] |
| Eastern Turkey, 217 men | 1.49 to 4.98 mmol/L | [ri_tr_m] |
| Eastern Turkey, 218 women | 1.45 to 4.48 mmol/L | [ri_tr_f] |
| Korea, 238,171 soldiers, age 20 to 25 | 63.0 to 152.0 mg/dL | [ri_kr] |

How people were chosen matters. The first Chinese study took people from health checks in seven cities. It left out, in advance, everyone at or above 3.40 mmol/L [ri_cn_fan]. That choice partly sets its upper end. The Turkish study chose people by questionnaire, the Korean one from army health checks. The abstract of the second Chinese study does not state the size of its healthy group.

The US numbers describe the whole population, ill and treated people included, so they are not called normal. The middle 95 percent ran from 48.0 to 186.0 mg/dL in men [pop_us_m] and from 53.0 to 188.0 mg/dL in women [pop_us_f]. A European consensus puts the upper end in most whole populations at 5.5 mmol/L [pop_eas_upper].

**Sex and age.** In the first Chinese study, women had lower values than men up to about 45 years; after that the difference almost vanished [ri_cn_fan]. In the US survey, the middle value was 93.0 mg/dL at 18 to 29 years [pop_us_18_29] and 117.0 mg/dL at 40 to 49 years [pop_us_40_49].

**Ancestry.** MedlinePlus says that African Americans typically have higher values than White Americans, and that Asian Americans are more likely to have higher values than other groups [fx_ancestry_us]. It gives no numbers.

**Not found:** a comparison of ancestries with one method, and readable ranges of healthy people for the European Union and the United States.

## Limits for a decision

**Heart and artery disease.** Here the test shows risk; it does not make the diagnosis. The World Health Organization gives no single cut-off and points to a person's overall risk.

| Body | Value | Name or consequence |
|---|---|---|
| MedlinePlus, a US state source | 160 to 189 mg/dL [us_high] | "high" |
| MedlinePlus | 190 mg/dL and above [us_very_high] | "very high" |
| US heart societies, 2026 | lasting value of 160 to 189 mg/dL [acc_160] | raises risk; can support a decision for medicine |
| Chinese guideline, 2023 | from 4.1 mmol/L [cn_elevated] | "elevation", for people at low risk |
| Chinese guideline, 2023 | from 4.9 mmol/L [cn_high_risk] | the person counts as high risk at once |
| European heart societies, 2019 | above 190 mg/dl [esc_high_risk] | the person counts as high risk at once |

The MedlinePlus bands are those of the [US cholesterol programme of 2001](https://wikidoc.org/index.php/Hypercholesterolemia_NCEP_ATP_III_guidelines), which it does not name.

**Inherited high cholesterol.** Familial hypercholesterolaemia is a gene disorder with high LDL cholesterol from birth. In the rare double form, called homozygous, the gene change comes from both parents.

| Body | People | Value | Consequence |
|---|---|---|---|
| US societies | no other cause found | from 190 mg/dL [acc_190] | gene test |
| Chinese cardiologists, 2018 | adults, untreated | from 4.7 mmol/L (180 mg/dl) [cn_fh_adult] | one of three criteria; two are needed |
| Chinese cardiologists, 2018 | children with an affected close relative | from 3.6 mmol/L [cn_fh_child] | diagnosis |
| Chinese cardiologists, 2018 | adults | from 3.8 mmol/L [cn_fh_screen] | screening |
| Chinese cardiologists, 2018 | children | from 2.9 mmol/L [cn_fh_screen_child] | screening |
| European Atherosclerosis Society | children | above 4.5 mmol/L [eas_child_45] | diagnosis |
| European Atherosclerosis Society | children with a family history | above 3.5 mmol/L [eas_child_35] | diagnosis |
| European Atherosclerosis Society | children, parent with a proven gene change | above 3.0 mmol/L [eas_child_30] | diagnosis |
| European Atherosclerosis Society | double form, untreated | above 10 mmol/L [eas_hofh] | suspicion, further tests |
| NICE, a British institute | double form, adults | above 13 mmol/l [nice_hofh_adult] | diagnosis is considered |
| NICE | double form, children | above 11 mmol/l [nice_hofh_child] | diagnosis is considered |

The Chinese guideline of 2023 still refers to the 2018 text.

**Goals for people at risk or under treatment.** These are not normal values. Brackets, here and under Disagreements, give the other unit, from the source or converted by us and rounded.

| Risk | US 2026 | Europe 2019, kept in 2025 | China 2023 |
|---|---|---|---|
| Low | below 100 mg/dL (2.6), one goal for every 10-year risk under 10 percent [acc_goal_low] | below 116 mg/dL (3.0) [esc_116] | below 3.4 mmol/L (131) [cn_goal_low] |
| Middle | below 100 mg/dL (2.6) [acc_goal_100] | below 100 mg/dL (2.6) [esc_100] | below 2.6 mmol/L (101) [cn_goal_mid] |
| High | below 70 mg/dL (1.8) [acc_goal_70] | below 70 mg/dL (1.8) [esc_70] | below 2.6 mmol/L (101) [cn_goal_mid] |
| Very high | below 55 mg/dL (1.4) [acc_goal_55] | below 55 mg/dL (1.4) [esc_55] | below 1.8 mmol/L (70) [cn_goal_very_high] |
| Known disease, not at very high risk | below 70 mg/dL (1.8) [acc_goal_ascvd]; optional: below 55 mg/dL (1.4) [acc_goal_ascvd_opt] | no such class: known disease counts as very high | no such class found |
| Ultra-high | no such class found | no such class found | below 1.4 mmol/L (54) [cn_goal_ultra] |

The bodies define the risk classes differently. For people who already have the disease, NICE aims for 2.0 mmol/L or less [nice_goal_2]. The European and US guidelines were read through summaries. The European Society of Cardiology says that its 2025 update [keeps the 2019 targets](https://www.escardio.org/communities/councils/cardiology-practice/education/cardiopractice/what-is-new-in-the-2025-focused-update-of-the-2019-esc-eas-guidelines-for-the-m/).

**Conditions.** The Chinese bands hold only for people at low risk, before treatment, after a 12-hour fast. A European consensus accepts tests without fasting [fx_meal]. NICE asks for [two measurements](https://www.nice.org.uk/guidance/cg71/chapter/Recommendations) to confirm the inherited form, and for other causes to be ruled out first.

**When it misleads.** After a heart attack the value falls. One study accepts only samples from the first 24 hours for choosing medicine [fx_infarction]. When triglycerides, another blood fat, reach 4.5 mmol/L, the Chinese guideline prefers a direct measurement to a calculated one [fx_triglycerides].

**Danger.** A European consensus calls some values "life-threatening" and asks for referral: above 5 mmol/L in adults [eas_danger_adult], above 4 mmol/L in children [eas_danger_child] and, most of all, above 13 mmol/L [eas_danger_hofh]. They point to the inherited forms and are credited to earlier European statements. No time limit in hours is given.

## Mild forms

The US table has two steps between the best band and "high": "near optimal/above optimal", 100 to 129 mg/dL [us_near], and "borderline high", 130 to 159 mg/dL [us_borderline].

China has a "reasonable level" below 3.4 mmol/L [cn_reasonable], then a "slight elevation" from 3.4 to below 4.1 mmol/L [cn_slight].

Two European societies ask laboratories to flag 3 mmol/L or more as "abnormal" [eas_flag].

In all three, "mild" means a higher risk of a later disease, not a silent disease. The US and Chinese steps start at almost the same point. The European one starts lower: it marks what is above the desirable level, not what is unusual.

## Optimal values

None of these is *the* optimal value.

**Bodies that call a value best.** According to MedlinePlus, below 100 mg/dL is "optimal" for healthy adults [us_optimal]. According to the Chinese guideline, below 2.6 mmol/L is "ideal" for people at low risk [cn_ideal].

**Studies.** These only observe people. They do not prove cause.

- *Denmark, all causes of death.* Among 108,243 people followed for a median of 9.4 years, deaths were rarest at 3.6 mmol/L (140 mg/dL) [opt_dk_2020]. Yet any increase in LDL cholesterol went with more heart attacks. A newer Danish group of 48,105 untreated people, examined from 2010 to 2018, had the lowest risk at 3.5 mmol/L [opt_dk_2026].
- *Low-risk adults, deaths from heart and vessel disease.* Among 36,375 people followed for a median of 26.8 years, such deaths were rarest below 100 mg/dL [opt_cooper]. After allowing for other risk factors, only the groups from 160 mg/dL up still differed [opt_cooper].

**Very low values.** In the Danish study, people below 1.8 mmol/L died more often than those in the band of 3.4 to 3.9 mmol/L [cmp_dk_low]. The authors say that illness may lower LDL cholesterol, rather than the reverse. Another study followed 96,043 people for 9 years. Bleeding in the brain was more common below 70 mg/dL than at 70 to 99 mg/dL [cmp_ich]. Both bands served only for comparison; they are not called optimal.

**Persons.**

- According to James O'Keefe (2004), 50 to 70 mg/dl is optimal [opt_okeefe]. He argues from hunter-gatherers, newborns, wild mammals and trials. He is Chief Medical Officer of Cardiotabs, which sells supplements ([his disclosure](https://pmc.ncbi.nlm.nih.gov/articles/PMC12826911/)).
- Michael Greger (18 February 2015) gives the same 50 to 70 and lists O'Keefe as a source [opt_greger]. This is not a second proof. He writes books.
- Caldwell Esselstyn (2008) names less than 80 mg/dL within his plant-based programme [opt_esselstyn]. He sells the book, read here through a summary without page number.

## What changes it

In this table the true value changes, not only the measurement.

| What | Direction | Row |
|---|---|---|
| Pregnancy | up, by 40% to 50% | [fx_pregnancy] |
| Underactive thyroid | up; thyroid hormone lowers it | [fx_thyroid_low] |
| Nephrotic syndrome, a kidney disease | up | [fx_nephrotic] |
| Chronic kidney disease, diabetes, HIV | up | [fx_diseases_us] |
| Steroids, some blood pressure and HIV medicines | up | [fx_medicines_up] |
| SGLT2 inhibitors, a group of diabetes medicines | slightly up | [fx_sglt2] |
| Years around menopause | up | [fx_menopause] |
| Overactive thyroid | down; treatment raises it | [fx_thyroid_high] |
| Acute heart attack | down within days | [fx_infarction] |
| Statins, the main cholesterol medicines | down | [fx_statin] |
| One hormone combination used after menopause | down | [fx_hormones] |
| Red yeast rice, a supplement | down | [fx_red_yeast_rice] |
| Exercise training | slightly down | [fx_exercise] |
| Some variants of PCSK9, a gene that influences LDL cholesterol; found in 2.6 percent of black people in one US study | down | [fx_pcsk9_ancestry] |
| Another PCSK9 variant, found in 3.2 percent of white people in the same study | down | [fx_pcsk9_white] |

**Pregnancy.** In healthy pregnant women in Beijing the range moved from 1.26–3.80 mmol/L in the first trimester [ri_preg_1] to 1.93–5.90 mmol/L in the third [ri_preg_3].

**Altitude** is unclear. One study found higher values in highlanders, but the difference was not significant after correction for age, sex and altitude [fx_altitude_up]. Another found low averages in a high town [fx_altitude_down].

**The sample or the measurement.** After a usual meal the level in the blood is briefly lower, by about 0.2 mmol/L [fx_meal]. This is real, but only because drinking dilutes the blood. High triglycerides disturb only the calculation. In people with diabetes it read too low, by more than 10% when triglycerides were 200 to 400 mg/dL [fx_friedewald]. Direct methods can err up or down [fx_direct_assays].

## Disagreements

| Question | One side | Other side | Reason |
|---|---|---|---|
| Upper end of usual | China: 3.15 mmol/L (122) [ri_cn_fan], 3.77 mmol/L (146) [ri_cn_yang] | Turkish men: 4.98 mmol/L (193) [ri_tr_m] | The first Chinese study excluded high values beforehand; the rest is not known |
| Start of the mild step | Europe: 3 mmol/L (115) [eas_flag] | US: 130 mg/dL (3.4) [us_borderline]; China: 3.4 mmol/L (131) [cn_slight] | The European societies flag from the desirable level; the rest is not known |
| Goal at low risk | US: below 100 mg/dL (2.6) [acc_goal_low]; Europe: below 116 mg/dL (3.0) [esc_116] | China: below 3.4 mmol/L (131) [cn_goal_low] | Not known |
| Goal at high risk | Europe and US: below 70 mg/dL (1.8) [esc_70] [acc_goal_70] | China: below 2.6 mmol/L (101) [cn_goal_mid] | The risk classes differ; the rest is not known |
| Goal with known disease | Europe and, at very high risk, US: below 55 mg/dL (1.4) [esc_55] [acc_goal_55] | US, not at very high risk: below 70 mg/dL (1.8) [acc_goal_ascvd], with below 55 mg/dL (1.4) only optional [acc_goal_ascvd_opt]; China: below 1.8 mmol/L (70) [cn_goal_very_high], and below 1.4 mmol/L (54) only at ultra-high risk [cn_goal_ultra]; NICE: 2.0 mmol/L or less (77) [nice_goal_2] | The US and China each split these people into two classes, Europe does not; NICE says that its goal rests on cost-effectiveness |
| Inherited form, adults | US: 190 mg/dL (4.9) [acc_190] | China: 180 mg/dl (4.7) [cn_fh_adult] | The Chinese authors refer to levels in the Chinese population |
| Inherited form, children | Europe: above 4.5 mmol/L (175) without a family history [eas_child_45], above 3.5 mmol/L (135) with one [eas_child_35], above 3.0 mmol/L (115) with a proven gene change in a parent [eas_child_30] | China: from 3.6 mmol/L (140), only with an affected close relative [cn_fh_child] | Not known |
| Double form | NICE (2008): 13 mmol/l (503) for adults [nice_hofh_adult], 11 mmol/l (425) for children [nice_hofh_child]; European consensus of 2016, taken from a European statement of 2014: 13 mmol/L (500) [eas_danger_hofh] | European society (2023): 10 mmol/L (400) at any age [eas_hofh] | The European group saw proven cases below the old limit |
| Optimal: bodies and study | MedlinePlus: below 100 mg/dL (2.6) [us_optimal]; China: below 2.6 mmol/L (101) [cn_ideal] | Denmark: 140 mg/dL (3.6) [opt_dk_2020] | The bodies speak of artery disease, the study counts all deaths |
| Optimal: bodies and person | MedlinePlus: below 100 mg/dL (2.6) [us_optimal]; China: below 2.6 mmol/L (101) [cn_ideal] | O'Keefe: 50 to 70 mg/dl (1.3 to 1.8) [opt_okeefe] | Not known |
| Optimal: person and study | O'Keefe: 50 to 70 mg/dl (1.3 to 1.8) [opt_okeefe] | Denmark: 140 mg/dL (3.6) [opt_dk_2020] | One looks at artery disease, the other at all deaths |
| Optimal: two studies | Low-risk adults: below 100 mg/dL (2.6) [opt_cooper] | Denmark: 140 mg/dL (3.6) [opt_dk_2020] | One counts deaths from heart and vessel disease, the other all deaths |
| Optimal: two persons | O'Keefe: 50 to 70 mg/dl (1.3 to 1.8) [opt_okeefe] | Esselstyn: below 80 mg/dL (2.1) [opt_esselstyn] | Not known |

Greger's equal value to O'Keefe's is a copy, so it is not counted as agreement.

## What is not known

- Whether a low value itself harms untreated people, or is only a sign of illness.
- Which value is best over a whole life at low risk. We found no trial of this.
- Usual ranges by ancestry, measured in the same way.
- How altitude acts.
- What the coming WHO guidelines will say.

## Searches

We searched PubMed and the web for world, European, US and Chinese sources, six times in Chinese. Details are in `rows.json`. Some originals could not be read: the US table of 2001, the 2026 US guideline, the European guidelines, the British Simon Broome criteria, and two Chinese texts of 2024, on primary care and on the double form.
