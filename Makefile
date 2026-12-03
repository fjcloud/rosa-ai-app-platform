.DEFAULT_GOAL := help
PYTHON ?= python3
.PHONY: help onboard docs serve test

help:
	@echo "make onboard  Check access to the assigned workshop environment."
	@echo "make docs     Build the workshop guide."
	@echo "make serve    Build and serve the guide on http://localhost:8443."
	@echo "make test     Run local regression checks."

onboard:
	bash scripts/onboard.sh

docs:
	npx --yes --package @antora/cli@3.1 --package @antora/site-generator@3.1 antora generate default-site.yml --clean
	touch www/.nojekyll

serve: docs
	python3 -m http.server 8443 --bind 127.0.0.1 --directory www

test:
	$(PYTHON) -m unittest discover -s e2e -p 'test_*.py'
	$(PYTHON) -m unittest discover -s examples/card-scout -p test_platform.py
