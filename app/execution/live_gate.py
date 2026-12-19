"""Owner authorization and one-time confirmation for private MT5 live orders.

A live order must be prepared and then explicitly confirmed within a short
window. Confirmations are bound to the exact account and order payload, stored
as hashes, and atomically consumed to prevent replay.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Mapping


class LiveAuthorizationError(ValueError):
    pass


ACCOUNT_TRADE_MODE_DEMO = 0
ACCOUNT_TRADE_MODE_CONTEST = 1
ACCOUNT_TRADE_MODE_REAL = 2


def _owner_token(authorization: str | None) -> None:
    token = os.getenv("ATLAS_OWNER_EXECUTION_TOKEN", "")
    if not token or not authorization or not authorization.startswith("Bearer "):
        raise LiveAuthorizationError("Owner authorization is not configured or missing.")
    supplied = authorization.removeprefix("Bearer ")
    if not hmac.compare_digest(supplied, token):
        raise LiveAuthorizationError("Owner authorization failed.")


def _validate_account(account: object) -> dict:
    login = os.getenv("ATLAS_OWNER_MT5_LOGIN", "")
    server = os.getenv("ATLAS_OWNER_MT5_SERVER") or os.getenv("MT5_SERVER", "")
    if not login or not login.isdecimal() or not server.strip():
        raise LiveAuthorizationError("Authorized owner MT5 login and server must be configured.")
    if (account is None or int(getattr(account, "login", -1)) != int(login)
            or str(getattr(account, "server", "")).strip() != server.strip()):
        raise LiveAuthorizationError("Active MT5 account does not match the authorized owner login and server.")
    if int(getattr(account, "trade_mode", -1)) != ACCOUNT_TRADE_MODE_REAL:
        raise LiveAuthorizationError("The active MT5 account is not a real account.")
    if not bool(getattr(account, "trade_allowed", False)):
        raise LiveAuthorizationError("The active MT5 account does not allow trading.")
    return {"login": int(login), "server": server.strip(), "trade_mode": ACCOUNT_TRADE_MODE_REAL}


def authorize_live_order(*, authorization: str | None, confirmed: bool, account: object) -> None:
    """Backward-compatible strict owner/account check; no longer sufficient alone."""
    _owner_token(authorization)
    _validate_account(account)
    if not confirmed:
        raise LiveAuthorizationError("Explicit order confirmation is required.")


def _db_path() -> Path:
    return Path(os.getenv(
        "ATLAS_LIVE_CONFIRMATION_DB",
        str(Path.home() / ".atlas" / "live-confirmations.sqlite3"),
    ))


def _initialize_confirmation_schema(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS live_confirmations (
        token_hash TEXT PRIMARY KEY, account_identity TEXT NOT NULL,
        order_payload TEXT NOT NULL, created_at REAL NOT NULL,
        expires_at REAL NOT NULL, consumed_at REAL
    )""")
    columns = {row[1] for row in db.execute("PRAGMA table_info(live_confirmations)")}
    if "account_identity" not in columns and "account_login" in columns:
        # Upgrade journals created by the earlier login-only confirmation schema.
        db.execute(
            "ALTER TABLE live_confirmations RENAME COLUMN account_login TO account_identity"
        )
        columns.remove("account_login")
        columns.add("account_identity")
    if not {"token_hash", "account_identity", "order_payload", "created_at",
            "expires_at", "consumed_at"}.issubset(columns):
        raise sqlite3.DatabaseError("Unsupported live confirmation journal schema.")


def _canonical_order(order: Mapping) -> str:
    if not isinstance(order, Mapping):
        raise LiveAuthorizationError("Order confirmation payload is invalid.")
    allowed = {"symbol", "direction", "volume", "stop_loss", "take_profit", "expected_entry"}
    if set(order) != allowed:
        raise LiveAuthorizationError("Order confirmation must include exactly symbol, direction, volume, stop_loss and take_profit.")
    try:
        normalized = {
            "symbol": str(order["symbol"]).strip().upper(),
            "direction": str(order["direction"]).strip().upper(),
            "volume": format(float(order["volume"]), ".12g"),
            "stop_loss": format(float(order["stop_loss"]), ".12g"),
            "take_profit": format(float(order["take_profit"]), ".12g"),
            "expected_entry": format(float(order["expected_entry"]), ".12g"),
        }
    except (TypeError, ValueError, OverflowError) as exc:
        raise LiveAuthorizationError("Order confirmation values are invalid.") from exc
    if (not normalized["symbol"] or normalized["direction"] not in {"BUY", "SELL"}
            or not all(float(normalized[key]) > 0 for key in ("volume", "stop_loss", "take_profit", "expected_entry"))
            or not all(__import__("math").isfinite(float(normalized[key]))
                       for key in ("volume", "stop_loss", "take_profit", "expected_entry"))):
        raise LiveAuthorizationError("Order confirmation values must be finite and positive.")
    return json.dumps(normalized, sort_keys=True, separators=(",", ":"))


