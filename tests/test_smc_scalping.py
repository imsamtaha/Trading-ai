import pytest

from app.analysis.smc import analyze_smc_scalping


def _candles():
    rows = []
    price = 100.0
    for i in range(60):
        drift = 0.15 if i % 7 < 4 else -0.08
        opening = price
        closing = price + drift
        rows.append({
            "open": opening, "high": max(opening, closing) + 0.35,
            "low": min(opening, closing) - 0.35, "close": closing,
            "volume": 100 + i,
        })
        price = closing
    return rows


def test_smc_scalping_is_descriptive_and_never_executable():
    result = analyze_smc_scalping(_candles())
    assert result["methodology"] == "ATLAS SMC Scalping v4.2"
    assert result["execution"] == "disabled"
    assert result["setup_status"] in {"WATCH", "NO_CONFIRMED_SETUP"}
    assert "limitations" in result


def test_smc_requires_minimum_history():
    with pytest.raises(ValueError, match="30 candles"):
        analyze_smc_scalping(_candles()[:20])


def test_smc_rejects_non_finite_ohlc():
    candles = _candles()
    candles[-1]["close"] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        analyze_smc_scalping(candles)


def test_smc_rejects_inconsistent_ohlc():
    candles = _candles()
    candles[-1]["high"] = 0
    with pytest.raises(ValueError, match="inconsistent"):
        analyze_smc_scalping(candles)
