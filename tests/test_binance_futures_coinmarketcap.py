from __future__ import annotations

from app.data.coinmarketcap import CoinMarketCapError, get_cmc_quote
from app.execution.binance_usdm_futures import (
    BinanceFuturesConfig,
    BinanceFuturesError,
    BinanceUsdMFuturesClient,
)


def test_cmc_quote_requires_server_key(monkeypatch):
    monkeypatch.delenv("CMC_API_KEY", raising=False)
    try:
        get_cmc_quote("BTC")
    except CoinMarketCapError as exc:
        assert "not configured" in str(exc)
    else:
        raise AssertionError("Expected missing-key error")


def test_cmc_quote_normalizes_response(monkeypatch):
    monkeypatch.setenv("CMC_API_KEY", "test-key")

    class Response:
        def raise_for_status(self): pass
        def json(self):
            return {"data": {"BTC": [{"quote": {"USD": {
                "price": 65000.0, "percent_change_24h": 1.2,
                "market_cap": 1, "volume_24h": 2, "last_updated": "2026-01-01T00:00:00Z"
            }}}]}}

    def fake_get(url, **kwargs):
        assert kwargs["headers"]["X-CMC_PRO_API_KEY"] == "test-key"
        assert kwargs["params"]["symbol"] == "BTC"
        return Response()

    monkeypatch.setattr("app.data.coinmarketcap.requests.get", fake_get)
    quote = get_cmc_quote("btc")
    assert quote["price"] == 65000.0
    assert quote["provider"] == "CoinMarketCap"


def test_futures_environment_endpoints():
    assert BinanceFuturesConfig("demo").base_url == "https://demo-fapi.binance.com"
    assert BinanceFuturesConfig("live").base_url == "https://fapi.binance.com"


def test_futures_rejects_invalid_environment():
    try:
        BinanceFuturesConfig.from_env("testnet-ish")
    except BinanceFuturesError:
        pass
    else:
        raise AssertionError("Expected invalid environment error")


def test_futures_symbol_and_interval_validation():
    client = BinanceUsdMFuturesClient(BinanceFuturesConfig("demo"))
    for call in (
        lambda: client.price("BTCUSD"),
        lambda: client.candles("BTCUSDT", "2m", 120),
        lambda: client.candles("BTCUSDT", "1m", 10),
    ):
        try:
            call()
        except BinanceFuturesError:
            pass
        else:
            raise AssertionError("Expected validation error")
