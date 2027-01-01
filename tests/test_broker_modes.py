import app.dashboard.broker_modes as broker_modes

def test_provider_matrix_is_credential_free_and_read_only():
    result = broker_modes.broker_modes()
    assert set(result["brokers"]) == {"binance", "fxpro_mt5"}
    assert result["brokers"]["binance"]["public_market_data"] == {
        "enabled": True, "credential_free": True
    }
    assert result["brokers"]["fxpro_mt5"]["public_market_data"]["enabled"] is False
    assert result["market_data_only"] is True
    assert result["demo_order_execution_enabled"] is False
    assert result["live_order_execution_enabled"] is False
    assert result["live_activation_allowed"] is False

def test_legacy_broker_secrets_do_not_change_capability_state(monkeypatch):
    for name in ("BINANCE_DEMO_API_KEY", "BINANCE_DEMO_API_SECRET",
                 "BINANCE_LIVE_API_KEY", "BINANCE_LIVE_API_SECRET",
                 "FXPRO_DEMO_LOGIN", "FXPRO_DEMO_PASSWORD", "FXPRO_DEMO_SERVER",
                 "FXPRO_LIVE_LOGIN", "FXPRO_LIVE_PASSWORD", "FXPRO_LIVE_SERVER"):
        monkeypatch.setenv(name, "must-not-be-read")
    result = broker_modes.broker_modes()
    assert result["brokers"]["binance"]["public_market_data"]["enabled"] is True
    assert result["brokers"]["fxpro_mt5"]["public_market_data"]["enabled"] is False
    assert "must-not-be-read" not in repr(result)
