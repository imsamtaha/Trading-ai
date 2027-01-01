from pathlib import Path
from types import SimpleNamespace
from dotenv import load_dotenv

# Load Windows server configuration before constructing routers/services.
# Existing process environment variables retain precedence.
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from app.website import router as website_router
from app.owner_dashboard import router as owner_dashboard_router

from app.data.market import get_price, get_candles
from app.analysis.technical import analyze_candles
from app.analysis.structure import analyze_structure
from app.strategies.signal import generate_signal
from app.strategies.trade import create_trade_candidate
from app.ai.analyst import analyze_market
from app.execution.mt5 import MT5Broker, MT5Config, MT5ExecutionError
from app.execution.atlas import AtlasExecutionService, ExecutionPolicy
from app.execution.auto import AutoExecutionCoordinator
from app.execution.broker_routing import available_brokers, resolve_broker_route, BrokerRouteError
from app.execution.live_gate import (
    LiveAuthorizationError, issue_live_order_confirmation, consume_live_order_confirmation,
)
from app.execution.mt5_state import MT5CockpitAdapter
from app.database.repository import get_account, get_trades
from app.performance.metrics import calculate_metrics
from app.performance.observability import begin_request, end_request, new_request_id, record_request, snapshot as performance_snapshot
from app.dashboard import router as dashboard_router
from app.subscription import router as subscription_router
from app.billing import router as billing_router
from app.dashboard.preferences import router as preferences_router
from app.agent.api import router as agent_router
from app.agent.edge_v3 import router as edge_v3_router
from app.evolution.api import router as evolution_router, engine as evolution_engine


observability_security = HTTPBasic(auto_error=False)


app = FastAPI(
    title="ATLAS ULTIMATE",
    description="Unified multi-asset AI trading intelligence, decision support, and MT5 gateway",
    version="1.8.1",
)

app.include_router(dashboard_router)
app.include_router(subscription_router)
app.include_router(billing_router)
app.include_router(preferences_router)
app.include_router(agent_router)
app.include_router(edge_v3_router)
app.include_router(evolution_router)
app.include_router(website_router)
app.include_router(owner_dashboard_router)


@app.middleware("http")
async def dashboard_only_guard(request: Request, call_next):
    # Public ATLAS build: block all broker-account telemetry and execution at the HTTP edge.
    import os
    from fastapi.responses import JSONResponse
    if os.getenv("ATLAS_PUBLIC_PAPER_ONLY", "true").strip().lower() == "true":
        path = request.url.path
        if (
            path.startswith("/mt5/")
            or path.startswith("/api/mt5-demo/")
            or path in {"/dashboard/binance-demo-account", "/dashboard/binance-futures-account"}
        ):
            return JSONResponse(
                status_code=403,
                content={"detail": "Broker account access and order execution are unavailable in this public ATLAS workspace."},
            )

    """Allow public reads and gated analysis while blocking unauthorized writes."""
    import os

    if os.getenv("ATLAS_DASHBOARD_ONLY", "false").lower() == "true":
        path = request.url.path
        read_paths = {
            "/", "/centers", "/centers/", "/atlas-ultimate", "/health", "/api", "/subscribe", "/connect/fxpro", "/connect/fxpro-mt5", "/connect/fxpro-mt5/status", "/dashboard/broker-modes",
            "/traders", "/traders/", "/council/btc-2026-08-31.html",
            "/ui/preferences.js", "/ui/agent-panel.js", "/ui/demo-panel.js", "/ui/setups-panel.js",
            "/dashboard", "/dashboard/",             "/dashboard/demo-status", "/dashboard/trader-view",
            "/sam", "/sam/", "/sam/api/snapshot", "/sam/api/accounts", "/dashboard/active-setups",
            "/dashboard/market-briefing", "/dashboard/markets", "/dashboard/binance-status", "/dashboard/binance-market", "/dashboard/binance-futures-public", 
            "/agent/v3/policy", "/agent/v3/status", "/agent/capabilities", "/agent/titan/policy", "/agent/right-hand/capabilities", "/agent/right-hand/tools",
            "/billing/methods", "/billing/plans", "/billing/whish/watch", "/billing/whish/reader", "/billing/whish/pro",
            "/evolution/status", "/runtime/status", "/brokers",
            "/docs", "/openapi.json", "/internal/performance",
        }
        analysis_paths = {"/agent/v3/evaluate","/agent/decision", "/agent/titan/analyze", "/agent/titan/review", "/agent/right-hand/plan", "/agent/right-hand/chat"}
        broker_policy_preview = request.method == "POST" and path == "/brokers/preview"
        fxpro_demo_verify = request.method == "POST" and path == "/connect/fxpro-mt5/verify"
        paper_demo_execute = (
            request.method == "POST"
            and path == "/agent/paper/execute"
            and os.getenv("ATLAS_LIVE_DEMO", "false").lower() == "true"
            and os.getenv("ATLAS_AGENT_PAPER_EXECUTION_ENABLED", "false").lower() == "true"
        )
        whish_request = (
            request.method == "POST"
            and path.startswith("/billing/whish/")
            and path.endswith("/request")
            and os.getenv("ATLAS_WHISH_ENABLED", "false").lower() == "true"
        )
        public_analysis_enabled = (
            os.getenv("ATLAS_PUBLIC_ANALYSIS_ENABLED", "true").lower() == "true"
        )
        allowed = (
            request.method in {"GET", "HEAD"}
            and (path in read_paths or path.startswith("/assets/"))
        ) or broker_policy_preview or whish_request or fxpro_demo_verify or paper_demo_execute or (
            public_analysis_enabled
            and request.method == "POST"
            and path in analysis_paths
        )
        if not allowed:
            return JSONResponse(
                status_code=403,
                content={"detail": "Dashboard-only mode is enabled."},
            )
    return await call_next(request)


