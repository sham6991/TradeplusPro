[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

& $python -m tools.devils_audit placeholder
exit $LASTEXITCODE

