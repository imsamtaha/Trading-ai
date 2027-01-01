from typing import Any
from pathlib import Path
from dotenv import load_dotenv

# Load Windows server configuration before constructing routers/services.
# Existing process environment variables retain precedence.
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import HTMLResponse, JSONResponse

from app.data.market import get_price, get_candles
from app.analysis.technical import analyze_candles
from app.analysis.structure import analyze_structure
from app.strategies.signal import generate_signal
from app.strategies.trade import create_trade_candidate
from app.ai.analyst import analyze_market
from app.execution.mt5 import MT5Broker, MT5Config, MT5ExecutionError
from app.execution.atlas import AtlasExecutionService, ExecutionPolicy
from app.execution.mt5_state import MT5CockpitAdapter
from app.database.repository import get_account, get_trades
from app.performance.metrics import calculate_metrics
from app.performance.observability import begin_request, end_request, new_request_id, record_request, snapshot as performance_snapshot
from app.dashboard import router as dashboard_router
from app.subscription import router as subscription_router
from app.billing import router as billing_router
from app.dashboard.preferences import router as preferences_router
from app.auth import router as auth_router


from app.execution.live_gate import LiveAuthorizationError


def _require_fxpro_manual_route(account: dict[str, Any]) -> None:
    """Public ATLAS policy: broker account access and manual execution are disabled."""
    raise LiveAuthorizationError(
        "FxPro MT5 account access and manual execution are unavailable in this public ATLAS workspace."
    )


observability_security = HTTPBasic(auto_error=False)


app = FastAPI(
    title="ATLAS Trading AI",
    description="Multi-asset AI trading analysis, decision support, and MT5 execution gateway",
    version="1.2.0",
)

app.include_router(dashboard_router)
app.include_router(subscription_router)
app.include_router(billing_router)
app.include_router(preferences_router)
app.include_router(auth_router)


@app.middleware("http")
async def dashboard_only_guard(request: Request, call_next):
    """Public-view safety mode.

    With ATLAS_DASHBOARD_ONLY=true, only the subscriber landing page, live
    read-only dashboard telemetry, health, and documentation routes are public.
    Execution/mutation endpoints remain blocked at the FastAPI origin.
    """
    import os

    path = request.url.path
    # The public workspace never accepts broker credentials or account/order requests.
    if (
        path.startswith("/api/mt5-demo/")
        or path.startswith("/api/demo-executive/")
        or path.startswith("/api/execution-guard/")
        or path.startswith("/mt5/")
        or path.startswith("/agent/")
        or path.startswith("/analysis/")
        or path.startswith("/execution/")
        or path.startswith("/orders/")
        or path.startswith("/strategy/")
        or path in {"/dashboard/state", "/dashboard/atlas", "/dashboard/mt5-state", "/dashboard/trader-view", "/dashboard/demo-status"}
    ):
        return JSONResponse(status_code=403, content={"detail": "Private broker telemetry and execution are unavailable in this public ATLAS workspace."})
    if path in {"/dashboard/atlas", "/dashboard/mt5-state", "/mt5/cockpit-state"}:
        return JSONResponse(status_code=403, content={"detail": "Shared MT5 telemetry is disabled."})

    dashboard_only = os.getenv("ATLAS_DASHBOARD_ONLY", "false").lower() == "true"
    if dashboard_only:
        allowed = (
            path.startswith("/billing/")
            or path.startswith("/auth/")
            or path.startswith("/api/")
            or path in {
                "/",
                "/health",
                "/login",
                "/logout",
                "/dashboard",
                "/dashboard/market-briefing",
                "/dashboard/binance-status",
                "/dashboard/binance-market",
                "/dashboard/binance-futures-public",
                "/dashboard/broker-modes",
                "/ui/agent-panel.js",
                "/connect/fxpro-mt5",
                "/connect/fxpro-mt5/status",
                "/connect/fxpro-mt5/verify",
                "/connect/fxpro",
                "/app/dashboard",
                "/ui/preferences.js",
                "/subscribe",
                "/subscription/request",
                "/subscription/mt5-request",
                "/docs",
                "/openapi.json",
                "/internal/performance",
            }
        )
        if not allowed:
            return JSONResponse(status_code=403, content={"detail": "Dashboard-only mode is enabled."})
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


@app.get("/", response_class=HTMLResponse)
def root():
    return HTMLResponse("<!doctype html><html><body><main><h1>ATLAS</h1><p>Private trading intelligence workspace.</p><a href='/login'>Enter ATLAS</a></main></body></html>")


@app.get("/health")
async def health():
    # Liveness must not wait for the worker pool used by broker/provider reads.
    return {"status": "healthy", "service": "atlas-trading-api"}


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


@app.post("/mt5/test-order")
def mt5_test_order(
    symbol: str,
    direction: str,
    volume: float,
    stop_loss: float,
    take_profit: float,
):
    """Route an order only through the private ATLAS execution gate.

    The default is dry-run; dashboard-only mode blocks this endpoint.
    """
    service = _mt5_service()
    try:
        service.broker.connect()
        decision = {
            "decision": direction.upper(),
            "confidence": 100.0,
            "risk_level": "LOW",
        }
        return service.execute(
            symbol=symbol.upper(),
            decision=decision,
            volume=volume,
            stop_loss=stop_loss,
            take_profit=take_profit,
        )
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
