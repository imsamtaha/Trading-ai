from __future__ import annotations

from datetime import datetime, timezone
import os
import re
from typing import Any

from fastapi import APIRouter, Header, HTTPException

from app.data.market import get_candles, get_price
from app.analysis.technical import analyze_candles
from app.analysis.structure import analyze_structure
from app.strategies.signal import generate_signal
from app.analysis.smc import analyze_smc_scalping
from app.execution.binance_demo_readonly import BinanceDemoBridgeError, BinanceDemoReadOnlyClient, BinanceDemoReadOnlyConfig

router = APIRouter(prefix="/dashboard", tags=["dashboard", "binance"])
_SYMBOL = re.compile(r"^[A-Z0-9]{2,16}USDT$")
_INTERVALS = {"1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"}
_DEFAULT_SYMBOLS = ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT")


@router.get("/binance-status")
def binance_status() -> dict[str, Any]:
    """Report the Binance market-data adapter state without exposing credentials."""
    configured = bool(os.getenv("BINANCE_API_KEY") and os.getenv("BINANCE_API_SECRET"))
    return {
        "provider": "Binance Spot",
        "market_data": "public_rest",
        "status": "configured" if configured else "public_data_available",
        "account_auth_configured": configured,
        "account_access": "not_checked",
        "order_execution": "disabled",
        "environment": os.getenv("BINANCE_ENVIRONMENT", "public"),
        "symbols": list(_DEFAULT_SYMBOLS),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "note": "Public prices and candles do not require API credentials. Account balances require separately configured server-side credentials.",
    }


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


@router.get("/binance-scalping")
def binance_scalping(symbol: str = "BTCUSDT", interval: str = "1m", limit: int = 180) -> dict[str, Any]:
    """Return multi-timeframe Binance SMC research; 1m/3m/5m are entry timing, never standalone bias."""
    symbol = symbol.strip().upper()
    interval = interval.strip().lower()
    if not _SYMBOL.fullmatch(symbol):
        raise HTTPException(status_code=400, detail="Use a valid Binance USDT spot symbol, such as BTCUSDT.")
    if interval not in {"1m", "3m", "5m"}:
        raise HTTPException(status_code=400, detail="Scalping entry timing supports 1m, 3m, or 5m candles only.")
    if not 30 <= limit <= 500:
        raise HTTPException(status_code=400, detail="Limit must be between 30 and 500.")
    try:
        quote = get_price(symbol)
        entry_market = get_candles(symbol, interval, limit)
        entry_candles = entry_market.get("candles", [])
        smc_by_timeframe: dict[str, Any] = {interval: analyze_smc_scalping(entry_candles)}
        context_frames = ("5m", "15m", "30m", "1h")
        for timeframe in context_frames:
            market = get_candles(symbol, timeframe, limit)
            smc_by_timeframe[timeframe] = analyze_smc_scalping(market.get("candles", []))
        higher_biases = [smc_by_timeframe[timeframe]["bias"] for timeframe in context_frames]
        directional = [bias for bias in higher_biases if bias in {"BULLISH", "BEARISH"}]
        aligned = len(directional) == len(context_frames) and len(set(directional)) == 1
        higher_bias = directional[0] if aligned else "MIXED_OR_NEUTRAL"
        entry_bias = smc_by_timeframe[interval]["bias"]
        setup_status = "WATCH" if aligned and entry_bias == higher_bias else "WAIT_FOR_ALIGNMENT"
        five_minute_candles = get_candles(symbol, "5m", limit).get("candles", [])
        technical = analyze_candles(five_minute_candles)
        structure = analyze_structure(five_minute_candles)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Binance scalping data or analysis is temporarily unavailable.") from exc
    return {
        "provider": "Binance Spot", "environment": "public_market_data",
        "strategy_profile": "ATLAS Council v4.2 SMC Scalping research",
        "strategy": "scalping_smc", "symbol": symbol, "interval": interval,
        "price": quote.get("price"), "candles_count": len(entry_candles), "candles": entry_candles,
        "technical": technical, "structure": structure,
        "smc": smc_by_timeframe[interval], "timeframe_analysis": smc_by_timeframe,
        "higher_timeframe_bias": higher_bias, "higher_timeframe_alignment": aligned,
        "setup_status": setup_status,
        "as_of": datetime.now(timezone.utc).isoformat(), "execution": "disabled",
        "disclaimer": "Research output only. Higher timeframes determine bias; lower timeframe is entry timing only. No account access, order placement, or performance guarantee."
    }


def _demo_client() -> BinanceDemoReadOnlyClient:
    try:
        return BinanceDemoReadOnlyClient(BinanceDemoReadOnlyConfig.from_env())
    except BinanceDemoBridgeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/binance-demo-status")
def binance_demo_status() -> dict[str, Any]:
    """Expose configuration readiness only; never claim account access without a signed check."""
    live_trading_enabled = os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() == "true"
    configured = bool(
        not live_trading_enabled
        and os.getenv("BINANCE_ENVIRONMENT", "demo").strip().lower() == "demo"
        and os.getenv("BINANCE_API_KEY")
        and os.getenv("BINANCE_API_SECRET")
        and os.getenv("ATLAS_BINANCE_DEMO_BRIDGE_TOKEN")
        and os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() != "true"
        and os.getenv("BINANCE_REST_BASE_URL", "https://testnet.binance.vision/api").rstrip("/") == "https://testnet.binance.vision/api"
    )
    return {
        "provider": "Binance Spot Demo",
        "environment": "demo",
        "bridge": "credentials_configured_unverified" if configured else "awaiting_demo_credentials_or_private_token",
        "account_access": "not_checked",
        "order_execution": "disabled",
        "live_trading": live_trading_enabled,
    }


@router.get("/binance-demo-account")
def binance_demo_account(x_atlas_demo_token: str | None = Header(default=None)) -> dict[str, Any]:
    """Read-only private Demo account summary, protected by a server-side bridge token."""
    client = _demo_client()
    if not client.verify_bridge_token(x_atlas_demo_token):
        raise HTTPException(status_code=403, detail="Binance Demo bridge authorization required.")
    try:
        return client.account_summary()
    except BinanceDemoBridgeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
