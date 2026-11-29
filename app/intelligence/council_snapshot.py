"""Evaluate a supplied market snapshot through ATLAS Council in PAPER mode."""

from dataclasses import fields
from math import isfinite
from typing import Any, Mapping

from app.intelligence.council_adapters import build_paper_council
from app.intelligence.decision.engine import DecisionInput, UnifiedDecisionEngine
from app.intelligence.reaction import MarketReactionEngine
from app.intelligence.regime.engine import MarketRegimeEngine, MarketState


def _score(value: Any, field: str, minimum: float = 0.0) -> float:
    if (
        isinstance(value, bool) or not isinstance(value, (int, float))
        or not isfinite(value) or not minimum <= value <= 1.0
    ):
        raise ValueError(f"{field} must be a finite number between {minimum} and 1")
    return float(value)


def evaluate_council_snapshot(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Run the existing engines against one point-in-time PAPER snapshot."""
    if snapshot["execution_environment"] != "PAPER" or snapshot["broker_execution_allowed"] is not False:
        raise ValueError("Snapshot must explicitly declare PAPER provenance and disable broker execution")

    as_of = snapshot["as_of"]
    MarketReactionEngine.timestamp_seconds(as_of)
    market = snapshot["market_state"]
    state = MarketState(**{
        field.name: _score(
            market[field.name], field.name,
            0.0 if field.name in {"volatility_score", "event_risk_score"} else -1.0,
        )
        for field in fields(MarketState)
    })
    regime = MarketRegimeEngine().analyze(state)

    council_result = build_paper_council(
        symbol=snapshot["symbol"],
        snapshot_id=snapshot["snapshot_id"],
        signal=snapshot["signal"],
        risk=snapshot["senior_risk"],
        data_quality=_score(snapshot["data_quality"], "data_quality"),
        event_state=snapshot.get("event_state"),
    )
    council = council_result["council"]
    executive = council_result["trade_intent"]
    directional = {"BUY": 1.0, "SELL": -1.0, "HOLD": 0.0}
    technical_score = directional[council["opinions"][0]["decision"]]
    context = snapshot.get("context", {})
    decision = UnifiedDecisionEngine().analyze(DecisionInput(
        technical_score=technical_score,
        macro_score=_score(context.get("macro_score", 0.0), "macro_score", -1.0),
        news_score=_score(context.get("news_score", 0.0), "news_score", -1.0),
        geopolitical_score=_score(context.get("geopolitical_score", 0.0), "geopolitical_score", -1.0),
        cross_asset_score=_score(context.get("cross_asset_score", 0.0), "cross_asset_score", -1.0),
        reaction_score=0.0,
        regime=regime["primary_regime"],
        conflict_score=council["conflict_score"],
        volatility_score=state.volatility_score,
        event_risk_score=state.event_risk_score,
    ))

    event = snapshot.get("reaction_event")
    if event is None:
        reaction = {"status": "NO_EVENT"}
    else:
        reaction = MarketReactionEngine().analyze(event["timestamp"], event["candles"], as_of=as_of)

    if council["senior_risk_management"]["assessment"] != "RISK_ACCEPTABLE":
        reason = "SENIOR_RISK_VETO"
    elif regime["primary_regime"] in {"EVENT_DRIVEN", "HIGH_VOLATILITY"}:
        reason = regime["primary_regime"]
    elif decision["decision"] not in {"BUY", "SELL"}:
        reason = f"DECISION_ENGINE_{decision['decision']}"
    elif executive["decision"] != decision["decision"]:
        reason = "EXECUTIVE_NOT_CONFIRMED"
    else:
        reason = "COUNCIL_CONFIRMED"

    return {
        "as_of": as_of,
        "execution_environment": "PAPER",
        "broker_execution_allowed": False,
        "decision": decision["decision"] if reason == "COUNCIL_CONFIRMED" else "WAIT",
        "reason": reason,
        "risk_level": decision["risk_level"],
        "decision_engine": decision,
        "market_regime": regime,
        "market_reaction": reaction,
        "council": council,
        "executive_assessment": executive,
    }
