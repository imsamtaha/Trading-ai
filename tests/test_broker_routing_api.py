from fastapi.testclient import TestClient

from app.main import app


def test_broker_catalog_is_not_exposed_as_an_order_routing_api(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    with TestClient(app) as client:
        response = client.get("/brokers")
    assert response.status_code == 403


def test_broker_policy_preview_is_not_an_available_route(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    with TestClient(app) as client:
        response = client.post("/brokers/preview", json={
            "broker_id": "fxpro_mt5", "account_id": "redacted", "mode": "manual"
        })
    assert response.status_code == 403
