.PHONY: all fetch validate test build check diff explain dashboards export dossier legacy legacy-check imports sources catalog eu news
DATA ?= data
RELEASE ?= build/release

all: validate test build dashboards export   ## before a commit: everything again, offline

fetch:       ## network: imports at their commit, artifacts into .cache/. Never part of a build
	python3 scripts/fetch.py
	python3 scripts/migrate.py --fetch
	python3 scripts/extract.py fetch
validate:    ## schema and checks X1 to X12, offline
	python3 scripts/validate.py
test:        ## every test, on invented data
	python3 -m unittest discover -s tests
build:       ## the release in build/release: validate, runs of methods, decisions, coverage, database
	rm -f build/runs.jsonl build/decisions.jsonl build/coverage.json
	python3 scripts/validate.py
	python3 scripts/compare.py
	python3 scripts/decide.py
	python3 scripts/coverage.py
	python3 scripts/build_db.py --out $(RELEASE)
check: build   ## what CI runs: build twice and compare; every generated file is up to date
	python3 scripts/build_db.py --check-twice
	python3 scripts/migrate.py --check
	python3 scripts/compare.py --check
	python3 scripts/decide.py --check
	python3 scripts/coverage.py --check
	python3 scripts/dashboards.py --release $(RELEASE) --check
	python3 scripts/export_biohackit.py --release $(RELEASE) --check
	python3 scripts/leads.py --check
	python3 scripts/site.py --check
diff:        ## make diff PREVIOUS=<folder of an older release>
	python3 scripts/diff.py $(PREVIOUS) $(RELEASE) --out $(RELEASE)
explain:     ## make explain MEASURE=apob KIND=reference_interval REGION=EU SEX=female
	python3 scripts/explain.py $(MEASURE) --kind $(KIND) --region $(REGION) --sex $(SEX) --release $(RELEASE)
dashboards:  ## the pages under dash/, from the release
	python3 scripts/dashboards.py --release $(RELEASE)
export:      ## the file that biohack.it reads, under export/biohackit/
	python3 scripts/export_biohackit.py --release $(RELEASE)
dossier:     ## make dossier MARKER=apob
	python3 scripts/dossier.py $(MARKER) --release $(RELEASE)

# The first catalog, until DECISIONS D-21 is closed. The old names keep working.
legacy: imports catalog   ## the old catalog again, from the imports at their fixed version
imports:     ## other projects, at their fixed version (network)
	python3 scripts/fetch.py
sources:     ## every source of the old catalog downloaded again, every number found again (network)
	python3 scripts/sources.py
catalog:
	python3 scripts/build.py
	python3 scripts/inventory.py
	python3 scripts/eu.py
	python3 scripts/evipedia.py
	python3 scripts/diseases.py
	python3 scripts/stages.py
	python3 scripts/table.py
	python3 scripts/overview.py
	python3 scripts/roadmap.py
	python3 scripts/market.py
	python3 scripts/site.py
eu:          ## the European Union, taken again from the documents (network)
	python3 scripts/eu.py --fetch
legacy-check:   ## the checks of the old catalog
	python3 scripts/units.py && python3 scripts/build.py --check && python3 scripts/inventory.py --check && python3 scripts/eu.py --check && python3 scripts/site.py --check && python3 scripts/table.py --check && python3 scripts/overview.py --check && python3 scripts/evipedia.py --check && python3 scripts/diseases.py --check && python3 scripts/stages.py --check && python3 scripts/roadmap.py --check && python3 scripts/market.py --check
news:        ## newer versions of the projects we import (network)
	python3 scripts/fetch.py --news
