[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonPath = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonPath)) {
    throw "Missing .venv. Run .\scripts\setup_windows.ps1 first."
}

$env:PYTHONPATH = $ProjectRoot
Set-Location $ProjectRoot

$checks = @(
    @{ Name = "Ruff"; Args = @("-m", "ruff", "check", ".") },
    @{ Name = "Mypy"; Args = @("-m", "mypy", "app", "backend") },
    @{ Name = "Pytest"; Args = @("-m", "pytest") },
    @{ Name = "Bandit"; Args = @("-m", "bandit", "-q", "-r", "app", "backend") }
)

foreach ($check in $checks) {
    Write-Host "Running $($check.Name)..." -ForegroundColor Cyan
    & $PythonPath @($check.Args)
    if ($LASTEXITCODE -ne 0) {
        throw "$($check.Name) failed with exit code $LASTEXITCODE."
    }
}

if (Test-Path "package.json") {
    & npm test --if-present
    if ($LASTEXITCODE -ne 0) { throw "Frontend tests failed." }
}

Write-Host "All configured project checks passed." -ForegroundColor Green
