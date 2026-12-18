from __future__ import annotations

import os
from typing import Any

import requests

CMC_QUOTES_URL = "https://pro-api.coinmarketcap.com/v2/cryptocurrency/quotes/latest"


class CoinMarketCapError(RuntimeError):
    """Safe-to-display CoinMarketCap data-provider error."""


def get_cmc_quote(symbol: str, convert: str = "USD", timeout: float = 8.0) -> dict[str, Any]:
    """Fetch a current CMC quote. Requires a server-side CMC_API_KEY."""
    api_key = os.getenv("CMC_API_KEY", "").strip()
    if not api_key:
        raise CoinMarketCapError("CoinMarketCap API key is not configured on the server.")
    symbol = symbol.strip().upper()
    if not symbol.isalpha() or not 2 <= len(symbol) <= 12:
        raise CoinMarketCapError("Invalid CoinMarketCap asset symbol.")
    try:
        response = requests.get(
            CMC_QUOTES_URL,
            params={"symbol": symbol, "convert": convert.upper()},
            headers={"X-CMC_PRO_API_KEY": api_key, "Accept": "application/json"},
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise CoinMarketCapError("CoinMarketCap quote request failed.") from exc
    except ValueError as exc:
        raise CoinMarketCapError("CoinMarketCap returned invalid JSON.") from exc

    rows = payload.get("data", {}).get(symbol)
    if not isinstance(rows, list) or not rows:
        raise CoinMarketCapError("CoinMarketCap did not return a quote for this asset.")
    quote = (rows[0].get("quote") or {}).get(convert.upper())
    if not isinstance(quote, dict) or quote.get("price") is None:
        raise CoinMarketCapError("CoinMarketCap quote is unavailable for this conversion.")
    return {
        "provider": "CoinMarketCap",
        "symbol": symbol,
        "convert": convert.upper(),
        "price": float(quote["price"]),
        "percent_change_24h": quote.get("percent_change_24h"),
        "market_cap": quote.get("market_cap"),
        "volume_24h": quote.get("volume_24h"),
        "last_updated": quote.get("last_updated"),
        "is_delayed_or_plan_limited": True,
        "note": "CMC quotes are market-data aggregates; freshness and update frequency depend on the CMC plan.",
    }
