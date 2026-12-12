import pytest

from app.execution.binance_demo_readonly import (
    BinanceDemoBridgeError,
    BinanceDemoReadOnlyClient,
    BinanceDemoReadOnlyConfig,
    DEMO_REST_BASE_URL,
)


def test_demo_config_rejects_live_trading(monkeypatch):
    monkeypatch.setenv("ATLAS_LIVE_TRADING", "true")
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_BRIDGE_TOKEN", "private-token")
    with pytest.raises(BinanceDemoBridgeError, match="live trading"):
        BinanceDemoReadOnlyConfig.from_env()


def test_demo_config_rejects_production_endpoint(monkeypatch):
    monkeypatch.setenv("ATLAS_LIVE_TRADING", "false")
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_REST_BASE_URL", "https://api.binance.com/api")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_BRIDGE_TOKEN", "private-token")
    with pytest.raises(BinanceDemoBridgeError, match="official Binance Demo"):
        BinanceDemoReadOnlyConfig.from_env()


def test_readonly_client_has_no_order_methods():
    config = BinanceDemoReadOnlyConfig("key", "secret", "token", DEMO_REST_BASE_URL)
    client = BinanceDemoReadOnlyClient(config)
    assert client.verify_bridge_token("token") is True
    assert client.verify_bridge_token("wrong") is False
    assert not hasattr(client, "place_order")
    assert not hasattr(client, "place_market_order")
