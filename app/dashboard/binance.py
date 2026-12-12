from __future__ import annotations

from datetime import datetime, timezone
import os
import re
from typing import Any

from fastapi import APIRouter, HTTPException

from app.data.market import get_candles, get_price
from app.data.binance_account import get_account_status
from app.analysis.technical import analyze_candles
from app.analysis.structure import analyze_structure
from app.strategies.signal import generate_signal

router = APIRouter(prefix="/dashboard", tags=["dashboard", "binance"])
_SYMBOL = re.compile(r"^[A-Z0-9]{2,16}USDT$")
_INTERVALS = {"5m", "15m", "30m", "1h", "4h", "1d"}
_DEFAULT_SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT")


@router.get("/binance-status")
def binance_status() -> dict[str, Any]:
    """Report the Binance market-data adapter state without exposing credentials."""
    environment = os.getenv("BINANCE_ENVIRONMENT", "demo").strip().lower()
    if environment == "live_read_only":
        configured = bool(os.getenv("BINANCE_LIVE_API_KEY") and os.getenv("BINANCE_LIVE_API_SECRET"))
    else:
        configured = bool(os.getenv("BINANCE_API_KEY") and os.getenv("BINANCE_API_SECRET"))
    return {
        "provider": "Binance Spot",
        "market_data": "public_rest",
        "status": "configured" if configured else "public_data_available",
        "account_auth_configured": configured,
        "account_access": "not_checked",
        "order_execution": "disabled",
        "environment": environment,
        "symbols": list(_DEFAULT_SYMBOLS),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "note": "Public prices and candles need no credentials. A separate signed account check verifies read access without returning balances or positions.",
    }


@router.get("/binance-account-status")
def binance_account_status() -> dict[str, Any]:
    """Verify signed Binance account read access without returning private balances."""
    try:
        return get_account_status()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Binance account verification failed. Check server-side credentials, environment, and API restrictions.",
        ) from exc


@router.get("/binance-market")
def binance_market(symbol: str = "BTCUSDT", interval: str = "1h", limit: int = 120) -> dict[str, Any]:
    """Return live Binance spot market data and deterministic ATLAS analysis; never places orders."""
    symbol = symbol.strip().upper()
    interval = interval.strip().lower()
    if not _SYMBOL.fullmatch(symbol):
        raise HTTPException(status_code=400, detail="Use a valid Binance USDT spot symbol, such as BTCUSDT.")
    if interval not in _INTERVALS:
        raise HTTPException(status_code=400, detail="Unsupported Binance candle interval.")
    if not 30 <= limit <= 500:
        raise HTTPException(status_code=400, detail="Limit must be between 30 and 500.")
    try:
        quote = get_price(symbol)
        market = get_candles(symbol, interval, limit)
        candles = market.get("candles", [])
        if len(candles) < 30:
            raise ValueError("Insufficient candle history for reliable analysis.")
        technical = analyze_candles(candles)
        structure = analyze_structure(candles)
        signal = generate_signal(technical, structure)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Binance market data or analysis is temporarily unavailable.") from exc

    return {
        "provider": "Binance Spot",
        "environment": "public_market_data",
        "symbol": symbol,
        "interval": interval,
        "price": quote.get("price"),
        "candles_count": len(candles),
        "candles": candles,
        "technical": technical,
        "structure": structure,
        "signal": signal,
        "as_of": datetime.now(timezone.utc).isoformat(),
        "execution": "disabled",
        "disclaimer": "Market analysis only. No account access, order placement, or performance guarantee.",
    }


@router.get("/binance-tickers")
def binance_tickers(symbols: str = "BTCUSDT,ETHUSDT,BNBUSDT,SOLUSDT,XRPUSDT,ADAUSDT") -> dict[str, Any]:
    """Return current public Binance Spot quotes for the dashboard price strip."""
    requested = [item.strip().upper() for item in symbols.split(",") if item.strip()]
    if not requested or len(requested) > 12 or any(not _SYMBOL.fullmatch(item) for item in requested):
        raise HTTPException(status_code=400, detail="Provide between 1 and 12 valid USDT spot symbols.")
    prices = []
    errors = []
    for symbol in requested:
        try:
            quote = get_price(symbol)
            prices.append({"symbol": symbol, "price": quote.get("price")})
        except Exception:
            errors.append(symbol)
    return {
        "provider": "Binance Spot",
        "market_data": "public_rest_poll",
        "prices": prices,
        "unavailable_symbols": errors,
        "as_of": datetime.now(timezone.utc).isoformat(),
        "execution": "disabled",
    }
