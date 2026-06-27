[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPath = Join-Path $ProjectRoot ".venv"
$PythonPath = Join-Path $VenvPath "Scripts\python.exe"

function Invoke-Native {
    param([string]$FilePath, [string[]]$Arguments)
    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$FilePath failed with exit code $LASTEXITCODE."
    }
}

Write-Host "Tradeplus Pro project setup" -ForegroundColor Cyan
foreach ($folder in @("app", "backend", "frontend", "config", "data", "docs", "logs", "reports", "scripts", "tests", "tools")) {
    New-Item -ItemType Directory -Force -Path (Join-Path $ProjectRoot $folder) | Out-Null
}

if (-not (Test-Path $PythonPath)) {
    Write-Host "Creating .venv with $(& python --version)"
    Invoke-Native "python" @("-m", "venv", $VenvPath)
}

Invoke-Native $PythonPath @("-m", "pip", "install", "--upgrade", "pip")
Invoke-Native $PythonPath @("-m", "pip", "install", "-e", "$ProjectRoot[dev]")
$freeze = & $PythonPath -m pip freeze
if ($LASTEXITCODE -ne 0) { throw "pip freeze failed with exit code $LASTEXITCODE." }
$freeze | Set-Content -Encoding utf8 (Join-Path $ProjectRoot "requirements-lock.txt")

if (Test-Path (Join-Path $ProjectRoot "package.json")) {
    if (Test-Path (Join-Path $ProjectRoot "pnpm-lock.yaml")) {
        Invoke-Native "pnpm" @("install")
    } elseif (Test-Path (Join-Path $ProjectRoot "yarn.lock")) {
        Invoke-Native "yarn" @("install")
    } else {
        Invoke-Native "npm" @("install")
    }
} else {
    Write-Host "No JavaScript package detected; frontend dependency installation skipped."
}

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Next: .\scripts\doctor.ps1"
Write-Host "Then: .\scripts\run_tests.ps1"
