"""Broker mode registry. Live account context is read-only; order routing stays disabled."""
import os
from fastapi import APIRouter

router = APIRouter()
BROKERS = {
    "binance": {"label": "Binance", "products": ["SPOT", "USDT_M_FUTURES"], "demo": ["BINANCE_DEMO_API_KEY", "BINANCE_DEMO_API_SECRET"], "live": ["BINANCE_LIVE_API_KEY", "BINANCE_LIVE_API_SECRET"]},
    "fxpro_mt5": {"label": "FxPro MT5", "products": ["MT5"], "demo": ["FXPRO_DEMO_LOGIN", "FXPRO_DEMO_PASSWORD", "FXPRO_DEMO_SERVER"], "live": ["FXPRO_LIVE_LOGIN", "FXPRO_LIVE_PASSWORD", "FXPRO_LIVE_SERVER"]},
}

def _configured(names):
    return all(bool(os.getenv(name, "").strip()) for name in names)

def broker_modes():
    brokers = {}
    for key, item in BROKERS.items():
        brokers[key] = {
            "label": item["label"], "products": item["products"],
            "demo": {"configured": _configured(item["demo"]), "execution": "DEMO_ONLY"},
            "live": {"configured": _configured(item["live"]), "execution": "READ_ONLY"},
        }
    return {
        "brokers": brokers,
        "selected_broker": os.getenv("ATLAS_SELECTED_BROKER", "binance").lower(),
        "selected_mode": os.getenv("ATLAS_SELECTED_MODE", "demo").lower(),
        "live_order_execution_enabled": False,
        "live_activation_allowed": False,
        "reason": "Live broker access is read-only; live order routing requires a separate reviewed release and explicit activation.",
    }

@router.get("/dashboard/broker-modes")
def get_broker_modes():
    return broker_modes()
