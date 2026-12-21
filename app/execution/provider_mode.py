"""Fail-closed MT5 connection selection shared by the web service and worker."""

import os


def mt5_connections_paused() -> bool:
    provider = os.getenv("ATLAS_BROKER_PROVIDER", "mt5").strip().lower()
    return (
        provider != "mt5"
        or os.getenv("ATLAS_MT5_CONNECTIONS_PAUSED", "").strip().lower() == "true"
    )
