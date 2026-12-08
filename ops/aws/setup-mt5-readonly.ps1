# Install the MT5 read-only status runtime under the current Windows user.
# Run in an interactive Windows PowerShell session on EC2 after installing Python 3.12 x64.
$ErrorActionPreference = "Stop"
if ($env:OS -ne "Windows_NT") { throw "Windows Server required (not CloudShell/Linux)." }

$repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$venv = Join-Path $env:LOCALAPPDATA "AtlasFxProMT5\venv"
$python = Join-Path $venv "Scripts\python.exe"

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
  throw "Install 64-bit CPython 3.12, including Python launcher 'py', on Windows EC2."
}
if (-not (Test-Path $python)) {
  & py -3.12 -m venv $venv
  if ($LASTEXITCODE -ne 0) { throw "Python 3.12 venv creation failed." }
}
& $python -m pip install --disable-pip-version-check "MetaTrader5>=5,<6" "fastapi>=0.110,<1" "uvicorn>=0.30,<1" "websockets>=12,<18"
if ($LASTEXITCODE -ne 0) { throw "Could not install status-reader dependencies." }
Push-Location $repo
try {
  & $python -c "from scripts.atlas_provider_status import app; import MetaTrader5; assert app is not None"
  if ($LASTEXITCODE -ne 0) { throw "MT5 status-reader imports failed." }
} finally { Pop-Location }
Write-Host "MT5 status-reader dependencies installed. No account was connected; no orders were sent."
