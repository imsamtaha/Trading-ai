"""ATLAS live-path readiness checks.

This module is deliberately non-executing. It does not connect to a broker,
place orders, or expose credential handling. Live execution remains disabled.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, asdict
from typing import Mapping


@dataclass(frozen=True)
class ReadinessResult:
    status: str
    live_trading_enabled: bool
    dashboard_only: bool
    paper_execution_enabled: bool
    checks: Mapping[str, bool]
    blockers: tuple[str, ...]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["blockers"] = list(self.blockers)
        data["checks"] = dict(self.checks)
        return data


def evaluate_live_readiness(
    checks: Mapping[str, bool] | None = None,
    environ: Mapping[str, str] | None = None,
) -> ReadinessResult:
    """Evaluate operational prerequisites without enabling live execution.

    Even if every operational check passes, policy keeps live execution disabled.
    """
    env = environ if environ is not None else os.environ
    supplied = checks or {}
    required = (
        "market_data_fresh",
        "market_data_complete",
        "risk_controls_valid",
        "council_consensus_valid",
        "audit_logging_available",
        "operator_review_complete",
    )
    evaluated = {name: supplied.get(name) is True for name in required}
    blockers = [name for name, passed in evaluated.items() if not passed]

    live_enabled = env.get("ATLAS_LIVE_TRADING", "false").strip().lower() == "true"
    dashboard_only = env.get("ATLAS_DASHBOARD_ONLY", "true").strip().lower() == "true"
    paper_enabled = env.get("ATLAS_AGENT_PAPER_EXECUTION_ENABLED", "false").strip().lower() == "true"

    # This codebase change intentionally cannot authorize or perform live orders.
    blockers.append("live_execution_disabled_by_safety_policy")
    return ReadinessResult(
        status="READY_FOR_REVIEW" if not blockers[:-1] else "NOT_READY",
        live_trading_enabled=False,
        dashboard_only=dashboard_only,
        paper_execution_enabled=paper_enabled,
        checks=evaluated,
        blockers=tuple(blockers),
    )
