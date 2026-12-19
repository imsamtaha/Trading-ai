from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from scripts import atlas_provider_status as service


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ATLAS_PROVIDER_STATUS_TOKEN", "status-test-token")
    return TestClient(service.app)


def test_provider_requires_reader_and_only_exposes_get(client, monkeypatch):
    status_routes = {route.path for route in service.app.routes if route.path.startswith("/status/")}
    assert status_routes == {"/status/mt5"}


@pytest.mark.parametrize(("active_mode", "trade_allowed", "expected_status"), [
    (2, False, 200),
    (0, False, 503),
    (2, True, 503),
    (2, None, 503),
])
def test_mt5_checks_active_account_and_strips_identifiers(client, monkeypatch, active_mode, trade_allowed, expected_status):
    for key, value in {
        "ATLAS_LIVE_TRADING": "false", "ATLAS_MT5_STATUS_ACCOUNT_TYPE": "REAL",
        "MT5_TERMINAL_PATH": "real-terminal.exe", "MT5_LOGIN": "7654321", "MT5_SERVER": "Test-Real",
    }.items():
        monkeypatch.setenv(key, value)

    def broker(config):
        assert config.use_active_session and config.dry_run
        return SimpleNamespace(
            connect=lambda: {"login": 7654321, "server": "Test-Real", "trade_mode": active_mode,
                             "balance": 100, "currency": "USD", "trade_allowed": trade_allowed},
            connected=True,
            disconnect=lambda: None,
        )

    monkeypatch.setattr(service, "MT5Broker", broker)
    result = client.get("/status/mt5", headers={"Authorization": "Bearer status-test-token"})
    assert result.status_code == expected_status
    assert "7654321" not in result.text
    if expected_status == 200:
        assert result.json()["brokerOrders"] is False
        assert result.json()["environment"] == "REAL"


def test_mt5_status_rejects_password_environment(client, monkeypatch):
    monkeypatch.setenv("ATLAS_LIVE_TRADING", "false")
    monkeypatch.setenv("ATLAS_MT5_STATUS_ACCOUNT_TYPE", "DEMO")
    monkeypatch.setenv("MT5_TERMINAL_PATH", "investor-terminal.exe")
    monkeypatch.setenv("MT5_LOGIN", "87654321")
    monkeypatch.setenv("MT5_SERVER", "FxPro-Demo")
    monkeypatch.setenv("MT5_PASSWORD", "SHOULD_NEVER_BE_USED")
    monkeypatch.setattr(service, "MT5Broker", lambda config: pytest.fail("Unexpected MT5 connection"))
    response = client.get("/status/mt5", headers={"Authorization": "Bearer status-test-token"})
    assert response.status_code == 503
    assert "SHOULD_NEVER_BE_USED" not in response.text
