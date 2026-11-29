# test.ps1 - run the full test suite: Python (pytest) + JavaScript (vitest).
# Usage: .\test.ps1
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

if (-not (Test-Path (Join-Path $root "node_modules"))) {
    Write-Host "Installing JavaScript dependencies..."
    npm install
}

Write-Host "=== Python tests (pytest) ==="
& $py -m pytest -v
$pyExit = $LASTEXITCODE

Write-Host "=== JavaScript tests (vitest) ==="
npx vitest run
$jsExit = $LASTEXITCODE

if ($pyExit -ne 0 -or $jsExit -ne 0) {
    Write-Host "TESTS FAILED (pytest=$pyExit vitest=$jsExit)"
    exit 1
}
Write-Host "ALL TESTS PASSED"