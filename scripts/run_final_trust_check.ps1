[CmdletBinding()]
param(
    [string]$BaseUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"

.\scripts\doctor.ps1
.\scripts\run_tests.ps1
.\scripts\run_devils_audit.ps1 -BaseUrl $BaseUrl
.\scripts\run_ui_audit.ps1 -BaseUrl $BaseUrl
.\scripts\run_api_truth_audit.ps1 -BaseUrl $BaseUrl
.\scripts\run_safety_invariant_audit.ps1
.\scripts\run_placeholder_audit.ps1

Write-Host "FINAL TRUST CHECK PASS"

