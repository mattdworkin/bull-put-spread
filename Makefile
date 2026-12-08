# Bull put spread timing tool. Mock data, paper only.
PY := apps/api/.venv/bin/python
ifeq ($(OS),Windows_NT)
PY := apps/api/.venv/Scripts/python.exe
endif

.PHONY: setup signal scan candidates positions test api web
setup: ## one-command setup (venv + deps; SQLite by default, no Docker needed)
	python3 -m venv apps/api/.venv || python -m venv apps/api/.venv
	$(PY) -m pip install -r apps/api/requirements.txt
	cd apps/api && ../../$(PY) -m app.cli init-db

signal: ## entry verdict from a fresh scan
	cd apps/api && ../../$(PY) -m app.cli signal
scan:
	cd apps/api && ../../$(PY) -m app.cli scan
candidates:
	cd apps/api && ../../$(PY) -m app.cli candidates
positions: ## open paper positions + exit signals
	cd apps/api && ../../$(PY) -m app.cli positions
test:
	cd apps/api && ../../$(PY) -m pytest -q
api: ## optional FastAPI dashboard backend
	cd apps/api && ../../$(PY) -m uvicorn app.main:app --reload
web: ## optional Next.js dashboard (needs npm install first)
	npm run web:dev
