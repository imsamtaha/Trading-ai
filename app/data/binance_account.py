from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests


_DEMO_BASE = "https://demo-api.binance.com/api"
_LIVE_BASE = "https://api.binance.com/api"
_TIMEOUT_SECONDS = 8


def _credentials() -> tuple[str, str, str, str]:
    environment = os.getenv("BINANCE_ENVIRONMENT", "demo").strip().lower()
    if environment == "demo":
        key = os.getenv("BINANCE_API_KEY", "").strip()
        secret = os.getenv("BINANCE_API_SECRET", "").strip()
        return environment, _DEMO_BASE, key, secret
    if environment == "live_read_only":
        if os.getenv("BINANCE_LIVE_READ_ONLY_ACK", "").strip().lower() != "true":
            raise ValueError("Live account access requires explicit read-only acknowledgement.")
        key = os.getenv("BINANCE_LIVE_API_KEY", "").strip()
        secret = os.getenv("BINANCE_LIVE_API_SECRET", "").strip()
        return environment, _LIVE_BASE, key, secret
    raise ValueError("BINANCE_ENVIRONMENT must be demo or live_read_only.")


def get_account_status() -> dict[str, Any]:
    """Verify signed Spot account read access; never returns balances or submits orders."""
    environment, base_url, api_key, api_secret = _credentials()
    base = {
        "provider": "Binance Spot",
        "environment": environment,
        "order_execution": "disabled",
        "balances_exposed": False,
    }
    if not api_key or not api_secret:
        return {**base, "status": "not_configured", "account_access": "not_checked"}

    params = {"recvWindow": 5000, "timestamp": int(time.time() * 1000)}
    payload = urlencode(params)
    params["signature"] = hmac.new(
        api_secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    response = requests.get(
        f"{base_url}/v3/account",
        params=params,
        headers={"X-MBX-APIKEY": api_key},
        timeout=_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    account = response.json()
    if not isinstance(account, dict) or not isinstance(account.get("accountType"), str):
        raise ValueError("Binance returned an unexpected account response.")

    return {
        **base,
        "status": "connected",
        "account_access": "signed_read_endpoint_verified",
        "account_type": account["accountType"],
        "credential_permissions": "must_be_restricted_to_read_only_in_binance",
        "permission_scope_verified": False,
    }
