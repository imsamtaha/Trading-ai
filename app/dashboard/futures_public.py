"""Credential-free public USDⓈ-M futures reference data for ATLAS research UI.

This module has no account/authentication or order endpoints. It requests only
public ticker and candlestick resources and labels all output as reference data.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/dashboard", tags=["dashboard", "public-market-data"])
_SYMBOLS = {"BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"}
_INTERVALS = {"1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"}
_BASE_URL = "https://fapi.binance.com"
_MAX_RESPONSE_BYTES = 512_000


class PublicFuturesDataError(RuntimeError):
    """Raised when public market reference data is malformed or unavailable."""


def _fetch_json(path: str, params: dict[str, str]) -> Any:
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        f"{_BASE_URL}{path}?{query}",
        headers={"Accept": "application/json", "User-Agent": "ATLAS-INTELLIGENT-public-data/1.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=7) as response:
            raw = response.read(_MAX_RESPONSE_BYTES + 1)
        if len(raw) > _MAX_RESPONSE_BYTES:
            raise PublicFuturesDataError("Public data response exceeded the size limit.")
        return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise PublicFuturesDataError(f"Public market provider returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise PublicFuturesDataError("Public market provider is temporarily unavailable.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PublicFuturesDataError("Public market provider returned invalid data.") from None


def _number(value: object, *, positive: bool = False) -> float:
    if isinstance(value, bool):
        raise PublicFuturesDataError("Market provider returned an invalid numeric field.")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise PublicFuturesDataError("Market provider returned an invalid numeric field.") from None
    if not math.isfinite(result) or (positive and result <= 0):
        raise PublicFuturesDataError("Market provider returned an invalid numeric field.")
    return result


@router.get("/binance-futures-public")
def binance_futures_public(symbol: str = "BTCUSDT", interval: str = "15m", limit: int = 120) -> dict[str, Any]:
    """Fetch public Futures ticker/klines only; never reads an account or submits an order."""
    symbol = symbol.strip().upper()
    interval = interval.strip().lower()
    if symbol not in _SYMBOLS:
        raise HTTPException(status_code=400, detail="Unsupported public reference symbol.")
    if interval not in _INTERVALS:
        raise HTTPException(status_code=400, detail="Unsupported candle interval.")
    if isinstance(limit, bool) or not 30 <= limit <= 240:
        raise HTTPException(status_code=400, detail="Limit must be between 30 and 240.")

    try:
        ticker = _fetch_json("/fapi/v1/ticker/24hr", {"symbol": symbol})
        raw_candles = _fetch_json("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": str(limit)})
        if not isinstance(ticker, dict) or not isinstance(raw_candles, list) or len(raw_candles) < 30:
            raise PublicFuturesDataError("Public market provider returned incomplete data.")
        candles = []
        for row in raw_candles:
            if not isinstance(row, list) or len(row) < 6:
                raise PublicFuturesDataError("Public candle data was malformed.")
            timestamp_ms = int(row[0])
            if timestamp_ms <= 0:
                raise PublicFuturesDataError("Public candle timestamp was invalid.")
            candles.append({
                "time": timestamp_ms // 1000,
                "open": _number(row[1], positive=True),
                "high": _number(row[2], positive=True),
                "low": _number(row[3], positive=True),
                "close": _number(row[4], positive=True),
                "volume": _number(row[5]),
            })
        result = {
            "provider": "Binance USDⓈ-M Futures public REST",
            "data_scope": "PUBLIC_MARKET_REFERENCE_ONLY",
            "symbol": symbol,
            "interval": interval,
            "quote": {
                "last_price": _number(ticker.get("lastPrice"), positive=True),
                "price_change_percent_24h": _number(ticker.get("priceChangePercent")),
                "high_price_24h": _number(ticker.get("highPrice"), positive=True),
                "low_price_24h": _number(ticker.get("lowPrice"), positive=True),
                "base_volume_24h": _number(ticker.get("volume")),
                "quote_volume_24h": _number(ticker.get("quoteVolume")),
                "open_time": int(ticker.get("openTime", 0)),
                "close_time": int(ticker.get("closeTime", 0)),
            },
            "candles": candles,
            "candles_count": len(candles),
            "as_of": datetime.fromtimestamp(int(ticker.get("closeTime", 0)) / 1000, timezone.utc).isoformat(),
            "account_access": "NOT_AVAILABLE",
            "order_execution": "DISABLED",
            "disclaimer": "Public market information for educational review only. No account access, order submission, or trading recommendations.",
        }
        if result["quote"]["open_time"] <= 0 or result["quote"]["close_time"] <= 0:
            raise PublicFuturesDataError("Ticker timestamps were unavailable.")
        return result
    except (PublicFuturesDataError, TypeError, ValueError, OverflowError) as exc:
        raise HTTPException(status_code=503, detail="Public Futures reference data is temporarily unavailable.") from exc
