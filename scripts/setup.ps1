# One-command setup on Windows PowerShell. Mock data, paper only.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
python -m venv apps/api/.venv
apps/api/.venv/Scripts/python.exe -m pip install -r apps/api/requirements.txt
Set-Location apps/api
.venv/Scripts/python.exe -m app.cli init-db
Write-Host "Done. Try: cd apps/api; .venv\Scripts\python.exe -m app.cli signal"
