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
& $PythonPath -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
