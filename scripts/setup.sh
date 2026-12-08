#!/usr/bin/env bash
# One-command setup on macOS/Linux. Mock data, paper only.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv apps/api/.venv
apps/api/.venv/bin/python -m pip install -r apps/api/requirements.txt
cd apps/api && .venv/bin/python -m app.cli init-db
echo "Done. Try: cd apps/api && .venv/bin/python -m app.cli signal"
