"""Verify the public ATLAS workspace exposes no broker or execution API."""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ATLAS_DASHBOARD_ONLY", "true")
    monkeypatch.setenv("ATLAS_PUBLIC_PAPER_ONLY", "true")
    return TestClient(app)


@pytest.mark.parametrize("path", [
    "/", "/health", "/subscribe", "/ui/preferences.js",
    "/ui/agent-panel.js", "/docs", "/openapi.json", "/billing/plans",
    "/dashboard/broker-modes",
])
def test_public_informational_reads_are_available(client, path):
    assert client.get(path).status_code == 200


@pytest.mark.parametrize("path", [
    "/dashboard/state", "/dashboard/atlas", "/dashboard/mt5-state",
    "/dashboard/demo-status", "/dashboard/trader-view",
    "/mt5/status", "/mt5/positions", "/mt5/quote/EURUSD",
    "/api/mt5-demo/state", "/api/demo-executive/status",
    "/api/execution-guard/status", "/agent/v3/status", "/analysis/BTCUSDT",
    "/execution/status", "/orders", "/strategy/status", "/dashboard/binance-demo-account",
    "/dashboard/binance-futures-account",
])
def test_private_account_and_execution_telemetry_is_blocked(client, path):
    response = client.get(path)
    assert response.status_code == 403


@pytest.mark.parametrize("method,path", [
    ("POST", "/mt5/test-order"),
    ("POST", "/api/mt5-demo/connect"),
    ("POST", "/api/mt5-demo/connect-real"),
    ("POST", "/api/mt5-demo/order"),
    ("POST", "/api/mt5-demo/activate-trading"),
    ("POST", "/api/demo-executive/start"),
    ("POST", "/api/execution-guard/evaluate"),
    ("POST", "/api/execution-guard/confirm/draft-1"),
    ("POST", "/agent/paper/execute"), ("POST", "/agent/v3/evaluate"),
    ("POST", "/analysis/BTCUSDT"), ("POST", "/execution/order"),
    ("POST", "/orders"), ("POST", "/strategy/activate"),
    ("POST", "/agent/v3/evaluate"),
    ("POST", "/brokers/preview"),
])
def test_all_broker_and_research_mutations_are_blocked(client, method, path):
    assert client.request(method, path).status_code == 403
