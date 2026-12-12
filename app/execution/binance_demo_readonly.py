from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests

DEMO_REST_BASE_URL = "https://testnet.binance.vision/api"


class BinanceDemoBridgeError(RuntimeError):
    """Safe-to-display error from the read-only Binance Demo bridge."""


@dataclass(frozen=True)
class BinanceDemoReadOnlyConfig:
    api_key: str
    api_secret: str
    bridge_token: str
    base_url: str = DEMO_REST_BASE_URL
    timeout: float = 8.0

    @classmethod
    def from_env(cls) -> "BinanceDemoReadOnlyConfig":
        if os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() == "true":
            raise BinanceDemoBridgeError("ATLAS live trading must remain disabled.")
        if os.getenv("BINANCE_ENVIRONMENT", "demo").strip().lower() != "demo":
            raise BinanceDemoBridgeError("This bridge accepts Binance Demo credentials only.")
        base_url = os.getenv("BINANCE_REST_BASE_URL", DEMO_REST_BASE_URL).rstrip("/")
        if base_url != DEMO_REST_BASE_URL:
            raise BinanceDemoBridgeError("Only the official Binance Demo REST endpoint is permitted.")
        api_key = os.getenv("BINANCE_API_KEY", "").strip()
        api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
        bridge_token = os.getenv("ATLAS_BINANCE_DEMO_BRIDGE_TOKEN", "").strip()
        if not api_key or not api_secret or not bridge_token:
            raise BinanceDemoBridgeError("Demo API credentials and the private bridge token must be configured server-side.")
        return cls(api_key=api_key, api_secret=api_secret, bridge_token=bridge_token)


class BinanceDemoReadOnlyClient:
    """Signed account-read client. It deliberately exposes no order or trade methods."""

    def __init__(self, config: BinanceDemoReadOnlyConfig):
        if config.base_url.rstrip("/") != DEMO_REST_BASE_URL:
            raise BinanceDemoBridgeError("Only the official Binance Demo endpoint is permitted.")
        self.config = config

    def verify_bridge_token(self, supplied: str | None) -> bool:
        return bool(supplied) and hmac.compare_digest(self.config.bridge_token, supplied)

    def account_summary(self) -> dict[str, Any]:
        params = {"recvWindow": 5000, "timestamp": int(time.time() * 1000)}
        query = urlencode(params)
        params["signature"] = hmac.new(
            self.config.api_secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        try:
            response = requests.get(
                f"{self.config.base_url}/v3/account",
                params=params,
                headers={"X-MBX-APIKEY": self.config.api_key},
                timeout=self.config.timeout,
            )
            response.raise_for_status()
            account = response.json()
        except requests.RequestException as exc:
            raise BinanceDemoBridgeError("Binance Demo account verification failed; check connectivity and read-only API permissions.") from exc
        except ValueError as exc:
            raise BinanceDemoBridgeError("Binance Demo returned an invalid account response.") from exc
        if not isinstance(account, dict) or not isinstance(account.get("balances"), list):
            raise BinanceDemoBridgeError("Binance Demo account response was not in the expected format.")
        balances = []
        for item in account["balances"]:
            if not isinstance(item, dict):
                continue
            try:
                free = float(item.get("free", 0))
                locked = float(item.get("locked", 0))
            except (TypeError, ValueError):
                continue
            if free != 0 or locked != 0:
                balances.append({"asset": str(item.get("asset", "")), "free": free, "locked": locked})
        return {
            "provider": "Binance Spot Demo",
            "environment": "demo",
            "status": "connected",
            "account_type": account.get("accountType"),
            "can_trade": bool(account.get("canTrade", False)),
            "balances": balances,
            "order_execution": "disabled",
            "live_trading": False,
        }
