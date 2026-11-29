# Arranca Belo Pulso + Mesa localmente en http://127.0.0.1:8000 (API + PWA)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$tmpDir = Join-Path $root '.cache\tmp'
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$env:PYTHONPATH = $root
$env:TEMP = $tmpDir
$env:TMP = $tmpDir
Set-Location $root
Write-Host "Iniciando Belo Pulso + Mesa en http://127.0.0.1:8000 ..." -ForegroundColor Cyan
& "$root\.venv\Scripts\uvicorn.exe" backend.main:app --host 127.0.0.1 --port 8000
