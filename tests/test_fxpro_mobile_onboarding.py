from fastapi.testclient import TestClient

from app.dashboard.fxpro_onboarding import (
    DEFAULT_FXPRO_URL,
    FXPRO_CONNECT_PATH,
    LEGACY_FXPRO_CONNECT_PATH,
    fxpro_open_account_url,
)
from app.main import app


def test_fxpro_entry_is_explicitly_disabled_in_public_dashboard(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    response = TestClient(app).get(FXPRO_CONNECT_PATH)
    assert response.status_code == 200
    assert "FxPro MT5 feed unavailable" in response.text
    assert "does not connect to broker accounts" in response.text
    assert "password" not in response.text.lower()
    assert "input" not in response.text.lower()


def test_fxpro_status_is_not_connected_and_never_claims_a_session(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    response = TestClient(app).get(FXPRO_CONNECT_PATH + "/status")
    assert response.status_code == 503
    assert "not connected" in response.json()["detail"].lower()


def test_fxpro_verification_is_disabled(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    response = TestClient(app).post(FXPRO_CONNECT_PATH + "/verify", json={})
    assert response.status_code == 410


def test_legacy_path_redirects_to_disabled_status_notice(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    response = TestClient(app, follow_redirects=False).get(LEGACY_FXPRO_CONNECT_PATH)
    assert response.status_code == 308
    assert response.headers["location"] == FXPRO_CONNECT_PATH


def test_broker_onboarding_destination_is_not_advertised():
    assert DEFAULT_FXPRO_URL is None
    assert fxpro_open_account_url() is None
