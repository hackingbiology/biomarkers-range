# Reference range evidence staging — runnable proof of concept
Research-only; no clinical range is selected. This is not a PR or final database release. Build from public pinned inputs; do not redistribute the resulting data until third-party terms and source rights are checked.
Python 3.11+ standard library, SQLite. No external model or network during build.

    curl -fL 'https://raw.githubusercontent.com/hackingbiology/biomarkers-range/47a33850689ae41e9a2c725d056ebe9542bebf21/catalog/catalog.json' -o catalog.json
    curl -fL 'https://raw.githubusercontent.com/caraulani/lab-reference-ranges/4fda6882f47343fb9df2f34bf77a6a69262f642e/data/ranges.csv' -o lifefrom.csv
    python build_evidence.py catalog.json lifefrom.csv evidence.sqlite report.json
    python build_evidence.py catalog.json lifefrom.csv evidence2.sqlite report2.json
    cmp evidence.sqlite evidence2.sqlite
    python explain.py evidence.sqlite ferritin

Hashes enforced by code. Pinned upstream claims CC BY 4.0 with underlying sources distinct; LifeFrom attribution / source terms pending. Data not bundled into public code archive; private staging database available separately for inspection only. No raw third-party quotes exported. Source records are not independent studies. Unmapped nonpriority LifeFrom measure IDs are namespace-isolated; priority crosswalk remains candidate, not clinical equivalence. Numeric age boundaries preserved with unknown operators. No real clinical selection, no AI runs, no statistical benchmark implementation in this prototype.
Queries:
    SELECT artifact_id,kind,count(*) FROM evidence GROUP BY 1,2;
    SELECT * FROM evaluation WHERE measure_id='ferritin';
    SELECT e.original_locator,e.kind,e.low,e.high,e.unit,e.sex,e.age_from,e.age_to,s.url,e.reasons_json
    FROM candidate c JOIN evaluation d ON d.id=c.evaluation_id JOIN evidence e ON e.id=c.evidence_id JOIN source s ON s.id=e.source_id
    WHERE d.measure_id='ferritin' ORDER BY e.artifact_id,e.original_locator;
staging_report.json captures observed counts, logical table hashes and SQLite hash. Stable content IDs are version-specific; cross-release stable logical ID and lineage need implementation. Prototype age, sex, method and context are not sufficient for medical matching. Non-RI evidence retains original kinds; source claims not taken as facts. All evaluations intentionally abstain. No source-specific clinical numeric reference inference is attempted.