@app.middleware("http")
async def performance_telemetry(request: Request, call_next):
    """Collect bounded route-level timings without inspecting request data."""
    from time import perf_counter

    if request.url.path == "/internal/performance":
        return await call_next(request)
    request_id = new_request_id()
    context_token = begin_request(request_id)
    started = perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        route = request.scope.get("route")
        route_template = getattr(route, "path", "unmatched")
        record_request(route_template, status_code, (perf_counter() - started) * 1000.0)
        end_request(context_token)


@app.get("/internal/performance")
def internal_performance(
    credentials: HTTPBasicCredentials | None = Depends(observability_security),
):
    """Owner-only performance summary; disabled unless explicitly enabled."""
    import os
    import secrets

    if os.getenv("ATLAS_OBSERVABILITY_ENABLED", "false").lower() != "true":
        raise HTTPException(status_code=404, detail="Not found.")
    expected_user = os.getenv("ATLAS_OWNER_DASHBOARD_USER", "")
    expected_password = os.getenv("ATLAS_OWNER_DASHBOARD_PASSWORD", "")
    if (
        not expected_user
        or not expected_password
        or credentials is None
        or not secrets.compare_digest(credentials.username, expected_user)
        or not secrets.compare_digest(credentials.password, expected_password)
    ):
        raise HTTPException(
            status_code=401,
            detail="Owner authentication required.",
            headers={"WWW-Authenticate": "Basic"},
        )
    return performance_snapshot()


def _mt5_service() -> AtlasExecutionService:
    config = MT5Config.from_env()
    policy = ExecutionPolicy(
        enabled=not config.dry_run,
        min_confidence=55.0,
        max_risk_level="MEDIUM",
        allow_buy=True,
        allow_sell=True,
    )
    return AtlasExecutionService(broker=MT5Broker(config), policy=policy)


def _redact_cockpit_state(state: dict) -> dict:
    account_id = str(state.get("account", {}).get("id", ""))
    masked = f"***{account_id[-4:]}" if account_id else "***"
    state["account"]["id"] = masked
    state["broker"]["account_id"] = masked
    return state


@app.get("/api")
def root():
    import os
    mode = "live_demo" if os.getenv("ATLAS_LIVE_DEMO", "false").lower() == "true" else "live_gateway_disabled_by_default"
    return {
        "system": "ATLAS ULTIMATE",
        "status": "online",
        "mode": mode,
        "version": "1.8.1",
        "main_ui": "/",
        "mt5_cockpit": "/mt5/cockpit-state",
        "market_briefing": "/dashboard/market-briefing",
        "agent": "/agent/capabilities",
        "right_hand": "/agent/right-hand/capabilities",
        "right_hand_chat": "/agent/right-hand/chat",
        "right_hand_tools": "/agent/right-hand/tools",
        "evolution": "/evolution/status",
        "runtime_status": "/runtime/status",
    }


