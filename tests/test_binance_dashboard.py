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


def test_binance_scalping_returns_multitimeframe_research_only(monkeypatch):
    candles = [{"open_time": i, "open": 1, "high": 2, "low": 0.5, "close": 1.5, "volume": 10, "close_time": i + 1} for i in range(40)]
    monkeypatch.setattr(binance, "get_price", lambda symbol: {"symbol": symbol, "price": 1.5})
    monkeypatch.setattr(binance, "get_candles", lambda symbol, interval, limit: {"candles": candles})
    monkeypatch.setattr(binance, "analyze_smc_scalping", lambda rows: {"bias": "BULLISH", "execution": "disabled", "break_of_structure": None})
    monkeypatch.setattr(binance, "analyze_candles", lambda rows: {"trend": "bullish"})
    monkeypatch.setattr(binance, "analyze_structure", lambda rows: {"structure": "bullish"})

    result = binance.binance_scalping("btcusdt", "1m", 40)

    assert result["strategy_profile"] == "ATLAS Council v4.2 SMC Scalping research"
    assert result["higher_timeframe_alignment"] is True
    assert result["setup_status"] == "WATCH"
    assert set(result["timeframe_analysis"]) == {"1m", "5m", "15m", "30m", "1h"}
    assert result["execution"] == "disabled"


@pytest.mark.parametrize("interval", ["1h", "1d", ""])
def test_binance_scalping_rejects_non_entry_timeframes(interval):
    with pytest.raises(HTTPException) as error:
        binance.binance_scalping("BTCUSDT", interval, 40)
    assert error.value.status_code == 400


def test_binance_demo_account_requires_private_bridge_token(monkeypatch):
    class Client:
        def verify_bridge_token(self, supplied):
            return False

    monkeypatch.setattr(binance, "_demo_client", lambda: Client())
    with pytest.raises(HTTPException) as error:
        binance.binance_demo_account("wrong-token")
    assert error.value.status_code == 403
