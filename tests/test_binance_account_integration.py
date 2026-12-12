from __future__ import annotations

import hashlib
import hmac
from urllib.parse import urlencode

import pytest
import requests

from app.data import binance_account


def test_demo_account_status_signs_request_and_never_returns_balances(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "demo")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.delenv("BINANCE_LIVE_API_KEY", raising=False)
    monkeypatch.delenv("BINANCE_LIVE_API_SECRET", raising=False)

    captured = {}

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "accountType": "SPOT",
                "canTrade": True,
                "balances": [{"asset": "USDT", "free": "50.0", "locked": "0.0"}],
            }

    def fake_get(url, *, params, headers, timeout):
        captured.update(url=url, params=params, headers=headers, timeout=timeout)
        return Response()

    monkeypatch.setattr(binance_account.requests, "get", fake_get)
    result = binance_account.get_account_status()

    assert captured["url"] == "https://demo-api.binance.com/api/v3/account"
    assert captured["headers"]["X-MBX-APIKEY"] == "demo-key"
    assert captured["timeout"] <= 10
    assert captured["params"]["recvWindow"] == 5000
    payload = urlencode([(k, v) for k, v in captured["params"].items() if k != "signature"])
    expected = hmac.new(b"demo-secret", payload.encode(), hashlib.sha256).hexdigest()
    assert captured["params"]["signature"] == expected
    assert result["status"] == "connected"
    assert result["environment"] == "demo"
    assert result["account_type"] == "SPOT"
    assert "balances" not in result
    assert "USDT" not in str(result)


def test_live_read_only_requires_explicit_ack_and_separate_credentials(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "live_read_only")
    monkeypatch.setenv("BINANCE_API_KEY", "demo-key")
    monkeypatch.setenv("BINANCE_API_SECRET", "demo-secret")
    monkeypatch.setenv("BINANCE_LIVE_API_KEY", "live-key")
    monkeypatch.setenv("BINANCE_LIVE_API_SECRET", "live-secret")
    monkeypatch.delenv("BINANCE_LIVE_READ_ONLY_ACK", raising=False)

    with pytest.raises(ValueError, match="explicit"):
        binance_account.get_account_status()


def test_live_read_only_uses_separate_credentials_and_production_host(monkeypatch):
    monkeypatch.setenv("BINANCE_ENVIRONMENT", "live_read_only")
    monkeypatch.setenv("BINANCE_LIVE_API_KEY", "live-key")
    monkeypatch.setenv("BINANCE_LIVE_API_SECRET", "live-secret")
    monkeypatch.setenv("BINANCE_LIVE_READ_ONLY_ACK", "true")

    captured = {}

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"accountType": "SPOT", "balances": []}

    def fake_get(url, *, params, headers, timeout):
        captured.update(url=url, headers=headers)
        return Response()

    monkeypatch.setattr(binance_account.requests, "get", fake_get)
    result = binance_account.get_account_status()

    assert captured["url"] == "https://api.binance.com/api/v3/account"
    assert captured["headers"]["X-MBX-APIKEY"] == "live-key"
    assert result["environment"] == "live_read_only"


def test_missing_credentials_report_not_configured(monkeypatch):
    monkeypatch.delenv("BINANCE_ENVIRONMENT", raising=False)
    monkeypatch.delenv("BINANCE_API_KEY", raising=False)
    monkeypatch.delenv("BINANCE_API_SECRET", raising=False)
    result = binance_account.get_account_status()
    assert result["status"] == "not_configured"


def test_dashboard_account_status_endpoint_returns_only_connection_metadata(monkeypatch):
    from app.dashboard import binance as dashboard_binance

    monkeypatch.setattr(
        dashboard_binance,
        "get_account_status",
        lambda: {
            "provider": "Binance Spot",
            "status": "connected",
            "environment": "demo",
            "account_type": "SPOT",
            "order_execution": "disabled",
            "balances_exposed": False,
        },
    )
    result = dashboard_binance.binance_account_status()
    assert result["status"] == "connected"
    assert result["order_execution"] == "disabled"
    assert result["balances_exposed"] is False
    assert "balances" not in result