class BrokerPolicyPreviewRequest(BaseModel):
    broker_id: str
    account_id: str = "preview"
    mode: str = "signals_only"


@app.post("/brokers/preview")
def broker_policy_preview(payload: BrokerPolicyPreviewRequest):
    """Return a policy preview only; this endpoint never persists settings or sends orders."""
    try:
        route = resolve_broker_route(
            broker_id=payload.broker_id,
            account_id=payload.account_id,
            mode=payload.mode,
        )
    except BrokerRouteError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "broker_id": route.broker_id,
        "account_id": route.account_id,
        "mode": route.mode,
        "may_submit_orders": route.may_submit_orders,
        "requires_one_time_confirmation": route.requires_one_time_confirmation,
        "status": "read_only" if route.mode == "signals_only" else ("ready" if route.may_submit_orders else "locked"),
        "policy_only": True,
    }


@app.get("/brokers")
def broker_catalog():
    """Expose registered broker choices and readiness without account secrets."""
    import os

    return {
        "brokers": available_brokers(),
        "default_mode": "signals_only",
        "live_execution_enabled": os.getenv("ATLAS_LIVE_TRADING", "false").strip().lower() == "true",
        "automatic_execution_enabled": os.getenv("ATLAS_AUTO_EXECUTION_ENABLED", "false").strip().lower() == "true",
    }


@app.get("/health")
def health():
    return {"status": "healthy", "service": "atlas-ultimate-api"}


@app.get("/runtime/status")
def runtime_status():
    auto = AutoExecutionCoordinator()
    return {
        "status": "online",
        "version": "1.8.1",
        "auto_execution": auto.status(),
        "evolution": evolution_engine.status(),
        "evolution_influences_decisions": False,
        "pipeline": [
            "atlas_decision",
            "risk_manager",
            "execution_gate",
            "mt5",
        ],
    }




