# Runs Northwind's systems on this computer. Works with the make that macOS ships (3.81).
#
#   make build    seed the data, start the ticket API and install the workflow
#   make clean    stop the API and delete the data and drafts
#
# Options: PORT=8081 for another API port, PYTHON=/path/to/python to choose the interpreter.

PORT ?= 8080
# python3 if it is new enough, otherwise the newest versioned one. macOS ships 3.9, which is too old.
PYTHON ?= $(shell for p in python3 python3.14 python3.13 python3.12 python3.11; do \
	$$p -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null && { echo $$p; break; }; done)

API_ENV := mock-ticketing-src/.venv
WORKFLOW_ENV := build/workflow/.venv
PID := .run/api.pid
LOG := .run/api.log
HEALTHY := curl -s -f -o /dev/null --noproxy '*' --max-time 2 http://localhost:$(PORT)/healthz
# True only if the recorded process is still our API, since process ids get reused.
RUNNING := { test -f $(PID) && ps -p "$$(cat $(PID))" -o command= | grep -q 'uvicorn app.main:app'; }

.PHONY: help build seed start stop clean clean-all check-python

help:
	@echo "make build      Seed the data, start the ticket API and install the workflow"
	@echo "make stop       Stop the API and keep the data"
	@echo "make clean      Stop the API and delete the data and drafts"
	@echo "make clean-all  The same, and delete the Python environments"

# The API comes first, so it is usable even if the workflow's larger download fails.
build: start $(WORKFLOW_ENV)/.installed
	@echo
	@echo "Ready. Ticket API: http://localhost:$(PORT)/docs (log: $(LOG))"
	@echo "Next: northwind-example/simulate-locally.md or build/workflow/README.md"

# Keeps existing data, so running build again never undoes your work. traps.json is written last.
seed: check-python
	@if test -f seed-data/out/erp.db && test -f seed-data/out/answer_key/traps.json; then \
		echo "Keeping the data in seed-data/out. To reset it: make clean build"; \
	else "$(PYTHON)" seed-data/generate.py; fi

start: seed $(API_ENV)/.installed
	@mkdir -p .run; \
	if $(RUNNING); then \
		$(HEALTHY) && { echo "The ticket API is already running"; exit 0; }; \
		echo "The ticket API is running but not answering on port $(PORT). Run: make stop"; exit 1; \
	fi; \
	if $(HEALTHY); then \
		echo "Port $(PORT) is used by an API that make did not start. Stop it with Ctrl+C in its terminal, or add PORT=8081"; exit 1; \
	fi; \
	TICKETS_SQLITE=seed-data/out/tickets.db nohup $(API_ENV)/bin/python -m uvicorn app.main:app \
		--app-dir mock-ticketing-src --port $(PORT) >$(LOG) 2>&1 </dev/null & \
	echo $$! >$(PID); \
	for i in $$(seq 60); do \
		sleep 0.5; \
		$(RUNNING) || break; \
		$(HEALTHY) && { echo "Started the ticket API"; exit 0; }; \
	done; \
	echo "The ticket API did not start:"; cat $(LOG); exit 1

stop:
	@if $(RUNNING); then \
		kill "$$(cat $(PID))"; \
		for i in $$(seq 20); do $(RUNNING) || break; sleep 0.5; done; \
		if $(RUNNING); then echo "The ticket API is still running, process $$(cat $(PID))"; exit 1; fi; \
		echo "Stopped the ticket API"; \
	fi

# Fixed paths, so no variable can point a delete elsewhere. Keeps the Python environments, which are
# slow to download again.
clean: stop
	rm -rf seed-data/out build/workflow/state .run
	@if $(HEALTHY); then echo "Still running: an API on port $(PORT) that make did not start"; fi

clean-all: clean
	rm -rf mock-ticketing-src/.venv build/workflow/.venv

check-python:
	@"$(PYTHON)" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || \
		{ echo "Python 3.11 or later is needed. Install it, or add PYTHON=/path/to/python"; exit 1; }

# pip downloads nothing when an environment made by hand already has the packages.
define install
	@test -x $(@D)/bin/python && $(@D)/bin/python -c 'import sys; sys.exit(sys.version_info < (3, 11))' || \
		{ $(MAKE) -s check-python && "$(PYTHON)" -m venv --clear $(@D); }
	@echo "Checking packages in $(@D)"
	@$(@D)/bin/python -m pip install -q --disable-pip-version-check -r $< $(1)
	@touch $@
endef

# openpyxl is for updating the tracker in the local guide.
$(API_ENV)/.installed: mock-ticketing-src/requirements.txt
	$(call install,openpyxl)

$(WORKFLOW_ENV)/.installed: build/workflow/requirements-dev.txt build/workflow/requirements.txt
	$(call install)
