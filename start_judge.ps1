param([ValidateRange(1024,65535)][int]$Port=8002,[switch]$TrainingWrites)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:AUDITFORGE_JUDGE_MODE='1'
$env:AUDITFORGE_JUDGE_WRITE=if($TrainingWrites){'1'}else{'0'}
$env:AUDITFORGE_STATE=Join-Path $PSScriptRoot 'private-judge'
$env:AUDITFORGE_ALLOW_AI='0'
$env:AUDITFORGE_PRODUCTION='0'
$env:AUDITFORGE_SECRET=([Guid]::NewGuid().ToString('N')+[Guid]::NewGuid().ToString('N'))
Write-Host "Synthetic judge sandbox on http://127.0.0.1:$Port (loopback only)."
if($TrainingWrites){Write-Host 'Local shared training mode: do not enter real records.'}
& .\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port $Port
