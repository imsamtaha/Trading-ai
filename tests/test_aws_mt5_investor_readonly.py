"""Offline contract checks for AWS FxPro MT5 investor-only onboarding."""
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
OPS = ROOT / "ops" / "aws"


def test_mt5_status_rejects_trading_capable_terminal():
    src = (ROOT / "scripts" / "atlas_provider_status.py").read_text()
    assert 'account.get("trade_allowed") is not False' in src
    assert "if config.password:" in src
    assert 'brokerOrders": False' in src
    assert 'os.getenv("ATLAS_LIVE_TRADING", "false").lower() != "false"' in src


def test_windows_launch_is_local_only_and_no_trading():
    s = (OPS / "start-mt5-readonly.ps1").read_text()
    assert "--host 127.0.0.1" in s
    assert "--host 0.0.0.0" not in s
    assert 'ATLAS_LIVE_TRADING = "false"' in s
    assert 'ATLAS_AUTO_EXECUTION_ENABLED = "false"' in s
    assert 'ATLAS_MT5_CONNECTIONS_PAUSED = "false"' in s
    assert 'MT5_USE_ACTIVE_SESSION = "true"' in s
    assert "MT5_PASSWORD must not be set" in s
    assert 'ATLAS_PROVIDER_STATUS_TOKEN' in s
    assert "order_send(" not in s


def test_windows_setup_uses_official_mt5_and_local_venv():
    s = (OPS / "setup-mt5-readonly.ps1").read_text()
    assert '"MetaTrader5>=5,<6"' in s
    assert "AtlasFxProMT5" in s
    assert "pip install" in s


def test_windows_check_does_not_print_balances():
    s = (OPS / "check-mt5-readonly.ps1").read_text()
    assert "/status/mt5" in s
    assert "READ_ONLY / NO BROKER ORDERS" in s
    assert "response.balance" not in s


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell AST syntax validation")
def test_powershell_parser_accepts_windows_mt5_scripts():
    powershell = shutil.which("powershell") or shutil.which("pwsh")
    if not powershell:
        pytest.skip("PowerShell unavailable")
    for name in ("setup-mt5-readonly.ps1", "start-mt5-readonly.ps1", "check-mt5-readonly.ps1"):
        path = OPS / name
        # Native Windows PowerShell AST parser; does not execute onboarding scripts.
        ps_path = str(path).replace("'", "''")
        command = (
            "$tok=$null; $err=$null; "
            "[System.Management.Automation.Language.Parser]::ParseFile("
            f"'{ps_path}',[ref]$tok,[ref]$err) | Out-Null; "
            "if ($err.Count -gt 0) { $err | Out-String | Write-Output; exit 1 }"
        )
        result = subprocess.run(
            [powershell, "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=20, check=False,
        )
        assert result.returncode == 0, f"{name}: {result.stdout} {result.stderr}"
