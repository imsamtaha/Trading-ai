"""Broker connection selection shared by the web service and worker."""

import os


def _selected_provider() -> str:
    return os.getenv("ATLAS_BROKER_PROVIDER", "mt5").strip().lower()


def multi_broker_readonly_selected() -> bool:
    """Both FxPro adapters may read their own accounts; neither may trade."""
    return _selected_provider() == "multi_readonly"


def ctrader_selected() -> bool:
    return _selected_provider() in {"ctrader", "multi_readonly"}


def mt5_connections_paused() -> bool:
    return (
        _selected_provider() not in {"mt5", "multi_readonly"}
        or os.getenv("ATLAS_MT5_CONNECTIONS_PAUSED", "").strip().lower() == "true"
    )