@app.get("/market/{symbol}")
def market(symbol: str):
    try:
        return get_price(symbol.upper())
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/market/{symbol}/candles")
def candles(symbol: str, interval: str = "1h", limit: int = 100):
    try:
        return get_candles(symbol.upper(), interval, limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/analysis/{symbol}")
def analysis(symbol: str, interval: str = "1h", limit: int = 100):
    try:
        market_data = get_candles(symbol.upper(), interval, limit)
        candles_data = market_data["candles"]
        technical = analyze_candles(candles_data)
        structure = analyze_structure(candles_data)
        signal = generate_signal(technical, structure)
        trade = create_trade_candidate(signal, technical)
        ai_analysis = analyze_market(
            symbol=market_data["symbol"],
            interval=market_data["interval"],
            technical=technical,
            structure=structure,
            signal=signal,
            trade=trade,
        )
        return {
            "symbol": market_data["symbol"],
            "interval": market_data["interval"],
            "candles": market_data["count"],
            "technical": technical,
            "structure": structure,
            "signal": signal,
            "trade": trade,
            "ai_analysis": ai_analysis,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/mt5/status")
def mt5_status():
    broker = MT5Broker(MT5Config.from_env())
    try:
        account = broker.connect()
        return {
            "status": "connected",
            "account": account,
            "execution": _mt5_service().status(),
        }
    except MT5ExecutionError as exc:
        return {
            "status": "offline",
            "error": str(exc),
            "execution": _mt5_service().status(),
        }
    finally:
        broker.disconnect()


@app.get("/mt5/cockpit-state")
def mt5_cockpit_state():
    adapter = MT5CockpitAdapter()
    try:
        state = adapter.snapshot()
        return _redact_cockpit_state(state)
    except MT5ExecutionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        adapter.broker.disconnect()


@app.get("/mt5/positions")
def mt5_positions():
    broker = MT5Broker(MT5Config.from_env())
    try:
        broker.connect()
        return {"positions": broker.positions()}
    except MT5ExecutionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        broker.disconnect()


@app.get("/mt5/quote/{symbol}")
def mt5_quote(symbol: str):
    broker = MT5Broker(MT5Config.from_env())
    try:
        broker.connect()
        return broker.quote(symbol.upper())
    except MT5ExecutionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        broker.disconnect()


def _require_fxpro_manual_route(account: dict) -> None:
    """Require the broker-specific manual route gate before any live MT5 action."""
    account_id = f"{int(account['login'])}@{str(account['server']).strip()}"
    try:
        route = resolve_broker_route(
            broker_id="fxpro_mt5",
            account_id=account_id,
            mode="manual",
        )
    except BrokerRouteError as exc:
        raise LiveAuthorizationError(str(exc)) from exc
    if not route.may_submit_orders or not route.requires_one_time_confirmation:
        raise LiveAuthorizationError(
            "FxPro manual live execution is locked. The global live switch, "
            "one-time confirmation, and FxPro manual readiness gate must all be enabled."
        )


def _live_order_preflight(service, symbol, direction, volume, stop_loss, take_profit):
    """Recompute deterministic broker/account risk immediately before a live send."""
    import math
    import os

    broker = service.broker
    side = str(direction).upper()
    symbol = str(symbol).upper()
    if side not in {"BUY", "SELL"}:
        raise LiveAuthorizationError("Direction must be BUY or SELL.")
    if not all(math.isfinite(float(value)) and float(value) > 0
               for value in (volume, stop_loss, take_profit)):
        raise LiveAuthorizationError("Volume, stop loss and take profit must be finite and positive.")

    quote = broker.quote(symbol)
    broker._require_fresh_quote(quote)
    entry = float(quote["ask"] if side == "BUY" else quote["bid"])
    if side == "BUY" and not (stop_loss < entry < take_profit):
        raise LiveAuthorizationError("BUY requires stop_loss < live entry < take_profit.")
    if side == "SELL" and not (take_profit < entry < stop_loss):
        raise LiveAuthorizationError("SELL requires take_profit < live entry < stop_loss.")
    reward = abs(float(take_profit) - entry)
    risk_distance = abs(entry - float(stop_loss))
    if risk_distance <= 0 or reward / risk_distance < 1.5:
        raise LiveAuthorizationError("Live order requires a minimum 1.5:1 reward/risk ratio.")

    snapshot = broker.risk_snapshot()
    equity = float(snapshot["equity"])
    if not math.isfinite(equity) or equity <= 0:
        raise LiveAuthorizationError("Account equity is unavailable; live order refused.")
    requested_cash_risk = broker.cash_risk(symbol, entry, float(stop_loss), float(volume))
    max_order_risk_pct = float(os.getenv("ATLAS_MAX_ORDER_RISK_PCT", "0.50"))
    max_total_open_risk_pct = float(os.getenv("ATLAS_MAX_TOTAL_OPEN_RISK_PCT", "2.00"))
    max_daily_loss_pct = float(os.getenv("ATLAS_MAX_DAILY_LOSS_PCT", "3.00"))
    if not all(math.isfinite(v) and v > 0 for v in
               (max_order_risk_pct, max_total_open_risk_pct, max_daily_loss_pct)):
        raise LiveAuthorizationError("Configured live risk limits are invalid.")
    max_cash_risk = equity * max_order_risk_pct / 100.0
    if requested_cash_risk > max_cash_risk + 1e-8:
        raise LiveAuthorizationError("Order exceeds the configured per-trade cash-risk limit.")
    daily_loss_pct = max(0.0, -float(snapshot["daily_realized_pnl"])) / float(snapshot["daily_start_capital"]) * 100.0
    if daily_loss_pct >= max_daily_loss_pct:
        raise LiveAuthorizationError("Daily loss limit reached; live trading is halted.")
    projected_open_risk_pct = float(snapshot["open_risk_percent"]) + requested_cash_risk / equity * 100.0
    if projected_open_risk_pct > max_total_open_risk_pct:
        raise LiveAuthorizationError("Order would exceed the aggregate open-risk limit.")

    return {
        "entry": entry,
        "max_cash_risk": max_cash_risk,
        "account_identity": {
            "login": int(snapshot["login"]),
            "server": str(snapshot["server"]),
            "trade_mode": int(snapshot["trade_mode"]),
        },
        "position_fingerprint": snapshot["position_fingerprint"],
        "risk_preview": {
            "equity": equity,
            "requested_cash_risk": requested_cash_risk,
            "max_cash_risk": max_cash_risk,
            "daily_loss_pct": daily_loss_pct,
            "projected_open_risk_pct": projected_open_risk_pct,
            "max_total_open_risk_pct": max_total_open_risk_pct,
            "risk_reward": reward / risk_distance,
            "quote": quote,
        },
    }


@app.post("/mt5/prepare-order")
def mt5_prepare_order(
    symbol: str,
    direction: str,
    volume: float,
    stop_loss: float,
    take_profit: float,
    authorization: str | None = Header(default=None),
):
    """Create a short-lived owner confirmation after live risk preflight."""
    service = _mt5_service()
    if service.broker.config.dry_run:
        raise HTTPException(status_code=403, detail="Live execution is disabled.")
    try:
        account = service.broker.connect()
        _require_fxpro_manual_route(account)
        account_obj = SimpleNamespace(**{
            "login": account["login"], "server": account["server"],
            "trade_mode": account["trade_mode"], "trade_allowed": account["trade_allowed"],
        })
        preview = _live_order_preflight(service, symbol, direction, volume, stop_loss, take_profit)
        order = {
            "symbol": symbol.upper(), "direction": direction.upper(), "volume": volume,
            "stop_loss": stop_loss, "take_profit": take_profit, "expected_entry": preview["entry"],
        }
        challenge = issue_live_order_confirmation(
            authorization=authorization, account=account_obj, order=order, ttl_seconds=120
        )
        return {**challenge, "risk_preview": preview["risk_preview"],
                "confirmation_instruction": "Review this exact order, then submit its confirmation_id to /mt5/test-order."}
    except LiveAuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except MT5ExecutionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        service.broker.disconnect()


@app.post("/mt5/test-order")
def mt5_test_order(
    symbol: str,
    direction: str,
    volume: float,
    stop_loss: float,
    take_profit: float,
    confirmation_id: str,
    authorization: str | None = Header(default=None),
):
    """Submit only the exact owner-confirmed order after a second risk check."""
    service = _mt5_service()
    if service.broker.config.dry_run:
        raise HTTPException(status_code=403, detail="Live execution is disabled.")
    try:
        account = service.broker.connect()
        _require_fxpro_manual_route(account)
        account_obj = SimpleNamespace(**{
            "login": account["login"], "server": account["server"],
            "trade_mode": account["trade_mode"], "trade_allowed": account["trade_allowed"],
        })
        preview = _live_order_preflight(service, symbol, direction, volume, stop_loss, take_profit)
        order = {
            "symbol": symbol.upper(), "direction": direction.upper(), "volume": volume,
            "stop_loss": stop_loss, "take_profit": take_profit, "expected_entry": preview["entry"],
        }
        consume_live_order_confirmation(
            authorization=authorization, account=account_obj, order=order,
            confirmation_id=confirmation_id,
        )
        decision = {"decision": direction.upper(), "confidence": 100.0, "risk_level": "LOW"}
        return service.execute(
            symbol=symbol.upper(), decision=decision, volume=volume,
            stop_loss=stop_loss, take_profit=take_profit,
            max_cash_risk=preview["max_cash_risk"],
            expected_entry=preview["entry"],
            max_entry_deviation=max(float(preview["risk_preview"]["quote"]["point"]) * 10.0, 1e-8),
            expected_account=preview["account_identity"],
            one_position_per_symbol=True,
            expected_position_fingerprint=preview["position_fingerprint"],
        )
    except LiveAuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except MT5ExecutionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        service.broker.disconnect()


@app.get("/performance/{account_id}")
def performance(account_id: int):
    account = get_account(account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Paper account not found.")
    trades = get_trades(account_id)
    metrics = calculate_metrics(trades, initial_balance=account["initial_balance"])
    return {
        "account_id": account_id,
        "account": account,
        "metrics": metrics,
        "trades": trades,
    }

