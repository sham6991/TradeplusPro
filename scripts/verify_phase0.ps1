[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$RequiredDocs = @(
    "TRADEPLUS_PRO_MASTER_SPEC.md", "ARCHITECTURE_DECISIONS.md", "MODULE_BOUNDARIES.md",
    "API_CONTRACTS.md", "PROJECT_STRUCTURE.md", "DEVELOPMENT_SETUP_WINDOWS.md",
    "TESTING_STRATEGY.md", "SECURITY_AND_SECRETS.md", "PHASE_PLAN.md",
    "REPOSITORY_AUDIT.md", "PHASE0_EXISTING_FILE_RECONCILIATION.md",
    "zerodha_kite_contract_notes.md", "ZERODHA_CONNECTION.md", "ZERODHA_SECURITY.md",
    "CONNECTION_PERMISSION_MATRIX.md", "INSTRUMENT_MASTER_LIFECYCLE.md",
    "STATIC_IP_READINESS.md", "MARKET_DATA_ENGINE.md", "LATEST_TICK_STORE.md",
    "SUBSCRIPTION_MANAGER.md", "CANDLE_BUILDER.md", "DATA_FRESHNESS_ENGINE.md",
    "DATA_QUALITY_ENGINE.md", "MARKET_DATA_RECONNECT_AND_BACKLOG.md", "MARKET_DATA_API.md"
)
$RequiredScripts = @("setup_windows.ps1", "run_dev.ps1", "run_tests.ps1", "doctor.ps1", "verify_phase0.ps1")

foreach ($doc in $RequiredDocs) {
    if (-not (Test-Path (Join-Path $ProjectRoot "docs\$doc"))) { throw "Missing docs\$doc" }
}
foreach ($script in $RequiredScripts) {
    if (-not (Test-Path (Join-Path $ProjectRoot "scripts\$script"))) { throw "Missing scripts\$script" }
}
foreach ($rootFile in @("BUILD_PHASE_STATUS.md", "NEXT_CODEX_HANDOFF.md", ".env.example")) {
    if (-not (Test-Path (Join-Path $ProjectRoot $rootFile))) { throw "Missing $rootFile" }
}

$productionFiles = Get-ChildItem (Join-Path $ProjectRoot "app"), (Join-Path $ProjectRoot "backend") -Recurse -File -Filter *.py
$kiteImports = $productionFiles | Select-String -Pattern "from\s+kiteconnect"
if ($kiteImports) {
    throw "Vulnerable Kite SDK dependency/import detected; Phase 4 uses maintained HTTP/WebSocket clients."
}
$productionText = $productionFiles | Get-Content -Raw
if ($productionText -match "\.(place_order|modify_order|cancel_order)\(") {
    throw "Broker order action code detected in production."
}

& (Join-Path $PSScriptRoot "doctor.ps1")
& (Join-Path $PSScriptRoot "run_tests.ps1")
Write-Host "Phase 0 regression deliverables verified through Phase 4." -ForegroundColor Green
