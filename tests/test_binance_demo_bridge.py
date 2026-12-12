import hashlib
import hmac
from urllib.parse import parse_qs

import pytest

from app.execution.binance_demo import (
    BinanceDemoClient,
    BinanceDemoConfig,
    BinanceDemoError,
)


def test_demo_config_never_accepts_production_endpoint(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("BINANCE_REST_BASE_URL", "https://api.binance.com/api")
    with pytest.raises(BinanceDemoError):
        BinanceDemoConfig.from_env()


def test_demo_client_signs_requests_and_uses_demo_host(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    config = BinanceDemoConfig.from_env()
    captured = {}

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"canTrade": True, "balances": []}

    def fake_request(method, url, params, headers, timeout):
        captured.update(method=method, url=url, params=params, headers=headers)
        return Response()

    monkeypatch.setattr("app.execution.binance_demo.requests.request", fake_request)
    client = BinanceDemoClient(config)
    assert client.account()["canTrade"] is True
    assert captured["url"].startswith("https://demo-api.binance.com/api/")
    assert captured["headers"]["X-MBX-APIKEY"] == "demo-key"
    query = parse_qs(captured["params"])
    unsigned = captured["params"].rsplit("&signature=", 1)[0]
    expected = hmac.new(b"demo-secret", unsigned.encode(), hashlib.sha256).hexdigest()
    assert query["signature"] == [expected]


def test_demo_order_requires_explicit_confirmation(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "true")
    client = BinanceDemoClient(BinanceDemoConfig.from_env())
    with pytest.raises(BinanceDemoError):
        client.place_market_order("BTCUSDT", "BUY", 0.001, confirmed=False)


def test_demo_order_rejects_invalid_symbols_and_quantities(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "true")
    client = BinanceDemoClient(BinanceDemoConfig.from_env())
    with pytest.raises(BinanceDemoError):
        client.place_market_order("BTC/USD", "BUY", 0.001, confirmed=True)
    with pytest.raises(BinanceDemoError):
        client.place_market_order("BTCUSDT", "BUY", float("nan"), confirmed=True)


def test_demo_order_submits_only_to_demo_endpoint_when_enabled(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "true")
    captured = {}

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"symbol": "BTCUSDT", "status": "FILLED"}

    def fake_request(method, url, params, headers, timeout):
        captured.update(method=method, url=url, params=params)
        return Response()

    monkeypatch.setattr("app.execution.binance_demo.requests.request", fake_request)
    result = BinanceDemoClient(BinanceDemoConfig.from_env()).place_market_order(
        "BTCUSDT", "BUY", 0.001, confirmed=True
    )
    assert result["status"] == "FILLED"
    assert captured["method"] == "POST"
    assert captured["url"].startswith("https://demo-api.binance.com/api/")
    assert "signature=" in captured["params"]


def test_demo_order_is_disabled_without_explicit_opt_in(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "false")
    client = BinanceDemoClient(BinanceDemoConfig.from_env())
    with pytest.raises(BinanceDemoError):
        client.place_market_order("BTCUSDT", "BUY", 0.001, confirmed=True)


def test_demo_status_reports_live_policy_and_keeps_demo_order_disabled(monkeypatch):
    from app.dashboard.binance_demo import binance_demo_status

    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "true")
    monkeypatch.setenv("ATLAS_LIVE_TRADING", "true")
    status = binance_demo_status()
    assert status["bridge"] == "blocked_by_live_policy"
    assert status["atlas_live_trading"] is True
    assert status["demo_order_submission_enabled"] is False
    assert status["production_endpoint_allowed"] is False


def test_demo_status_blocks_when_environment_is_live_read_only(monkeypatch):
    from app.dashboard.binance_demo import binance_demo_status

    monkeypatch.setenv("BINANCE_ENVIRONMENT", "live_read_only")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_BRIDGE_TOKEN", "private-token")
    monkeypatch.setenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "true")
    monkeypatch.setenv("ATLAS_LIVE_TRADING", "false")
    status = binance_demo_status()
    assert status["bridge"] == "blocked_by_environment"
    assert status["demo_order_submission_enabled"] is False
