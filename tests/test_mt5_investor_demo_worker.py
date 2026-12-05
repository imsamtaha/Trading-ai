from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.execution import mt5 as adapter


@pytest.fixture
def investor(monkeypatch):
    monkeypatch.setenv("MT5_REQUIRE_INVESTOR", "true")
    monkeypatch.setattr(adapter, "mt5_connections_paused", lambda: False)
    account = SimpleNamespace(
        login=12345678, server="Example-MT5 Demo", trade_mode=0, trade_allowed=False,
        balance=1000.0, equity=1000.0, currency="USD",
    )
    terminal = Mock(ACCOUNT_TRADE_MODE_DEMO=0)
    terminal.initialize.return_value = True
    terminal.account_info.return_value = account
    monkeypatch.setattr(adapter, "mt5", terminal)
    config = adapter.MT5Config(
        terminal_path="terminal64.exe", login=account.login, server=account.server,
        use_active_session=True, dry_run=True,
    )
    return adapter.MT5Broker(config), terminal, account


def test_investor_demo_worker_attaches_to_existing_read_only_session(investor):
    broker, terminal, _ = investor
    account = broker.connect()
    assert account["trade_allowed"] is False
    assert account["live_trading_enabled"] is False
    terminal.login.assert_not_called()


@pytest.mark.parametrize("field,value", [
    ("login", 12345679), ("server", "Another Demo"), ("trade_mode", 2),
    ("trade_allowed", True), ("trade_allowed", None),
])
def test_investor_demo_worker_rejects_wrong_or_write_capable_account(investor, field, value):
    broker, terminal, account = investor
    setattr(account, field, value)
    with pytest.raises(adapter.MT5ExecutionError, match="read-only MT5 demo account"):
        broker.connect()
    terminal.shutdown.assert_called_once()
    terminal.login.assert_not_called()
