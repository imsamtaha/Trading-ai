from fastapi.testclient import TestClient

from app.main import app


def test_broker_catalog_is_visible_in_dashboard_only_mode(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    monkeypatch.setenv("ATLAS_LIVE_TRADING", "false")
    with TestClient(app) as client:
        response = client.get("/brokers")
    assert response.status_code == 200
    data = response.json()
    assert {item["id"] for item in data["brokers"]} == {
        "binance_usdm_futures", "fxpro_mt5", "ctrader"
    }
    assert data["default_mode"] == "signals_only"
    assert data["live_execution_enabled"] is False


def test_broker_catalog_never_exposes_credentials_or_secrets(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    monkeypatch.setenv("BINANCE_FUTURES_LIVE_API_SECRET", "must-not-leak")
    with TestClient(app) as client:
        response = client.get("/brokers")
    assert response.status_code == 200
    assert "must-not-leak" not in response.text
    assert "api_secret" not in response.text.lower()
