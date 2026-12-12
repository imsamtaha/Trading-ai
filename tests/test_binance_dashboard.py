from fastapi import HTTPException
import pytest

from app.dashboard import binance


def test_binance_market_returns_read_only_analysis(monkeypatch):
    candles = [{"open_time": i, "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 10, "close_time": i + 1} for i in range(40)]
    monkeypatch.setattr(binance, "get_price", lambda symbol: {"symbol": symbol, "price": 1.5})
    monkeypatch.setattr(binance, "get_candles", lambda symbol, interval, limit: {"candles": candles})
    monkeypatch.setattr(binance, "analyze_candles", lambda rows: {"trend": "bullish"})
    monkeypatch.setattr(binance, "analyze_structure", lambda rows: {"structure": "BOS"})
    monkeypatch.setattr(binance, "generate_signal", lambda technical, structure: {"decision": "HOLD"})

    result = binance.binance_market("btcusdt", "1h", 40)

    assert result["provider"] == "Binance Spot"
    assert result["symbol"] == "BTCUSDT"
    assert result["price"] == 1.5
    assert result["signal"]["decision"] == "HOLD"
    assert result["execution"] == "disabled"


@pytest.mark.parametrize("symbol", ["XAUUSD", "BTC/USD", ""])
def test_binance_market_rejects_non_usdt_spot_symbols(symbol):
    with pytest.raises(HTTPException) as error:
        binance.binance_market(symbol, "1h", 40)
    assert error.value.status_code == 400


def test_binance_market_status_never_claims_account_connected(monkeypatch):
    monkeypatch.delenv("BINANCE_API_KEY", raising=False)
    monkeypatch.delenv("BINANCE_API_SECRET", raising=False)
    result = binance.binance_status()
    assert result["status"] == "public_data_available"
    assert result["account_access"] == "not_checked"
    assert result["order_execution"] == "disabled"


def test_binance_tickers_returns_current_quotes(monkeypatch):
    monkeypatch.setattr(
        binance,
        "get_price",
        lambda symbol: {"symbol": symbol, "price": 100.0 + len(symbol)},
    )
    result = binance.binance_tickers("BTCUSDT,ETHUSDT")
    assert result["market_data"] == "public_rest_poll"
    assert [item["symbol"] for item in result["prices"]] == ["BTCUSDT", "ETHUSDT"]
    assert result["execution"] == "disabled"


def test_binance_tickers_rejects_invalid_or_oversized_symbol_lists():
    with pytest.raises(HTTPException) as invalid:
        binance.binance_tickers("BTC/USD")
    assert invalid.value.status_code == 400
    with pytest.raises(HTTPException) as too_many:
        binance.binance_tickers(",".join(["BTCUSDT"] * 13))
    assert too_many.value.status_code == 400
