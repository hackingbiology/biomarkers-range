# Biohack.it — International Reference Interval Partitioning Benchmark
Version 0.1 — 2027-01-02. Research concept, complementary to Biohackit_Biomarker_Ranges_KnowledgeBase_v0.2.md. Not a completed systematic review, preregistration or clinical recommendation.

## Prior art and novelty (provisional)
- Harris & Boyd (1990), DOI 10.1093/clinchem/36.2.265: statistical partitioning criteria and simulations.
- Lahti (2004), DOI 10.1515/CCLM.2004.123: explicitly compares four existing methods, including Sinton and Ichihara–Kawai; warns that differences in overall distributions need not track differences in endpoints. A direct prior-art precedent; no claim that comparative research is new.
- Lahti et al. (2004), DOI 10.1080/00365510410006027: explicitly compares Harris–Boyd and Lahti on ALP, CK, GGT from four NORIP countries (Denmark, Finland, Norway, Sweden). Direct geographic precedent.
- Lahti et al. (2002), PMID 11805016; non-Gaussian extension 2004 DOI 10.1373/clinchem.2003.027953.
- Gellerstedt–Petersen (2007), DOI 10.1515/CCLM.2007.192: cluster-based partitioning for several populations.
- Ichihara et al. (2017), DOI 10.1016/j.cca.2016.09.016: 13,386 adults, 12 countries, 50 analytes; common protocol, analytical alignment, parametric/nonparametric derivation, LAVE, sources of variation. Not demonstrated to be a comprehensive benchmark of all partitioning criteria.
- Haeckel, Wosniok & Arzideh (2016), DOI 10.1515/labmed-2016-0002: equivalence margins for endpoint comparison and transferability; analytical assumptions must be explicit.
- Omuse et al. (2020), DOI 10.1371/journal.pone.0235234: SDR and lower/upper bias ratio compared/combined with reporting-unit guard; consult correction DOI 10.1371/journal.pone.0315969 before reproducing.
- Ghana study (2022), DOI 10.1515/cclm-2022-0293: reports 0.375 BR too sensitive for sex/age and uses 0.57. This is a valuable threshold-sensitivity comparator, NOT an internationally validated geographical cutoff.
- Review (2023), DOI 10.1080/10408363.2023.2195496: names Harris–Boyd, Lahti, Fraser, nested-ANOVA Ichihara among partitioning methods; retrieve and verify original Fraser method.
- Böhm et al. (2025), DOI 10.1515/labmed-2025-0210: evaluates rpart age/sex partitioning using three routine analytes and CALIPER partitions, with Harris–Boyd comparison. Different task; optional modern comparator.
Targeted searches as of date above used reference interval partitioning, comparisons, simulations, multicountry, Lahti, Harris–Boyd, SDR, bias ratio, Haeckel; no comprehensive modern head-to-head international benchmark covering all these approaches identified. Negative finding is provisional, not proof of absence. Conduct documented systematic search in bibliographic databases, forward/backward citations, conference abstracts and preprints, with two reviewers where feasible, before asserting novelty.

## Research question
Given identical quality-controlled reference datasets, how do published methods for pooling/partitioning reference intervals perform for lower and upper limits across geographical and demographic subpopulations? Do methods agree, and does agreement correspond to independent validation? Distinguish population stratification, range transferability and clinical thresholds; they are not interchangeable. The project is not establishing longevity targets or diagnosing disease.

## Proposed methods
Reproduce published formulations and thresholds as written: original Sinton, Ichihara–Kawai, Harris–Boyd, Lahti Gaussian/non-Gaussian including unequal prevalence, modern SDR, BR_LL and BR_UL, combined SDR/BR/RU criteria, Haeckel endpoint equivalence and Gellerstedt–Petersen for multi-group clustering; evaluate Fraser if distinct and fully specified. Consider classical significance tests as negative/legacy controls and rpart only in a separate continuous-age/sex analysis. No bespoke heterogeneity index. Keep lower/upper outputs separate, record ambiguous/not-applicable states and study-specific threshold variants (0.375 vs 0.57 BR, etc.). Do not conflate transferability margins with tail-coverage criteria. Full formulas and numerical reproduction tests needed before benchmark.

## Proposed design
1. Systematic evidence map and preregister protocol, endpoints, eligibility, missing-data handling, strata and comparisons before looking at held-out outcomes.
2. Simulation with known distributions (different locations/scales/skewness, outliers, subgroup sizes/prevalence, analytical biases, multiple groups, sample sizes). Test numerical reproducibility, stability, correct detection of known scenario under each method's estimand.
3. Identical participant-level real data, ideally IFCC harmonized multinational study, then independently selected cohorts from USA, Europe, China and other regions. First use only analytes with compatible measurement/units/sampling methods; adjust or stratify for age, sex, BMI and other prespecified covariates as justified. Country is not a biological proxy; distinguish laboratory, method, recruitment, demographic and residual regional effects. Compare crude vs adjusted where possible; missing metadata limits conclusions.
4. Evaluate independent holdout tail coverage below and above pooled or stratified RI (nominal 2.5% each for central 95% RI), confidence intervals, unnecessary splits vs missed relevant differences in simulation, calibration across subgroup and bootstrap stability; report coverage tradeoffs with Haeckel analytical-equivalence criterion separately. Agreement (raw agreement, kappa with prevalence caveat) and disagreement tables are secondary, not gold standard. Use train/test splits and leave-one-cohort-out where feasible, preserve survey design for NHANES.
5. External validation: compare decisions on held-out populations; flag unsupported generalizations. Do not select winner from pilot or force single universal algorithm. If different methods solve distinct questions, present separate recommendations.
6. Extend to 20 biomarkers already selected plus advanced/control panel as available. Mark one-sided/non-RI analytes separately; no attempt to calculate clinical decision limits from healthy distributions.

## Data candidates and access
- IFCC global harmonized participant-level data: request from authors/IFCC, access and data-use terms not verified.
- NORIP: request original data and code; access not established.
- Kenya: DOI 10.5061/dryad.nvx0k6dns; listed CC0 in NLM catalogue; download not completed (login required in prior attempt). Verify revised paper/data.
- NHANES USA: public lab and demographic files https://wwwn.cdc.gov/nchs/nhanes/search/datapage.aspx?Component=Laboratory ; survey sample, not automatically a healthy reference cohort; harmonize cycles and select defined reference sample. Restricted geography not accessible without approval.
- Chinese/European cohorts: request raw reference cohort datasets from relevant authors; published endpoints alone support limited sensitivity analyses, not full authentic SDR/BR/tail benchmarking.
- Current China–Turkey pilot: 10 analytes, 16 comparisons from published endpoints; conditional Lahti/Haeckel only, not authentic SDR/BR, not confirmatory.

## Outputs
Open-source tested implementation (Python/R), machine-readable source and assumptions registry, synthetic fixtures, publicly redistributable or permitted derived results, reproducible benchmark paper, methods/decision atlas for each biomarker/population, preregistration and independent reproduction. Candidate journals: Clinical Chemistry and Laboratory Medicine, Clinica Chimica Acta, Clinical Chemistry; publication and novelty not guaranteed. Seek method-author feedback and collaboration (IFCC C-RIDL, DGKL, NORIP, EFLM, biostatistical and clinical-laboratory expertise); no claim of endorsement. The benchmark can have utility beyond Biohack.it and can inform harmonization without asserting health/longevity efficacy.