def issue_live_order_confirmation(
    *, authorization: str | None, account: object, order: Mapping, ttl_seconds: int = 120
) -> dict:
    """Issue a short-lived challenge bound to one real account and exact order."""
    _owner_token(authorization)
    account_identity = _validate_account(account)
    if os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() != "true":
        raise LiveAuthorizationError("Live trading is disabled by the runtime kill switch.")
    if os.getenv("ATLAS_LIVE_CONFIRMATION_ENABLED", "false").strip().lower() != "true":
        raise LiveAuthorizationError("Owner-confirmed live execution has not been enabled by the operator.")
    if isinstance(ttl_seconds, bool) or not 1 <= int(ttl_seconds) <= 300:
        raise LiveAuthorizationError("Confirmation lifetime must be between 1 and 300 seconds.")
    payload = _canonical_order(order)
    confirmation = secrets.token_urlsafe(32)
    digest = hashlib.sha256(confirmation.encode("utf-8")).hexdigest()
    now = time.time()
    path = _db_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=5)) as db:
            db.execute("PRAGMA synchronous=FULL")
            _initialize_confirmation_schema(db)
            db.execute(
                "INSERT INTO live_confirmations VALUES (?, ?, ?, ?, ?, NULL)",
                (digest, json.dumps(account_identity, sort_keys=True), payload, now, now + int(ttl_seconds)),
            )
            db.commit()
    except (OSError, sqlite3.Error) as exc:
        raise LiveAuthorizationError("Confirmation journal unavailable; live order refused.") from exc
    return {
        "confirmation_id": confirmation,
        "expires_at": now + int(ttl_seconds),
        "expires_in_seconds": int(ttl_seconds),
        "account": account_identity,
        "order": json.loads(payload),
        "requires_second_confirmation": True,
    }


def consume_live_order_confirmation(
    *, authorization: str | None, account: object, order: Mapping, confirmation_id: str
) -> None:
    """Atomically consume an unexpired, exact-match owner confirmation once."""
    _owner_token(authorization)
    account_identity = _validate_account(account)
    if os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() != "true":
        raise LiveAuthorizationError("Live trading is disabled by the runtime kill switch.")
    if os.getenv("ATLAS_LIVE_CONFIRMATION_ENABLED", "false").strip().lower() != "true":
        raise LiveAuthorizationError("Owner-confirmed live execution is not enabled.")
    if not isinstance(confirmation_id, str) or not confirmation_id:
        raise LiveAuthorizationError("A one-time order confirmation is required.")
    digest = hashlib.sha256(confirmation_id.encode("utf-8")).hexdigest()
    payload = _canonical_order(order)
    try:
        with closing(sqlite3.connect(_db_path(), timeout=5, isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT account_identity, order_payload, expires_at, consumed_at "
                "FROM live_confirmations WHERE token_hash=?",
                (digest,),
            ).fetchone()
            if row is None:
                raise LiveAuthorizationError("Confirmation is invalid or already used.")
            if row[0] != json.dumps(account_identity, sort_keys=True) or row[1] != payload:
                raise LiveAuthorizationError("Confirmation does not match this account and exact order.")
            if row[3] is not None:
                raise LiveAuthorizationError("Confirmation has already been used.")
            if float(row[2]) < time.time():
                raise LiveAuthorizationError("Confirmation expired; prepare the order again.")
            db.execute(
                "UPDATE live_confirmations SET consumed_at=? WHERE token_hash=? AND consumed_at IS NULL",
                (time.time(), digest),
            )
            db.commit()
    except LiveAuthorizationError:
        raise
    except (OSError, sqlite3.Error) as exc:
        raise LiveAuthorizationError("Confirmation journal unavailable; live order refused.") from exc
