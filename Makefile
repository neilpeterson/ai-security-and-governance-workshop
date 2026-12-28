# Runs Northwind's systems on Azure. Works with the make that macOS ships (3.81).
#
#   make build    deploy the systems and the agent's services, load the data and install the workflow
#   make reset    put Northwind's data back as it was, and delete the workflow's drafts
#   make test     run every test; needs no Azure
#
# Options: IP=203.0.113.7 if yours can't be detected, RG=name and LOCATION=region to deploy elsewhere,
# PYTHON=/path/to/python to choose the interpreter, AI=false to leave out Foundry, its models and search.
# AI_LOCATION, AI_PUBLIC_ACCESS, MODEL_CAPACITY, APP_SERVICE_SKU and REGIONAL_NAME_SUFFIX are explained in
# workshop/run/1-deploy-azure.md.

RG ?= rg-ai-mock-source-msft-lab
LOCATION ?= westus3
IP ?= $(shell curl -s -f --max-time 10 https://api.ipify.org)
# python3 if it is new enough, otherwise the newest versioned one. macOS ships 3.9, which is too old.
PYTHON ?= $(shell for p in python3 python3.14 python3.13 python3.12 python3.11; do \
	$$p -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null && { echo $$p; break; }; done)

WORKFLOW_ENV := build/workflow/.venv
RUN := $(CURDIR)/$(WORKFLOW_ENV)/bin/python -m unittest discover

.PHONY: help build deploy reset test check-python

help:
	@echo "make build   Deploy Northwind's systems and the agent's services, load the data and install the workflow"
	@echo "make reset   Put Northwind's data back as it was, and delete the workflow's drafts"
	@echo "make test    Run every test; needs no Azure"

build: $(WORKFLOW_ENV)/.installed deploy
	@echo "Next: workshop/run/2-work-it-by-hand.md or workshop/run/3-run-the-agent-locally.md"

# Safe to repeat: SQL rows that are already loaded are left alone.
deploy:
	./bicep-deployments/deploy.sh "$(IP)" "$(RG)" "$(LOCATION)"

# The drafts go too, because a ticket with a draft never starts again.
reset:
	SEED_RESET=true ./bicep-deployments/deploy.sh "$(IP)" "$(RG)" "$(LOCATION)"
	rm -rf build/workflow/state

test: $(WORKFLOW_ENV)/.installed
	cd seed-data && $(RUN) tests
	cd mock-ticketing-src && $(RUN) -t . tests
	cd build/workflow && $(RUN) -t . tests

check-python:
	@"$(PYTHON)" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || \
		{ echo "Python 3.11 or later is needed. Install it, or add PYTHON=/path/to/python"; exit 1; }

$(WORKFLOW_ENV)/.installed: build/workflow/requirements-dev.txt build/workflow/requirements-host.txt build/workflow/requirements.txt
	@test -x $(@D)/bin/python && $(@D)/bin/python -c 'import sys; sys.exit(sys.version_info < (3, 11))' || \
		{ $(MAKE) -s check-python && "$(PYTHON)" -m venv --clear $(@D); }
	@echo "Checking packages in $(@D)"
	@$(@D)/bin/python -m pip install -q --disable-pip-version-check -r $<
	@touch $@
