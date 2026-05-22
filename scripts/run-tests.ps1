# Roda todos os testes (Python + Frontend) sequencialmente.
# Uso: powershell -File scripts/run-tests.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "=== Backend (Python) ===" -ForegroundColor Cyan
$venv = Join-Path $Root ".venv"
$activate = Join-Path $venv "Scripts\Activate.ps1"
if (-not (Test-Path $activate)) {
    Write-Host "Criando venv em $venv..." -ForegroundColor Yellow
    python -m venv $venv
    & $activate
    pip install --upgrade pip
    pip install (Join-Path $Root "shared")
    pip install -e (Join-Path $Root "services/upload-orchestration")"[dev]"
    pip install -e (Join-Path $Root "services/processing")"[dev]"
    pip install -e (Join-Path $Root "services/reports")"[dev]"
    pip install -e (Join-Path $Root "services/api-gateway")"[dev]"
} else {
    & $activate
}

$services = @("upload-orchestration", "processing", "reports", "api-gateway")
foreach ($s in $services) {
    Write-Host "--- $s ---" -ForegroundColor Green
    Push-Location (Join-Path $Root "services/$s")
    python -m pytest -q
    Pop-Location
}

Write-Host "=== Frontend (Vitest) ===" -ForegroundColor Cyan
Push-Location (Join-Path $Root "frontend")
npm run test
Pop-Location

Write-Host "Tudo verde." -ForegroundColor Green
