# Validation script for ERPNext AI Assistant MVP
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

Write-Host "=== Backend validation ===" -ForegroundColor Cyan
Push-Location "$root\backend"
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .\.venv\Scripts\Activate.ps1
pip install -q -r requirements.txt
python -c "from app.main import app; print('Backend import OK')"
Pop-Location

Write-Host "=== Frontend validation ===" -ForegroundColor Cyan
Push-Location "$root\frontend"
if (-not (Test-Path "node_modules")) {
    npm install
}
npm run build
Pop-Location

Write-Host "=== All checks passed ===" -ForegroundColor Green
