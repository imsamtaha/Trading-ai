from __future__ import annotations

import hmac
import os
from typing import Any

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from app.execution.binance_demo import (
    BinanceDemoClient,
    BinanceDemoConfig,
    BinanceDemoError,
)

router = APIRouter(prefix="/dashboard", tags=["binance-demo"])


class DemoOrderRequest(BaseModel):
    symbol: str = Field(min_length=2, max_length=20)
    side: str
    quantity: float = Field(gt=0, allow_inf_nan=False)
    confirmed: bool = False


def _require_bridge_token(token: str | None) -> None:
    expected = os.getenv("ATLAS_BINANCE_DEMO_BRIDGE_TOKEN", "")
    if not expected or not token or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=403, detail="Binance Demo bridge authorization required.")


def _client() -> BinanceDemoClient:
    try:
        return BinanceDemoClient(BinanceDemoConfig.from_env())
    except BinanceDemoError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/binance-demo-status")
def binance_demo_status() -> dict[str, Any]:
    credentials_configured = bool(
        os.getenv("BINANCE_API_KEY") and os.getenv("BINANCE_API_SECRET")
    )
    bridge_token_configured = bool(os.getenv("ATLAS_BINANCE_DEMO_BRIDGE_TOKEN"))
    environment = os.getenv("BINANCE_ENVIRONMENT", "demo").strip().lower()
    enabled = os.getenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "false").lower() == "true"
    live_trading = os.getenv("ATLAS_LIVE_TRADING", "false").lower() == "true"
    if live_trading:
        bridge = "blocked_by_live_policy"
    elif environment != "demo":
        bridge = "blocked_by_environment"
    elif credentials_configured and bridge_token_configured:
        bridge = "credentials_present_unverified"
    else:
        bridge = "awaiting_demo_credentials_or_bridge_token"
    return {
        "provider": "Binance Spot Demo",
        "environment": environment,
        "credentials_configured": credentials_configured,
        "bridge_token_configured": bridge_token_configured,
        "bridge": bridge,
        "demo_order_submission_enabled": enabled and not live_trading and environment == "demo" and credentials_configured and bridge_token_configured,
        "production_endpoint_allowed": False,
        "atlas_live_trading": live_trading,
        "note": "Demo API only. Real-money trading is not available through this bridge.",
    }


@router.get("/binance-demo-account")
def binance_demo_account(
    x_atlas_demo_token: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_bridge_token(x_atlas_demo_token)
    try:
        account = _client().account()
    except BinanceDemoError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "environment": "demo",
        "can_trade": bool(account.get("canTrade", False)),
        "account_type": account.get("accountType"),
        "balances": account.get("balances", []),
        "permissions": account.get("permissions", []),
        "execution": "binance_demo_only",
    }


@router.post("/binance-demo-order")
def binance_demo_order(
    request: DemoOrderRequest,
    x_atlas_demo_token: str | None = Header(default=None),
) -> dict[str, Any]:
    _require_bridge_token(x_atlas_demo_token)
    if os.getenv("ATLAS_BINANCE_DEMO_TRADING_ENABLED", "false").lower() != "true":
        raise HTTPException(status_code=403, detail="Binance Demo order submission is disabled.")
    try:
        result = _client().place_market_order(
            request.symbol,
            request.side,
            request.quantity,
            confirmed=request.confirmed,
        )
    except BinanceDemoError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return {
        "environment": "demo",
        "execution": "binance_demo_only",
        "order": result,
        "real_money": False,
    }
