import importlib

import app.dashboard.broker_modes as broker_modes

def test_broker_matrix_lists_binance_and_fxpro(monkeypatch):
    monkeypatch.delenv("BINANCE_DEMO_API_KEY", raising=False)
    monkeypatch.delenv("FXPRO_DEMO_LOGIN", raising=False)
    result = broker_modes.broker_modes()
    assert set(result["brokers"]) == {"binance", "fxpro_mt5"}
    assert result["brokers"]["binance"]["products"] == ["SPOT", "USDT_M_FUTURES"]
    assert result["brokers"]["fxpro_mt5"]["products"] == ["MT5"]

def test_live_execution_is_hard_disabled_even_when_live_credentials_exist(monkeypatch):
    for name in ("BINANCE_LIVE_API_KEY", "BINANCE_LIVE_API_SECRET", "FXPRO_LIVE_LOGIN", "FXPRO_LIVE_PASSWORD", "FXPRO_LIVE_SERVER"):
        monkeypatch.setenv(name, "configured")
    result = broker_modes.broker_modes()
    assert result["brokers"]["binance"]["live"]["configured"] is True
    assert result["brokers"]["fxpro_mt5"]["live"]["configured"] is True
    assert result["live_order_execution_enabled"] is False
    assert result["live_activation_allowed"] is False

def test_demo_credentials_are_reported_without_exposing_secret_values(monkeypatch):
    monkeypatch.setenv("BINANCE_DEMO_API_KEY", "test-key")
    monkeypatch.setenv("BINANCE_DEMO_API_SECRET", "test-secret")
    result = broker_modes.broker_modes()
    assert result["brokers"]["binance"]["demo"]["configured"] is True
    assert "test-secret" not in repr(result)
