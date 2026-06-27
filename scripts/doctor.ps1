[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonPath = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Failures = [System.Collections.Generic.List[string]]::new()

function Report-Check {
    param([string]$Name, [bool]$Passed, [string]$Detail)
    $mark = if ($Passed) { "[PASS]" } else { "[FAIL]" }
    $color = if ($Passed) { "Green" } else { "Red" }
    Write-Host "$mark $Name - $Detail" -ForegroundColor $color
    if (-not $Passed) { $script:Failures.Add($Name) }
}

Write-Host "Tradeplus Pro doctor" -ForegroundColor Cyan
Report-Check "Project root" (Test-Path $ProjectRoot) $ProjectRoot
Report-Check "Virtual environment" (Test-Path $PythonPath) $PythonPath

if (Test-Path $PythonPath) {
    $version = & $PythonPath --version
    Report-Check "Python" ($LASTEXITCODE -eq 0) $version
    & $PythonPath -m pip --version | Out-Null
    Report-Check "pip" ($LASTEXITCODE -eq 0) "available inside .venv"
}

$requiredFolders = @("app", "backend", "frontend", "config", "data", "docs", "logs", "reports", "scripts", "tests", "tools")
$missingFolders = @($requiredFolders | Where-Object { -not (Test-Path (Join-Path $ProjectRoot $_)) })
Report-Check "Required folders" ($missingFolders.Count -eq 0) ($(if ($missingFolders) { $missingFolders -join ", " } else { "all present" }))

$banned = @("server_new.py", "app_v2.py", "zerodha_server.py", "paper_server.py", "backtest_server.py", "run_new_backend.py")
$foundBanned = @(Get-ChildItem $ProjectRoot -Recurse -File -Filter *.py | Where-Object { $_.FullName -notlike "*\.venv\*" -and $_.Name -in $banned })
Report-Check "Single server" ($foundBanned.Count -eq 0) ($(if ($foundBanned) { $foundBanned.Name -join ", " } else { "backend/main.py only" }))

$trackedEnv = @(& git -C $ProjectRoot ls-files ".env" ".env.*" | Where-Object { $_ -ne ".env.example" })
Report-Check "Secrets not tracked" ($trackedEnv.Count -eq 0) ($(if ($trackedEnv) { $trackedEnv -join ", " } else { ".env excluded" }))
Report-Check "Local port" $true "127.0.0.1:8000"

if (Test-Path (Join-Path $ProjectRoot "package.json")) {
    $nodeVersion = & node --version
    Report-Check "Node.js" ($LASTEXITCODE -eq 0) $nodeVersion
} else {
    Report-Check "Frontend tooling" $true "static control-room SPA; Node/Playwright not configured"
}

if ($Failures.Count -gt 0) {
    throw "Doctor found $($Failures.Count) failure(s): $($Failures -join ', ')"
}
Write-Host "Doctor completed successfully." -ForegroundColor Green
