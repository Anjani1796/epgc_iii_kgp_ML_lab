.PHONY: up down seed ingest test eval demo-local install backend-dev frontend-dev health reset venv

ROOT := $(shell pwd)
VENV := $(ROOT)/.venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
export PYTHONPATH := $(ROOT)/backend

venv:
	python3 -m venv $(VENV)
	$(PIP) install -U pip
	$(PIP) install -r backend/requirements.txt

install: venv
	cd frontend && npm install

up:
	docker compose up -d --build

down:
	docker compose down

demo-local: install
	@test -f .env || cp .env.example .env
	$(PY) scripts/seed.py
	$(PY) scripts/ingest.py
	@echo "Run: make backend-dev   and   make frontend-dev"

seed:
	$(PY) scripts/seed.py

ingest:
	$(PY) scripts/ingest.py

test:
	cd backend && $(PY) -m pytest -q

eval:
	$(PY) scripts/evaluate.py

backend-dev:
	cd backend && $(PY) -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend-dev:
	cd frontend && npm run dev

health:
	curl -sf http://localhost:8000/health/live && echo
	curl -sf http://localhost:8000/health/ready && echo

reset:
	rm -rf backend/storage/app.db backend/storage/bronze/* backend/storage/quarantine/* data/raw/*
	@echo "Local storage cleared. Run make seed && make ingest"
