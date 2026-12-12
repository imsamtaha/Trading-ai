from __future__ import annotations

from math import isfinite
from typing import Any


def _valid_candles(candles: list[dict[str, Any]]) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    for candle in candles:
        row = {key: float(candle[key]) for key in ("open", "high", "low", "close", "volume")}
        if not all(isfinite(value) for value in row.values()):
            raise ValueError("Candle values must be finite.")
        if row["high"] < max(row["open"], row["close"], row["low"]) or row["low"] > min(row["open"], row["close"], row["high"]):
            raise ValueError("Candle OHLC values are inconsistent.")
        rows.append(row)
    if len(rows) < 30:
        raise ValueError("At least 30 candles are required for SMC scalping analysis.")
    return rows


def analyze_smc_scalping(candles: list[dict[str, Any]]) -> dict[str, Any]:
    """Deterministic, descriptive SMC feature extraction; never emits an executable order."""
    rows = _valid_candles(candles)
    window = rows[-80:]
    highs = [row["high"] for row in window]
    lows = [row["low"] for row in window]
    closes = [row["close"] for row in window]
    bodies = [abs(row["close"] - row["open"]) for row in window]
    true_ranges = [
        max(row["high"] - row["low"], abs(row["high"] - (window[i - 1]["close"] if i else row["close"])),
            abs(row["low"] - (window[i - 1]["close"] if i else row["close"])))
        for i, row in enumerate(window)
    ]
    atr = sum(true_ranges[-14:]) / min(14, len(true_ranges))
    if not isfinite(atr) or atr <= 0:
        raise ValueError("ATR could not be calculated from the supplied candles.")

    swings_high: list[tuple[int, float]] = []
    swings_low: list[tuple[int, float]] = []
    for i in range(2, len(window) - 2):
        if highs[i] > max(highs[i - 2:i]) and highs[i] > max(highs[i + 1:i + 3]):
            swings_high.append((i, highs[i]))
        if lows[i] < min(lows[i - 2:i]) and lows[i] < min(lows[i + 1:i + 3]):
            swings_low.append((i, lows[i]))

    last = window[-1]
    prior_high = max((price for _, price in swings_high[-5:]), default=None)
    prior_low = min((price for _, price in swings_low[-5:]), default=None)
    previous_close = closes[-2]
    bos: str | None = None
    if prior_high is not None and previous_close <= prior_high < last["close"]:
        bos = "BULLISH"
    elif prior_low is not None and previous_close >= prior_low > last["close"]:
        bos = "BEARISH"

    recent_highs = [price for _, price in swings_high[-3:]]
    recent_lows = [price for _, price in swings_low[-3:]]
    structure_bias = "NEUTRAL"
    if len(recent_highs) >= 2 and len(recent_lows) >= 2:
        if recent_highs[-1] > recent_highs[-2] and recent_lows[-1] > recent_lows[-2]:
            structure_bias = "BULLISH"
        elif recent_highs[-1] < recent_highs[-2] and recent_lows[-1] < recent_lows[-2]:
            structure_bias = "BEARISH"

    sweeps: list[dict[str, Any]] = []
    if prior_high is not None and last["high"] > prior_high and last["close"] < prior_high:
        sweeps.append({"side": "BUY_SIDE", "level": round(prior_high, 10), "reclaimed": True})
    if prior_low is not None and last["low"] < prior_low and last["close"] > prior_low:
        sweeps.append({"side": "SELL_SIDE", "level": round(prior_low, 10), "reclaimed": True})

    fair_value_gaps: list[dict[str, Any]] = []
    for i in range(max(2, len(window) - 12), len(window)):
        left, right = window[i - 2], window[i]
        if left["high"] < right["low"]:
            fair_value_gaps.append({"side": "BULLISH", "low": round(left["high"], 10), "high": round(right["low"], 10), "index": i})
        elif left["low"] > right["high"]:
            fair_value_gaps.append({"side": "BEARISH", "low": round(right["high"], 10), "high": round(left["low"], 10), "index": i})

    order_blocks: list[dict[str, Any]] = []
    displacement = bodies[-1] >= 1.2 * atr
    if displacement:
        direction = "BULLISH" if last["close"] > last["open"] else "BEARISH"
        for prior in reversed(window[-6:-1]):
            opposite = prior["close"] < prior["open"] if direction == "BULLISH" else prior["close"] > prior["open"]
            if opposite:
                order_blocks.append({"side": direction, "low": round(prior["low"], 10), "high": round(prior["high"], 10)})
                break

    evidence: list[str] = []
    if bos:
        evidence.append(f"{bos} break of structure on the selected timeframe")
    if sweeps:
        evidence.append("Recent wick-through and close-back liquidity sweep detected")
    if fair_value_gaps:
        evidence.append(f"{len(fair_value_gaps)} recent three-candle imbalance zone(s) detected")
    if order_blocks:
        evidence.append("Opposing candle before a high-range displacement identified as a candidate order block")
    if not evidence:
        evidence.append("No qualifying structure/liquidity confluence on the latest candles")

    if bos == "BULLISH" and (any(x["side"] == "SELL_SIDE" for x in sweeps) or any(x["side"] == "BULLISH" for x in fair_value_gaps)):
        bias = "BULLISH"
    elif bos == "BEARISH" and (any(x["side"] == "BUY_SIDE" for x in sweeps) or any(x["side"] == "BEARISH" for x in fair_value_gaps)):
        bias = "BEARISH"
    else:
        bias = structure_bias

    return {
        "methodology": "ATLAS SMC Scalping v4.2",
        "bias": bias,
        "structure_bias": structure_bias,
        "break_of_structure": bos,
        "liquidity_sweeps": sweeps,
        "fair_value_gaps": fair_value_gaps[-3:],
        "candidate_order_blocks": order_blocks,
        "atr_14": round(atr, 10),
        "last_close": round(last["close"], 10),
        "evidence": evidence,
        "setup_status": "WATCH" if bos and bias == bos else "NO_CONFIRMED_SETUP",
        "execution": "disabled",
        "limitations": [
            "SMC labels describe observable OHLC patterns; they do not identify institutional participants or prove intent.",
            "Candidate zones require forward testing, spread/fee modelling, and independent risk approval.",
            "This output is analysis only and is not a trade instruction."
        ]
    }
