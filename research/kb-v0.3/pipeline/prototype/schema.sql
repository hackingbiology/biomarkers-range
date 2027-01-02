PRAGMA foreign_keys=ON;
CREATE TABLE manifest (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE artifact (
 id TEXT PRIMARY KEY, url TEXT NOT NULL, sha256 TEXT NOT NULL CHECK(length(sha256)=64),
 licence_claim TEXT NOT NULL, redistribution_status TEXT NOT NULL, version TEXT NOT NULL
);
CREATE TABLE source (
 id TEXT PRIMARY KEY, issuer TEXT, url TEXT, title TEXT, version TEXT, country_raw TEXT, type_raw TEXT
);
CREATE TABLE measure (
 id TEXT PRIMARY KEY, label TEXT, canonical_loinc TEXT, canonical_unit TEXT
);
CREATE TABLE evidence (
 id TEXT PRIMARY KEY, artifact_id TEXT NOT NULL REFERENCES artifact(id),
 source_id TEXT NOT NULL REFERENCES source(id),
 measure_id TEXT NOT NULL REFERENCES measure(id), original_measure TEXT NOT NULL,
 original_locator TEXT NOT NULL, raw_row_sha256 TEXT NOT NULL,
 kind TEXT NOT NULL, source_kind TEXT NOT NULL,
 low TEXT, high TEXT, unit TEXT, low_included INTEGER, high_included INTEGER,
 low_common TEXT, high_common TEXT, unit_common TEXT, conversion_basis TEXT,
 sex TEXT NOT NULL, sex_raw TEXT, age_from TEXT, age_to TEXT, age_unit TEXT, age_text TEXT,
 age_from_included INTEGER, age_to_included INTEGER,
 specimen TEXT, assay TEXT, descriptors_json TEXT NOT NULL, context_json TEXT NOT NULL,
 source_location TEXT, source_document_sha256 TEXT, population_n TEXT,
 q_low TEXT,q_high TEXT,
 review_status TEXT NOT NULL, source_status TEXT NOT NULL, reasons_json TEXT NOT NULL,
 CHECK(low_included IN(0,1) OR low_included IS NULL),
 CHECK(high_included IN(0,1) OR high_included IS NULL)
);
CREATE INDEX ev_measure_kind ON evidence(measure_id,kind);
CREATE TABLE evaluation (
 id TEXT PRIMARY KEY, measure_id TEXT NOT NULL REFERENCES measure(id), scope_json TEXT NOT NULL,
 policy_version TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN('not_evaluated','insufficient_evidence','conflict','selected')),
 selected_evidence_id TEXT REFERENCES evidence(id), reason_codes_json TEXT NOT NULL,
 CHECK((status='selected')=(selected_evidence_id IS NOT NULL))
);
CREATE TABLE candidate (
 evaluation_id TEXT REFERENCES evaluation(id), evidence_id TEXT REFERENCES evidence(id),
 disposition TEXT NOT NULL, reason_codes_json TEXT NOT NULL,
 PRIMARY KEY(evaluation_id,evidence_id)
);
