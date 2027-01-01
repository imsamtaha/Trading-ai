"""Read-only provider capability summary. No broker credentials are requested or inspected."""
from fastapi import APIRouter

router = APIRouter()

def broker_modes() -> dict:
    return {
        "brokers": {
            "binance": {
                "label": "Binance public markets",
                "products": ["SPOT", "USDT_M_FUTURES"],
                "public_market_data": {"enabled": True, "credential_free": True},
                "execution": "DISABLED",
            },
            "fxpro_mt5": {
                "label": "FxPro MT5",
                "products": ["MT5"],
                "public_market_data": {"enabled": False, "status": "NOT_CONNECTED"},
                "execution": "DISABLED",
            },
        },
        "selected_broker": "public",
        "selected_mode": "read_only",
        "market_data_only": True,
        "demo_order_execution_enabled": False,
        "live_order_execution_enabled": False,
        "live_activation_allowed": False,
        "reason": "ATLAS public dashboard is research and paper simulation only; no broker account connection or order routing is available.",
    }

@router.get("/dashboard/broker-modes")
def get_broker_modes():
    return broker_modes()
