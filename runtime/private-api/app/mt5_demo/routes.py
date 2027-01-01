"""Broker account endpoints intentionally disabled for the public ATLAS workspace.

The API exposes no credential intake, account attach, account status, order
activation, or order submission. Public market reference data lives in the
separate dashboard public-data router.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/mt5-demo", tags=["mt5-demo"])


def _disabled() -> None:
    raise HTTPException(
        status_code=410,
        detail="Broker account connections and order execution are unavailable in this public ATLAS workspace. Use public market data and paper-only research.",
    )


@router.post("/connect")
def connect_demo() -> None:
    _disabled()


@router.post("/connect-real")
def connect_real_read_only() -> None:
    _disabled()


@router.post("/disconnect")
def disconnect_demo() -> dict[str, Any]:
    return {
        "connected": False,
        "mode": "PAPER_ONLY",
        "execution": "DISABLED",
        "message": "No broker session is connected in this workspace.",
    }


@router.get("/state")
def demo_state() -> dict[str, Any]:
    return {
        "connected": False,
        "mode": "PAPER_ONLY",
        "execution": "DISABLED",
        "account": None,
        "positions": [],
        "message": "Broker account status is unavailable in this workspace.",
    }


@router.get("/trading-state")
def trading_state() -> dict[str, Any]:
    return {
        "enabled": False,
        "account_type": None,
        "execution": "DISABLED",
        "reason": "Broker order execution is unavailable in this workspace.",
    }


@router.post("/activate-trading")
def activate_trading() -> None:
    _disabled()


@router.post("/order")
def manual_order() -> None:
    _disabled()


def _service():
    """Compatibility import only; broker services are unavailable in public ATLAS."""
    raise HTTPException(
        status_code=410,
        detail="Broker account services and execution are disabled in this public ATLAS workspace.",
    )
