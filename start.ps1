param([string]$Dataset = "", [int]$Port = 8000)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if ($Dataset -ne "") {
    $env:AUDITFORGE_DATA = (Resolve-Path $Dataset).Path
} elseif (Test-Path "data\fabieworks.zip") {
    $env:AUDITFORGE_DATA = (Resolve-Path "data\fabieworks.zip").Path
} elseif (-not $env:AUDITFORGE_DATA -and -not (Test-Path ".env")) {
    throw "Place fabieworks.zip in data\ or run .\start.ps1 -Dataset C:\path\fabieworks.zip"
}
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Install Python 3.11–3.13 and retry." }
}
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
Write-Host "Open http://127.0.0.1:$Port. Local-only passwords: local-admin / local-client unless overridden."
& $python -m uvicorn app:app --host 127.0.0.1 --port $Port
