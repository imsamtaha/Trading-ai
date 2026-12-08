# Start only the authenticated MT5 investor account status endpoint on localhost.
# Run in the same interactive Windows user session as the signed-in MT5 terminal.
param(
  [Parameter(Mandatory=$true)]
  [ValidateSet("DEMO","REAL")]
  [string]$AccountType,
  [ValidateRange(1,65535)]
  [int]$Port = 8766
)
$ErrorActionPreference = "Stop"
if ($env:OS -ne "Windows_NT") { throw "Windows Server required." }
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$python = Join-Path $env:LOCALAPPDATA "AtlasFxProMT5\venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Run ops/aws/setup-mt5-readonly.ps1 first." }

# Refuse unsafe inherited settings instead of silently hiding them.
$expected = @{
  "ATLAS_LIVE_TRADING" = "false";
  "ATLAS_ENVIRONMENT" = "paper";
  "ATLAS_AUTO_EXECUTION_ENABLED" = "false";
  "ATLAS_AGENT_PAPER_EXECUTION_ENABLED" = "false";
  "ATLAS_USER_REAL_ORDERS" = "false";
  "ATLAS_USER_DEMO_ORDERS" = "false"
}
foreach ($name in $expected.Keys) {
  $current = [Environment]::GetEnvironmentVariable($name, "Process")
  if (-not [string]::IsNullOrWhiteSpace($current) -and $current.Trim().ToLowerInvariant() -ne $expected[$name]) {
    throw "Unsafe inherited setting: $name. No MT5 connection attempted."
  }
}
# The Python endpoint must attach to an already investor-authorized account.
if (-not [string]::IsNullOrWhiteSpace($env:MT5_PASSWORD)) {
  throw "MT5_PASSWORD must not be set: sign into MT5 with INVESTOR password in the GUI."
}
if ([string]::IsNullOrWhiteSpace($env:MT5_LOGIN) -or
    $env:MT5_LOGIN -notmatch "^[0-9]+$" -or
    [string]::IsNullOrWhiteSpace($env:MT5_SERVER) -or
    [string]::IsNullOrWhiteSpace($env:MT5_TERMINAL_PATH) -or
    -not (Test-Path -LiteralPath $env:MT5_TERMINAL_PATH -PathType Leaf)) {
  throw "MT5_LOGIN, MT5_SERVER and an existing MT5_TERMINAL_PATH are required."
}
if ([string]::IsNullOrWhiteSpace($env:ATLAS_PROVIDER_STATUS_TOKEN) -or
    $env:ATLAS_PROVIDER_STATUS_TOKEN.Length -lt 24) {
  throw "A private ATLAS_PROVIDER_STATUS_TOKEN of at least 24 characters is required."
}
$env:ATLAS_LIVE_TRADING = "false"
$env:ATLAS_ENVIRONMENT = "paper"
$env:ATLAS_DASHBOARD_ONLY = "true"
$env:ATLAS_AUTO_EXECUTION_ENABLED = "false"
$env:ATLAS_AGENT_PAPER_EXECUTION_ENABLED = "false"
$env:ATLAS_USER_REAL_ORDERS = "false"
$env:ATLAS_USER_DEMO_ORDERS = "false"
$env:ATLAS_BROKER_PROVIDER = "mt5"
# Unpause MT5 ONLY in this isolated status process, so account_info() can be read.
$env:ATLAS_MT5_CONNECTIONS_PAUSED = "false"
$env:MT5_USE_ACTIVE_SESSION = "true"
$env:ATLAS_MT5_STATUS_ACCOUNT_TYPE = $AccountType

Push-Location $repo
try {
  Write-Host "Starting $AccountType investor-only MT5 status on 127.0.0.1:$Port (NO ORDERS)."
  & $python -m uvicorn scripts.atlas_provider_status:app --host 127.0.0.1 --port $Port --no-access-log
  if ($LASTEXITCODE -ne 0) { throw "MT5 status service exited with an error." }
} finally { Pop-Location }
