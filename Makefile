.PHONY: all imports sources catalog eu check news

all: imports sources catalog   ## everything again, from the published sources

imports:   ## other projects, at their fixed version
	python3 scripts/fetch.py
sources:   ## every source of ours downloaded again, every number extracted again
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
eu:        ## the European Union, taken again from the documents
	python3 scripts/eu.py --fetch
check:     ## what CI runs
	python3 scripts/units.py && python3 scripts/build.py --check && python3 scripts/inventory.py --check && python3 scripts/eu.py --check && python3 scripts/site.py --check && python3 scripts/table.py --check && python3 scripts/overview.py --check && python3 scripts/evipedia.py --check && python3 scripts/diseases.py --check && python3 scripts/stages.py --check && python3 scripts/roadmap.py --check && python3 scripts/market.py --check
news:      ## newer versions of the projects we import
	python3 scripts/fetch.py --news
