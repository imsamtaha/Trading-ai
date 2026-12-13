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


def test_demo_account_summary_uses_only_the_official_demo_endpoint(monkeypatch):
    import app.execution.binance_demo_readonly as adapter

    config = BinanceDemoReadOnlyConfig("demo-key", "demo-secret", "private-token", DEMO_REST_BASE_URL)
    client = BinanceDemoReadOnlyClient(config)
    calls = {}

    class Response:
        def raise_for_status(self):
            return None
        def json(self):
            return {"accountType": "SPOT", "canTrade": True, "balances": [
                {"asset": "USDT", "free": "10000.0", "locked": "0.0"},
                {"asset": "BTC", "free": "0", "locked": "0"},
            ]}

    def fake_get(url, **kwargs):
        calls["url"] = url
        calls.update(kwargs)
        return Response()

    monkeypatch.setattr(adapter.requests, "get", fake_get)
    result = client.account_summary()

    assert calls["url"] == DEMO_REST_BASE_URL + "/v3/account"
    assert calls["headers"]["X-MBX-APIKEY"] == "demo-key"
    assert result["environment"] == "demo"
    assert result["balances"] == [{"asset": "USDT", "free": 10000.0, "locked": 0.0}]
    assert result["order_execution"] == "disabled"


def test_demo_endpoint_matches_official_spot_testnet_host():
    assert DEMO_REST_BASE_URL == "https://testnet.binance.vision/api"
