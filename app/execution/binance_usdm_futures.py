from __future__ import annotations

import hashlib
import hmac
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import requests

FUTURES_BASES = {
    "demo": "https://demo-fapi.binance.com",
    "live": "https://fapi.binance.com",
}


class BinanceFuturesError(RuntimeError):
    """Safe-to-display Binance USDⓈ-M Futures adapter error."""


@dataclass(frozen=True)
class BinanceFuturesConfig:
    environment: str
    api_key: str = ""
    api_secret: str = ""
    timeout: float = 8.0

    @property
    def base_url(self) -> str:
        return FUTURES_BASES[self.environment]

    @classmethod
    def from_env(cls, environment: str) -> "BinanceFuturesConfig":
        env = environment.strip().lower()
        if env not in FUTURES_BASES:
            raise BinanceFuturesError("Futures environment must be demo or live.")
        prefix = "BINANCE_FUTURES_DEMO" if env == "demo" else "BINANCE_FUTURES_LIVE"
        key, secret = os.getenv(f"{prefix}_API_KEY", "").strip(), os.getenv(f"{prefix}_API_SECRET", "").strip()
        return cls(environment=env, api_key=key, api_secret=secret)


class BinanceUsdMFuturesClient:
    """USDⓈ-M Futures public market data and signed account-read adapter.

    This client intentionally has no order-submission method. Live trading remains
    disabled until a separately reviewed execution implementation and safety policy exist.
    """

    def __init__(self, config: BinanceFuturesConfig):
        if config.environment not in FUTURES_BASES:
            raise BinanceFuturesError("Unsupported Binance Futures environment.")
        self.config = config

    def _get(self, path: str, params: dict[str, Any] | None = None, signed: bool = False) -> Any:
        query = dict(params or {})
        headers: dict[str, str] = {}
        if signed:
            if not self.config.api_key or not self.config.api_secret:
                raise BinanceFuturesError("Futures account credentials are not configured.")
            query["timestamp"] = int(time.time() * 1000)
            query["recvWindow"] = 5000
            encoded = urlencode(query)
            query["signature"] = hmac.new(self.config.api_secret.encode(), encoded.encode(), hashlib.sha256).hexdigest()
            headers["X-MBX-APIKEY"] = self.config.api_key
        try:
            response = requests.get(self.config.base_url + path, params=query, headers=headers, timeout=self.config.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            raise BinanceFuturesError("Binance USDⓈ-M Futures request failed.") from exc
        except ValueError as exc:
            raise BinanceFuturesError("Binance USDⓈ-M Futures returned invalid JSON.") from exc

    def price(self, symbol: str) -> dict[str, Any]:
        symbol = symbol.strip().upper()
        if not symbol.isalnum() or not symbol.endswith("USDT"):
            raise BinanceFuturesError("Use a valid USDT-margined Futures symbol, such as BTCUSDT.")
        data = self._get("/fapi/v1/ticker/price", {"symbol": symbol})
        return {"symbol": symbol, "price": float(data["price"]), "exchange": "Binance USDⓈ-M Futures", "environment": self.config.environment}

    def candles(self, symbol: str, interval: str = "1m", limit: int = 120) -> list[list[Any]]:
        symbol = symbol.strip().upper()
        if not symbol.isalnum() or not symbol.endswith("USDT"):
            raise BinanceFuturesError("Use a valid USDT-margined Futures symbol.")
        if interval not in {"1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"} or not 30 <= limit <= 500:
            raise BinanceFuturesError("Unsupported Futures candle interval or limit.")
        data = self._get("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit})
        if not isinstance(data, list):
            raise BinanceFuturesError("Unexpected Futures candle response.")
        return data

    def account(self) -> dict[str, Any]:
        data = self._get("/fapi/v2/account", signed=True)
        if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
            raise BinanceFuturesError("Unexpected Futures account response.")
        return {
            "exchange": "Binance USDⓈ-M Futures",
            "environment": self.config.environment,
            "total_wallet_balance": data.get("totalWalletBalance"),
            "total_unrealized_profit": data.get("totalUnrealizedProfit"),
            "available_balance": data.get("availableBalance"),
            "assets": [a for a in data["assets"] if float(a.get("walletBalance", 0) or 0) != 0],
            "positions": [p for p in data.get("positions", []) if float(p.get("positionAmt", 0) or 0) != 0],
            "order_execution": "disabled",
        }
