# run.ps1 - one command to prepare data (if needed) and start the app.
# Usage: .\run.ps1 [-Port 8000]
param([int]$Port = 8000)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "Virtual environment not found. Creating .venv and installing requirements..."
    python -m venv .venv
    & $py -m pip install --upgrade pip
    & $py -m pip install -r requirements.txt
}

if (-not (Test-Path (Join-Path $root "data_build\cube.zarr"))) {
    Write-Host "Preparing data (first run)..."
    & $py scripts\prepare_data.py
}

Write-Host "Starting app on http://127.0.0.1:$Port"
& $py -m uvicorn api.main:app --host 127.0.0.1 --port $Port