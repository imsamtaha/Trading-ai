from fastapi.testclient import TestClient

from app.dashboard import futures_public
from app.main import app


def _ticker():
    return {
        "lastPrice": "43000.5",
        "priceChangePercent": "1.25",
        "highPrice": "43500",
        "lowPrice": "42100",
        "volume": "1500",
        "quoteVolume": "64000000",
        "openTime": 1700000000000,
        "closeTime": 1700086400000,
    }


def _candles(limit=120):
    return [
        [1700000000000 + index * 900000, "42000", "43000", "41000", "42500", "12.5"]
        for index in range(limit)
    ]


def test_public_futures_endpoint_returns_reference_data_without_execution(monkeypatch):
    calls = []
    def fake_fetch(path, params):
        calls.append((path, params))
        return _ticker() if path.endswith("ticker/24hr") else _candles(int(params["limit"]))

    monkeypatch.setattr(futures_public, "_fetch_json", fake_fetch)
    monkeypatch.delenv("ATLAS_DASHBOARD_ONLY", raising=False)
    client = TestClient(app)
    response = client.get("/dashboard/binance-futures-public?symbol=BTCUSDT&interval=15m&limit=60")
    assert response.status_code == 200
    payload = response.json()
    assert payload["data_scope"] == "PUBLIC_MARKET_REFERENCE_ONLY"
    assert payload["quote"]["last_price"] == 43000.5
    assert payload["candles_count"] == 60
    assert payload["candles"][0]["time"] == 1700000000
    assert payload["account_access"] == "NOT_AVAILABLE"
    assert payload["order_execution"] == "DISABLED"
    assert len(calls) == 2
    assert calls[0][0] == "/fapi/v1/ticker/24hr"
    assert calls[1][0] == "/fapi/v1/klines"


def test_public_futures_endpoint_rejects_unlisted_symbols_before_network(monkeypatch):
    def fail_fetch(*_args, **_kwargs):
        raise AssertionError("Network must not be called for unsupported symbols.")

    monkeypatch.setattr(futures_public, "_fetch_json", fail_fetch)
    response = TestClient(app).get("/dashboard/binance-futures-public?symbol=BTCUSDT;secret")
    assert response.status_code == 400


def test_public_futures_endpoint_rejects_short_candle_request(monkeypatch):
    response = TestClient(app).get("/dashboard/binance-futures-public?limit=10")
    assert response.status_code == 400
