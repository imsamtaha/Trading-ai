from fastapi import APIRouter

from app.dashboard.api import router as api_router
from app.dashboard.binance import router as binance_router
from app.dashboard.binance_futures import router as binance_futures_router
from app.dashboard.futures_public import router as futures_public_router
from app.dashboard.agent_panel import router as agent_panel_router
from app.dashboard.demo_panel import router as demo_panel_router
from app.dashboard.broker_modes import router as broker_modes_router
from app.dashboard.fxpro_onboarding import router as fxpro_onboarding_router
from app.dashboard.setups_panel import router as setups_panel_router

router = APIRouter()
CANONICAL_ATLAS_PATH = "/"
LEGACY_ATLAS_PATH = "/atlas-ultimate"

router.include_router(api_router)
router.include_router(binance_router)
router.include_router(binance_futures_router)
router.include_router(futures_public_router)
router.include_router(agent_panel_router)
router.include_router(demo_panel_router)
router.include_router(broker_modes_router)
router.include_router(setups_panel_router)
router.include_router(fxpro_onboarding_router)

__all__ = ["router", "mt5_state", "CANONICAL_ATLAS_PATH", "LEGACY_ATLAS_PATH"]

ATLAS_DEMO_SYMBOLS = ["XAUUSD", "GAS", "XAGUSD", "EURUSD", "XRPUSDT", "SOLUSDT"]


@router.get("/dashboard/mt5-state")
def mt5_state():
    """Static paper-only provider state; never reads an MT5 account or terminal."""
    return {
        "status": "PAPER_ONLY",
        "mode": "READ_ONLY",
        "execution": "DISABLED",
        "account": None,
        "positions": [],
        "symbols": [],
        "open_positions": 0,
        "services": {
            "mt5": "NOT_CONNECTED",
            "execution_gate": "DISABLED",
            "subscriber_access": "READ_ONLY",
        },
        "disclaimer": "No broker account is connected or queried by this public workspace.",
    }


def _demo_regime_from_technical(technical):
    from app.intelligence.regime.engine import MarketRegimeEngine, MarketState
    direction = {"bullish": 0.8, "bearish": -0.8}
    price = float(technical.get("price") or 0)
    atr = float((technical.get("indicators") or {}).get("atr_14") or 0)
    state = MarketState(trend_score=direction.get(str(technical.get("trend", "")).lower(), 0.0), momentum_score=direction.get(str(technical.get("momentum", "")).lower(), 0.0), volatility_score=min(1.0, max(0.0, atr / price * 10)) if price > 0 else 0.0, volume_score={"high": 0.8, "normal": 0.0, "low": -0.5}.get(str(technical.get("volume_state", "")).lower(), 0.0), event_risk_score=0.0, risk_sentiment_score=0.0)
    result = MarketRegimeEngine().analyze(state)
    result["context_limitations"] = ["News and risk sentiment are not evaluated."]
    return result


def _analyze_demo_symbol(symbol, interval, account_balance):
    from app.data.market import get_candles
    from app.analysis.technical import analyze_candles
    from app.analysis.structure import analyze_structure
    from app.strategies.signal import generate_signal
    from app.strategies.trade import create_trade_candidate
    market = get_candles(symbol, interval, 120)
    technical = analyze_candles(market["candles"])
    structure = analyze_structure(market["candles"])
    signal = generate_signal(technical, structure)
    candidate = create_trade_candidate(signal, technical, account_balance)
    return {"symbol": symbol, "interval": interval, "status": candidate["status"], "technical": technical, "structure": structure, "regime": _demo_regime_from_technical(technical), "signal": signal, "trade_candidate": candidate, "execution": "disabled", "data_source": "Public market provider; commodity prices may be futures proxies."}


def atlas_demo_state(interval="15m", account_balance=10000.0):
    import math
    if interval not in {"5m", "15m", "30m", "1h"}: raise ValueError("Unsupported demo interval")
    if not math.isfinite(account_balance) or account_balance <= 0: raise ValueError("Account balance must be positive and finite")
    results = []
    for symbol in ATLAS_DEMO_SYMBOLS:
        try: results.append(_analyze_demo_symbol(symbol, interval, account_balance))
        except Exception: results.append({"symbol": symbol, "interval": interval, "status": "ERROR", "error": "Market analysis unavailable"})
    errors = sum(item["status"] == "ERROR" for item in results)
    return {"status": "DEMO_READY" if errors < len(results) else "DEMO_UNAVAILABLE", "execution": "disabled", "results": results, "summary": {"analyzed": len(results), "no_trades": sum(item["status"] == "NO_TRADE" for item in results), "errors": errors}, "disclaimer": "Read-only analysis, not executed demo trades or verified performance."}
