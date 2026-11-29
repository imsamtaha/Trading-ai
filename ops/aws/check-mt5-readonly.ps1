# Run from a second PowerShell session under the same Windows user.
param([ValidateRange(1,65535)][int]$Port=8766)
$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($env:ATLAS_PROVIDER_STATUS_TOKEN)) {
  throw "Private ATLAS_PROVIDER_STATUS_TOKEN required; do not paste it into chat."
}
try {
  $response = Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:$Port/status/mt5" -Headers @{
    Authorization = "Bearer $env:ATLAS_PROVIDER_STATUS_TOKEN"
  } -TimeoutSec 15
  if ($response.status -ne "CONNECTED" -or $response.access -ne "READ_ONLY" -or
      $response.brokerOrders -ne $false -or $response.environment -notin @("DEMO","REAL")) {
    throw "Account snapshot did not meet read-only checks."
  }
  Write-Host "$($response.environment): CONNECTED / READ_ONLY / NO BROKER ORDERS"
} catch {
  Write-Host "MT5: NOT CONNECTED / INVESTOR SESSION REQUIRED / CHECK PRIVATE CONFIGURATION"
  exit 1
}
