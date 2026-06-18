PYTHON ?= python3
VENV   ?= .venv
BIN     = $(VENV)/bin
PKG     = roshan_alefba_mcp
IMAGE  ?= roshan-alefba-mcp:0.2.0

.DEFAULT_GOAL := help

.PHONY: help
help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| sort \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

$(VENV):
	$(PYTHON) -m venv $(VENV)

.PHONY: install
install: $(VENV)
	$(BIN)/pip install -e .

.PHONY: dev
dev: $(VENV)
	$(BIN)/pip install -e ".[dev]"

.PHONY: lint
lint:
	$(BIN)/ruff check src tests

.PHONY: fmt
fmt:
	$(BIN)/ruff format src tests
	$(BIN)/ruff check --fix src tests

.PHONY: test
test:
	$(BIN)/pytest -q

.PHONY: smoke
smoke:
	$(BIN)/python scripts/smoke_test.py

.PHONY: run
run:
	$(BIN)/python -m $(PKG) --transport stdio

.PHONY: run-http
run-http:
	$(BIN)/python -m $(PKG) --transport streamable-http

.PHONY: docker-build
docker-build:
	docker build -t $(IMAGE) .

.PHONY: docker-run
docker-run:
	docker run --rm -p 8000:8000 \
		-e ROSHAN_ALEFBA_BASE_URL -e ROSHAN_ALEFBA_TOKEN \
		$(IMAGE)
