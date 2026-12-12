"""Strictly isolated Binance Spot Demo Trading adapter.

This module intentionally has no production endpoint or live-account fallback.
All credentials are read server-side from environment variables.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import math
import os
import re
import time
from typing import Any
from urllib.parse import urlencode

import requests

DEMO_REST_BASE_URL = "https://demo-api.binance.com/api"
_SYMBOL = re.compile(r"^[A-Z0-9]{2,20}$")


class BinanceDemoError(RuntimeError):
    """Safe-to-display Binance demo adapter error."""


@dataclass(frozen=True)
class BinanceDemoConfig:
    api_key: str
    api_secret: str
    base_url: str = DEMO_REST_BASE_URL
    timeout: float = 10.0

    @classmethod
    def from_env(cls) -> "BinanceDemoConfig":
        environment = os.getenv("BINANCE_ENVIRONMENT", "demo").strip().lower()
        if environment != "demo":
            raise BinanceDemoError("Binance bridge accepts Demo Trading credentials only.")
        if os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() == "true":
            raise BinanceDemoError("ATLAS live trading must remain disabled.")
        base_url = os.getenv("BINANCE_REST_BASE_URL", DEMO_REST_BASE_URL).rstrip("/")
        if base_url != DEMO_REST_BASE_URL:
            raise BinanceDemoError("Production or custom Binance endpoints are not permitted.")
        api_key = os.getenv("BINANCE_API_KEY", "").strip()
        api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
        if not api_key or not api_secret:
            raise BinanceDemoError("Binance Demo API credentials are not configured.")
        return cls(api_key=api_key, api_secret=api_secret, base_url=DEMO_REST_BASE_URL)


class BinanceDemoClient:
    def __init__(self, config: BinanceDemoConfig):
        if config.base_url.rstrip("/") != DEMO_REST_BASE_URL:
            raise BinanceDemoError("Only the official Binance Demo endpoint is permitted.")
        self.config = config

    def _signed_request(self, method: str, path: str, params: dict[str, Any] | None = None) -> Any:
        values = dict(params or {})
        values["recvWindow"] = 5000
        values["timestamp"] = int(time.time() * 1000)
        query = urlencode(values, doseq=True)
        signature = hmac.new(
            self.config.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed_query = f"{query}&signature={signature}"
        try:
            response = requests.request(
                method.upper(),
                f"{self.config.base_url}/{path.lstrip('/')}?{signed_query}",
                params=None,
                headers={"X-MBX-APIKEY": self.config.api_key},
                timeout=self.config.timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            # Do not echo URLs, query strings, signatures, or provider payloads.
            raise BinanceDemoError("Binance Demo request failed; verify demo credentials and connectivity.") from exc
        except ValueError as exc:
            raise BinanceDemoError("Binance Demo returned an invalid response.") from exc

    def account(self) -> dict[str, Any]:
        result = self._signed_request("GET", "/v3/account")
        if not isinstance(result, dict):
            raise BinanceDemoError("Binance Demo account response was invalid.")
        return result

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        *,
        confirmed: bool = False,
    ) -> dict[str, Any]:
        if os.getenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "false").strip().lower() != "true":
            raise BinanceDemoError("Binance Demo order submission is disabled by policy.")
        if os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() == "true":
            raise BinanceDemoError("ATLAS live trading must remain disabled.")
        normalized_symbol = str(symbol).strip().upper()
        normalized_side = str(side).strip().upper()
        try:
            normalized_quantity = float(quantity)
        except (TypeError, ValueError) as exc:
            raise BinanceDemoError("Order quantity must be a positive finite number.") from exc
        if not _SYMBOL.fullmatch(normalized_symbol):
            raise BinanceDemoError("Invalid Binance Spot symbol.")
        if normalized_side not in {"BUY", "SELL"}:
            raise BinanceDemoError("Order side must be BUY or SELL.")
        if not math.isfinite(normalized_quantity) or normalized_quantity <= 0:
            raise BinanceDemoError("Order quantity must be a positive finite number.")
        if confirmed is not True:
            raise BinanceDemoError("Explicit demo-order confirmation is required.")
        result = self._signed_request(
            "POST",
            "/v3/order",
            {
                "symbol": normalized_symbol,
                "side": normalized_side,
                "type": "MARKET",
                "quantity": format(normalized_quantity, ".12g"),
                "newOrderRespType": "FULL",
            },
        )
        if not isinstance(result, dict):
            raise BinanceDemoError("Binance Demo order response was invalid.")
        return result
