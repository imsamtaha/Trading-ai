"""Fail-closed broker selection and per-account execution-mode policy.

This module resolves a requested route; it does not submit orders. Provider
adapters must still authenticate the broker account and enforce their own
order validation, risk limits, idempotency, and audit logging.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


class BrokerRouteError(ValueError):
    """Raised when a broker route is unknown or not enabled by policy."""


@dataclass(frozen=True)
class BrokerRoute:
    broker_id: str
    account_id: str
    mode: str
    may_submit_orders: bool
    requires_one_time_confirmation: bool


# Readiness is a code-level capability, not a UI claim or environment toggle.
# Binance Futures currently has public/account-read functionality only; cTrader
# has no adapter yet. FxPro uses the existing MT5 execution path and live gate.
_BROKERS = (
    {
        "id": "binance_usdm_futures",
        "name": "Binance USDⓈ-M Futures",
        "account_auth": "Binance API credentials",
        "order_submission_ready": False,
        "manual_flag": "ATLAS_BINANCE_USDM_FUTURES_MANUAL_READY",
        "auto_flag": "ATLAS_BINANCE_USDM_FUTURES_AUTO_READY",
    },
    {
        "id": "fxpro_mt5",
        "name": "FxPro MT5",
        "account_auth": "MT5 login, server, and owner identity",
        "order_submission_ready": True,
        "manual_flag": "ATLAS_FXPRO_MT5_MANUAL_READY",
        "auto_flag": "ATLAS_FXPRO_MT5_AUTO_READY",
    },
    {
        "id": "ctrader",
        "name": "cTrader",
        "account_auth": "cTrader Open API OAuth and account identity",
        "order_submission_ready": False,
        "manual_flag": "ATLAS_CTRADER_MANUAL_READY",
        "auto_flag": "ATLAS_CTRADER_AUTO_READY",
    },
)


def _enabled(name: str) -> bool:
    return os.getenv(name, "false").strip().lower() == "true"


def available_brokers() -> list[dict[str, str | bool]]:
    """Return safe UI metadata without exposing credentials or enabling trading."""
    return [
        {
            "id": item["id"],
            "name": item["name"],
            "account_auth": item["account_auth"],
            "order_submission_ready": item["order_submission_ready"],
        }
        for item in _BROKERS
    ]


def resolve_broker_route(*, broker_id: str, account_id: str, mode: str) -> BrokerRoute:
    """Resolve one broker/account route with independent manual/auto policy."""
    broker = next((item for item in _BROKERS if item["id"] == broker_id), None)
    if broker is None:
        raise BrokerRouteError("Unsupported broker. Select a broker from the registered list.")
    if not isinstance(account_id, str) or not account_id.strip():
        raise BrokerRouteError("A broker account identifier is required.")
    if mode not in {"signals_only", "manual", "automatic"}:
        raise BrokerRouteError("Mode must be signals_only, manual, or automatic.")

    if mode == "signals_only":
        return BrokerRoute(
            broker_id=broker_id,
            account_id=account_id.strip(),
            mode=mode,
            may_submit_orders=False,
            requires_one_time_confirmation=False,
        )

    # Even a configured broker flag cannot override missing adapter capability.
    if not broker["order_submission_ready"] or not _enabled("ATLAS_LIVE_TRADING"):
        return BrokerRoute(broker_id, account_id.strip(), mode, False, mode == "manual")

    if mode == "manual":
        ready = (
            _enabled("ATLAS_LIVE_CONFIRMATION_ENABLED")
            and _enabled(broker["manual_flag"])
        )
        return BrokerRoute(
            broker_id, account_id.strip(), mode, ready, True
        )

    # Automatic mode is separately gated; a manual approval flag never enables it.
    ready = (
        _enabled("ATLAS_AUTO_EXECUTION_ENABLED")
        and _enabled(broker["auto_flag"])
    )
    return BrokerRoute(
        broker_id, account_id.strip(), mode, ready, False
    )
