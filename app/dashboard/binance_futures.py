from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any

from fastapi import APIRouter, HTTPException

from app.data.coinmarketcap import CoinMarketCapError, get_cmc_quote
from app.execution.binance_usdm_futures import BinanceFuturesConfig, BinanceFuturesError, BinanceUsdMFuturesClient

router = APIRouter(prefix="/dashboard", tags=["binance", "futures", "coinmarketcap"])
_SYMBOL = re.compile(r"^[A-Z0-9]{2,16}USDT$")


@router.get("/market-data-cmc")
def market_data_cmc(symbol: str = "BTC", convert: str = "USD") -> dict[str, Any]:
    """Return latest CoinMarketCap aggregate quote for a crypto asset."""
    try:
        quote = get_cmc_quote(symbol, convert)
    except CoinMarketCapError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {**quote, "as_of": datetime.now(timezone.utc).isoformat()}


@router.get("/binance-futures-market")
def binance_futures_market(
    symbol: str = "BTCUSDT",
    interval: str = "1m",
    limit: int = 120,
    environment: str = "demo",
) -> dict[str, Any]:
    """Return CMC aggregate quote alongside Binance USDⓈ-M Futures execution-market reference."""
    symbol = symbol.strip().upper()
    if not _SYMBOL.fullmatch(symbol):
        raise HTTPException(status_code=400, detail="Use a valid USDT-margined Futures symbol, such as BTCUSDT.")
    try:
        client = BinanceUsdMFuturesClient(BinanceFuturesConfig.from_env(environment))
        exchange_quote = client.price(symbol)
        candles = client.candles(symbol, interval, limit)
        cmc_quote = get_cmc_quote(symbol[:-4], "USD")
    except (BinanceFuturesError, CoinMarketCapError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "symbol": symbol,
        "market_type": "USDⓈ-M Futures",
        "environment": environment,
        "primary_market_data": cmc_quote,
        "binance_execution_reference": exchange_quote,
        "price_difference": {
            "cmc_usd_minus_binance_usdt": cmc_quote["price"] - exchange_quote["price"],
            "note": "USD aggregate versus USDT contract quote; this is an informational basis difference, not an executable arbitrage signal.",
        },
        "candles": candles,
        "candles_count": len(candles),
        "as_of": datetime.now(timezone.utc).isoformat(),
        "order_execution": "disabled",
    }


@router.get("/binance-futures-account")
def binance_futures_account(environment: str = "demo") -> dict[str, Any]:
    """Read-only authenticated USDⓈ-M Futures account snapshot; no orders are placed."""
    try:
        client = BinanceUsdMFuturesClient(BinanceFuturesConfig.from_env(environment))
        return client.account()
    except BinanceFuturesError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
