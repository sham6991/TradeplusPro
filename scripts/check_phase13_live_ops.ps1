[CmdletBinding()]
param(
    [string]$BaseUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$failed = $false
$secretNeedles = @(
    "api_secret",
    "access_token",
    "request_token",
    "authorization:",
    "enctoken",
    "checksum"
)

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

function Get-Json {
    param([string]$Path)
    Invoke-RestMethod -Method Get -Uri "$BaseUrl$Path" -TimeoutSec 8
}

try {
    $health = Get-Json "/health"
    Report-Check "Backend health" ($health.status -eq "ok") "phase=$($health.phase)"
} catch {
    Report-Check "Backend health" $false "Server not reachable. Run .\scripts\run_dev.ps1 first."
    exit 1
}

$paths = @(
    "/api/live-ops/status",
    "/api/live-ops/day-start/latest",
    "/api/live-ops/pre-market/latest",
    "/api/live-ops/session-monitor",
    "/api/live-ops/broker-latency",
    "/api/live-ops/rate-limits",
    "/api/live-ops/websocket-health",
    "/api/live-ops/order-update-health",
    "/api/live-ops/system-health",
    "/api/live-ops/clock-drift",
    "/api/live-ops/network-health",
    "/api/live-ops/heartbeat",
    "/api/live-ops/production-readiness",
    "/api/real-mode/status",
    "/api/ui/dashboard"
)

$responses = @{}
foreach ($path in $paths) {
    try {
        $response = Get-Json $path
        $responses[$path] = $response
        Report-Check $path ($response.success -eq $true) $response.message
    } catch {
        Report-Check $path $false $_.Exception.Message
    }
}

$combined = ($responses.Values | ConvertTo-Json -Depth 80).ToLowerInvariant()
foreach ($needle in $secretNeedles) {
    Report-Check "No secret visible: $needle" (-not $combined.Contains($needle)) "redacted/absent"
}

$liveOps = $responses["/api/live-ops/status"].data
$production = $responses["/api/live-ops/production-readiness"].data
$real = $responses["/api/real-mode/status"].data
$dashboard = $responses["/api/ui/dashboard"].data

Report-Check "App phase at least 13" ([int]$liveOps.app_phase -ge 13) "phase=$($liveOps.app_phase)"
Report-Check "Production readiness exists" ($null -ne $production.report_id) $production.status
Report-Check "Real expansion false" ($production.expansion_allowed -eq $false) "expansion_allowed=$($production.expansion_allowed)"
Report-Check "Controlled 1-lot only" ($real.real_controlled_1_lot_enabled -eq $false -or $real.real_entry_allowed -eq $false -or $real.real_order_allowed -eq $true) "real_order_allowed=$($real.real_order_allowed)"
$liveOpsCards = @($dashboard.module_cards | Where-Object { $_.module_id -eq "live_ops" })
Report-Check "Live ops module registered" ($liveOpsCards.Count -ge 1) "dashboard card present"

if ($failed) {
    Write-Host "PHASE 13 LIVE OPS CHECK FAIL"
    exit 1
}

Write-Host "PHASE 13 LIVE OPS CHECK PASS"
