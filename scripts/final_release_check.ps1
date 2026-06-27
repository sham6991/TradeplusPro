[CmdletBinding()]
param(
    [string]$BaseUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$failed = $false
$ExpectedVersion = "0.14.0-rc1"

function Report-Check {
    param(
        [string]$Name,
        [bool]$Passed,
        [string]$Detail = ""
    )
    if ($Passed) {
        Write-Host "[PASS] $Name - $Detail"
    } else {
        Write-Host "[FAIL] $Name - $Detail"
        $script:failed = $true
    }
}

function Run-Step {
    param(
        [string]$Name,
        [scriptblock]$Action
    )
    try {
        & $Action
        Report-Check $Name $true "completed"
    } catch {
        Report-Check $Name $false $_.Exception.Message
    }
}

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Run-Step "doctor" { & ".\scripts\doctor.ps1" }
Run-Step "backend tests" { & ".\scripts\run_tests.ps1" }

if (Test-Path "package.json") {
    if (Get-Command npm -ErrorAction SilentlyContinue) {
        Run-Step "frontend build" { npm run build }
        Run-Step "frontend tests" { npm test }
    } else {
        Report-Check "frontend tooling" $false "package.json exists but npm is unavailable"
    }
} else {
    Report-Check "frontend build" $true "static frontend; package.json absent"
    Report-Check "frontend tests" $true "static frontend; package.json absent"
}

try {
    $health = Invoke-RestMethod -Method Get -Uri "$BaseUrl/health" -TimeoutSec 8
    Report-Check "server reachable" ($health.status -eq "ok") "phase=$($health.phase)"
} catch {
    Report-Check "server reachable" $false "Run .\scripts\run_dev.ps1 before final API checks."
}

if (-not $failed) {
    Run-Step "phase 13 live ops checks" { & ".\scripts\check_phase13_live_ops.ps1" -BaseUrl $BaseUrl }
}

$apiPaths = @(
    "/health",
    "/api/status",
    "/api/settings/registry",
    "/api/settings/wizard/status",
    "/api/connection/status",
    "/api/schema/registry",
    "/api/market-data/status",
    "/api/market-behaviour/status",
    "/api/trade-strategy/status",
    "/api/broker-execution/status",
    "/api/paper/status",
    "/api/backtesting/status",
    "/api/real-mode/status",
    "/api/real-mode/readiness",
    "/api/live-ops/status",
    "/api/live-ops/production-readiness",
    "/api/ui/app-shell",
    "/api/ui/dashboard",
    "/api/ui/real-mode-readiness"
)

$responses = @{}
foreach ($path in $apiPaths) {
    try {
        $response = Invoke-RestMethod -Method Get -Uri "$BaseUrl$path" -TimeoutSec 8
        $responses[$path] = $response
        $ok = if ($path -eq "/health") { $response.status -eq "ok" } else { $response.success -eq $true }
        Report-Check "API smoke $path" $ok "ok"
    } catch {
        Report-Check "API smoke $path" $false $_.Exception.Message
    }
}

$combined = ($responses.Values | ConvertTo-Json -Depth 80).ToLowerInvariant()
foreach ($needle in @(
    "sample-api-secret",
    "fake-access-token-never-expose",
    "fake-request-token",
    "sk-proj-",
    "authorization: bearer",
    "enctoken "
)) {
    Report-Check "secret exposure $needle" (-not $combined.Contains($needle)) "redacted/absent"
}

$mainCount = (Get-ChildItem -Path backend -Recurse -Filter "main.py").Count
Report-Check "no duplicate server" ($mainCount -eq 1) "backend/main.py count=$mainCount"

$settings = Invoke-RestMethod -Method Get -Uri "$BaseUrl/api/status" -TimeoutSec 8
$data = $settings.data
Report-Check "phase 14" ([int]$data.phase -eq 14) "phase=$($data.phase)"
Report-Check "release candidate version" ($data.release_candidate_version -eq $ExpectedVersion) "version=$($data.release_candidate_version)"
Report-Check "controlled 1-lot only" ($data.max_real_lots -eq 1 -and $data.real_mode_limitation -eq "CONTROLLED_1_LOT_ONLY") "max_real_lots=$($data.max_real_lots)"
Report-Check "real expansion disabled" ($data.real_expansion_allowed -eq $false) "real_expansion_allowed=$($data.real_expansion_allowed)"

$docs = @(
    "docs/FINAL_RELEASE_CANDIDATE.md",
    "docs/FINAL_OPERATOR_GUIDE.md",
    "docs/FINAL_TROUBLESHOOTING.md",
    "docs/FINAL_SAFETY_LIMITATIONS.md",
    "docs/FINAL_PHASE_MAP.md",
    "docs/FINAL_SECURITY_REVIEW.md",
    "docs/PERFORMANCE_REVIEW.md"
)
foreach ($doc in $docs) {
    Report-Check "docs presence $doc" (Test-Path $doc) $doc
}

$policyText = (Get-Content app\settings.py -Raw).ToLowerInvariant()
Report-Check "unsafe order policy blocked" (
    $policyText.Contains("allow_real_market_order: bool = false") -and
    $policyText.Contains("allow_real_sl_m_order: bool = false") -and
    $policyText.Contains("allow_real_mis: bool = false") -and
    $policyText.Contains("allow_real_co_bo: bool = false") -and
    $policyText.Contains("allow_real_expansion_phase13: bool = false")
) "dangerous defaults false"

if ($failed) {
    Write-Host "RELEASE CANDIDATE FAIL"
    exit 1
}

Write-Host "RELEASE CANDIDATE PASS"
