# Biohackit / Biomarkers Range — Knowledge Base v0.3
Handoff for Claude Code — 2027-01-02. Private research package, not a medical reference database release.

## Start here (reading order)
1. pipeline/Biohackit_Reference_Range_Pipeline_Architecture_v0.1.md — current architecture and implementation backlog.
2. Biohackit_Biomarker_Ranges_KnowledgeBase_v0.2.md — international harmonization, scientific background and 20 priority biomarkers.
3. Biohackit_Heterogeneity_Methods_Literature_Addendum_v0.1.md and Biohackit_RI_Benchmark_Research_Concept_v0.1.md — methods and research protocol.
4. stratification/Biohackit_RI_Software_and_Demographic_Coverage_v0.1.md — reusable models, datasets and demographic coverage.
5. software_audit/Biohackit_Reference_Interval_Software_Audit_v0.1.md — repository screening and preliminary endpoint comparisons.
6. pipeline/source_registry.csv, policy_proposal.json, AI4L_Consensus_Dossier_Contract_v0.1.md — source backlog, proposed rules, AI audit contract.
7. pipeline/prototype/README.md — reproducible staging build and example query.

## Maintainer instructions for Claude
Treat the existing GitHub catalog at https://github.com/hackingbiology/biomarkers-range as an initial prototype, not an architectural constraint. Review current repository instructions and compare its revision with the pinned snapshot 47a33850689ae41e9a2c725d056ebe9542bebf21. Use the existing assets where useful, but the newer project requirements take precedence as a proposed design. Do not push changes or publish third-party data without approval. Preserve existing source provenance and versioning; do not silently change semantics.

The central deliverable is a structured, versioned, deterministic, explainable database (SQLite, portable canonical evidence files and release manifest), not a new service API. Rebuild offline from pinned source inputs; separate stochastic AI discovery/review and consensus from deterministic verification/selection. Reuse verified, transferable harmonized intervals in their exact scope, rather than recalculate gratuitously. Distinguish reference intervals, population percentiles, clinical decision limits, therapeutic targets and outcome associations. Retain all competing evidence; when evidence is inadequate or conflicting, abstain or show conditional alternatives.

Do not reintroduce a proprietary heterogeneity index. Compare the published Lahti, SDR, Bias Ratio, Haeckel and other methods in their respective estimands, using proper inputs and external validation; choose no winner in advance. Keep demographic stratification (age, sex, conditions) justified by evidence, not automatically applied; ethnicity/ancestry research only by default, not correction by proxy. Preserve source-specific licenses and evidence lineage. AI agreement is not scientific proof. This handoff is a design and research checkpoint, not clinical validation.

## What has actually been done
- 1,159 candidate repositories screened, 1,008 downloaded; NOT 500 manually validated independent medical software products.
- Parsed labNorm demographic coverage: strict 14/20 Clalit (one limited ACR), 11/20 UKBB, with glucose and CRP proxies excluded.
- Staging database containing 1,422 record claims, 600 classified as RI, 573 population percentile rows, 46 decision limits. 325 candidates across the priority roster, no clinical interval selected. Two builds identical byte-for-byte; schema integrity and foreign keys tested.
- 32-source registry, policy proposal, reproducibility scripts, exploratory pilots, and AI4L dossier contract.
- No GitHub modifications or running monthly agentic update; methods benchmark not complete. Rule implementation and clinical reviews remain to do.

## Data handling and archive notes
The staging database is included solely for private inspection and reproducibility. Do not commit it or redistributed third-party datasets to a public repo until source rights/permissions are confirmed. The prototype downloads original pinned inputs on demand; data licenses are distinct from software licenses. Other CSVs are research-derived summaries/audit outputs with provenance limitations described in their accompanying documents. No patient data.
The superseded initial KB v0.1 is intentionally excluded (contained an abandoned custom indicator); current KB v0.2, addendum and architecture carry the current decisions. References to old drafts are historical. The nested prototype ZIP and Python bytecode caches are excluded; their substantive source files are included directly. The package manifest stores SHA-256 digests of each included file. No new clinical recommendations or model runs were made in packaging.
