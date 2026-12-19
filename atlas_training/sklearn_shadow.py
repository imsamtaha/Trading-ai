"""Optional scikit-learn OFFLINE/SHADOW evaluation for ATLAS.

Reuses the repository's reviewed, illustrative OHLC feature builder and
walk-forward evaluation. Never imports MLflow, an MT5 adapter, or a broker.
Never installs Council weights, publishes a model, or places an order.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import sklearn
from sklearn.ensemble import GradientBoostingClassifier

from atlas_training.train_agent import (
    evaluate_promotion_gate,
    load_prices,
    make_features,
    walk_forward_metrics,
)


def backend_check() -> dict:
    """Fit a tiny in-memory classifier to verify the native Android/Windows stack."""
    x = np.arange(24, dtype=float).reshape(-1, 1)
    features = np.hstack((x, np.sin(x)))
    labels = (np.arange(24) % 2).astype(int)
    probabilities = GradientBoostingClassifier(
        random_state=7, n_estimators=8
    ).fit(features, labels).predict_proba(features)
    if probabilities.shape != (24, 2) or not np.isfinite(probabilities).all():
        raise RuntimeError("scikit-learn native fit/predict failed")
    return {
        "status": "READY_FOR_OFFLINE_RESEARCH",
        "backend": "scikit-learn",
        "sklearn_version": sklearn.__version__,
        "training_environment": "OFFLINE_RESEARCH",
        "broker_execution_allowed": False,
        "council_weight_activation": False,
        "model_registered": False,
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def evaluate_csv(path: str | Path, *, agent: str, folds: int = 5) -> dict:
    """Read only an OHLC CSV, fit ephemeral models, and return review evidence."""
    if not agent.strip():
        raise ValueError("agent must not be empty")
    source = Path(path)
    fingerprint = _sha256(source)
    df = load_prices(str(source))
    x, y = make_features(df)
    metrics = walk_forward_metrics(x, y, folds=folds)
    thresholds_passed, reasons = evaluate_promotion_gate(
        metrics, previous_champion_score=None
    )
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "SHADOW_REVIEW" if thresholds_passed else "REJECTED",
        "backend": "scikit-learn",
        "sklearn_version": sklearn.__version__,
        "agent": agent,
        "training_environment": "OFFLINE_RESEARCH",
        "source_kind": "OHLC_CSV",
        "source_sha256": fingerprint,
        "source_rows": len(df),
        "evaluation_rows": len(x),
        "feature_scope": "ILLUSTRATIVE_NOT_LIVE_SIGNALS",
        "reviewers": ["STC-04", "STC-09"],
        "metrics": metrics,
        "thresholds_passed": thresholds_passed,
        "gate_reasons": reasons,
        "broker_execution_allowed": False,
        "council_weight_activation": False,
        "model_registered": False,
        "champion_promoted": False,
    }


def write_shadow_report(path: str | Path, result: dict) -> Path:
    """Atomically replace an *explicit* research report; never touch Paper ledgers."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        dir=target.parent, prefix=".sklearn-shadow-", suffix=".json"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return target



# ---------------------------------------------------------------------------
# ATLAS Council executive layer: evidence in, governed PAPER decision out.
# This module orchestrates existing Council components; it does not fetch news,
# send messages, mutate active weights, or connect to a broker.
# ---------------------------------------------------------------------------

NEWS_MAX_AGE = timedelta(hours=36)
VALID_DIRECTIONS = {"BUY", "SELL", "HOLD"}


def _aware_datetime(value: Any, *, field: str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"{field} must be ISO-8601") from exc
    else:
        raise ValueError(f"{field} must be a timezone-aware datetime")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _unit_interval(value: Any, *, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be between 0 and 1")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not np.isfinite(number) or not 0 <= number <= 1:
        raise ValueError(f"{field} must be finite and between 0 and 1")
    return number


def analyze_news_events(
    events: list[Mapping[str, Any]], *, now: str | datetime | None = None, symbol: str | None = None
) -> dict[str, Any]:
    """Score caller-supplied news against source reliability and freshness.

    This is a review/normalization layer, not a news crawler. Every event must
    carry a source ID, publication time, category, sentiment and bounded scores.
    """
    from app.intelligence.sources import SourceReliability

    current = _aware_datetime(now or datetime.now(timezone.utc), field="now")
    if not isinstance(events, list):
        raise ValueError("news_events must be a list")
    source_engine = SourceReliability()
    reviewed = []
    weighted_direction = 0.0
    total_weight = 0.0
    max_risk = 0.0
    reasons = []

    for index, event in enumerate(events):
        if not isinstance(event, Mapping):
            raise ValueError(f"news_events[{index}] must be an object")
        title = str(event.get("title", "")).strip()
        category = str(event.get("category", "")).strip().upper()
        sentiment = str(event.get("sentiment", "NEUTRAL")).strip().upper()
        if not title or not category or sentiment not in {"BULLISH", "BEARISH", "NEUTRAL"}:
            raise ValueError(f"news_events[{index}] has invalid title, category or sentiment")
        source_id = str(event.get("source_id", "unknown")).strip().lower()
        source = source_engine.score(source_id)
        published = _aware_datetime(event.get("published_at"), field=f"news_events[{index}].published_at")
        age = current - published
        if age < timedelta(seconds=-60):
            freshness = "FUTURE"
        elif age > NEWS_MAX_AGE:
            freshness = "STALE"
        else:
            freshness = "FRESH"

        impact = _unit_interval(event.get("impact", 0), field="impact")
        surprise = _unit_interval(event.get("surprise", 0), field="surprise")
        risk = _unit_interval(event.get("risk", 0), field="risk")
        confidence = _unit_interval(event.get("confidence", 0), field="confidence")
        verified = event.get("verified") is True
        affected_assets = event.get("affected_assets") or []
        if not isinstance(affected_assets, (list, tuple)) or any(not isinstance(item, str) for item in affected_assets):
            raise ValueError(f"news_events[{index}].affected_assets must be a list of strings")
        normalized_assets = {item.strip().upper() for item in affected_assets if item.strip()}
        normalized_symbol = str(symbol or "").strip().upper()
        symbol_aliases = {normalized_symbol}
        for quote in ("USDT", "USDC", "BUSD", "USD"):
            if normalized_symbol.endswith(quote) and len(normalized_symbol) > len(quote):
                symbol_aliases.add(normalized_symbol[:-len(quote)])
        global_categories = {"FED", "MACRO", "POLITICAL", "GEOPOLITICAL"}
        relevant = (
            not normalized_symbol
            or category in global_categories
            or bool(symbol_aliases.intersection(normalized_assets))
        )
        severity = impact * 0.45 + surprise * 0.25 + risk * 0.30
        effective_confidence = confidence if verified else min(confidence, 0.40)
        source_reliability = float(source["reliability"])
        direction = 1.0 if sentiment == "BULLISH" else -1.0 if sentiment == "BEARISH" else 0.0
        weighted = direction * severity * effective_confidence * source_reliability
        weight = effective_confidence * source_reliability
        if freshness == "FRESH" and verified and source_reliability >= 0.50 and relevant:
            weighted_direction += weighted
            total_weight += weight
        else:
            reasons.append(f"NEWS_EVIDENCE_UNTRUSTED:{source_id}:{freshness}")
        if freshness != "FRESH":
            reasons.append(f"NEWS_{freshness}:{source_id}")
        if not verified:
            reasons.append(f"NEWS_NOT_VERIFIED:{source_id}")
        if source_reliability < 0.50:
            reasons.append(f"NEWS_SOURCE_LOW_RELIABILITY:{source_id}")
        if not relevant:
            reasons.append(f"NEWS_NOT_RELEVANT:{source_id}")
        if relevant:
            max_risk = max(max_risk, risk, severity)
        reviewed.append({
            "title": title,
            "category": category,
            "source_id": source_id,
            "source": source["source"],
            "source_reliability": source_reliability,
            "official_source": source["official"],
            "published_at": published.isoformat(),
            "age_seconds": max(0, int(age.total_seconds())),
            "freshness": freshness,
            "sentiment": sentiment,
            "severity": round(severity, 4),
            "risk": risk,
            "confidence": confidence,
            "verified": verified,
            "affected_assets": list(affected_assets),
            "relevant_to_symbol": relevant,
        })

    if not reviewed:
        reasons.append("NEWS_UNAVAILABLE")
    directional_score = weighted_direction / total_weight if total_weight else 0.0
    if directional_score > 0.15:
        bias = "BULLISH"
        decision = "BUY"
    elif directional_score < -0.15:
        bias = "BEARISH"
        decision = "SELL"
    else:
        bias = "NEUTRAL"
        decision = "HOLD"

    high_risk = max_risk >= 0.75
    if high_risk:
        reasons.append("NEWS_RISK_VETO")
    clearance = bool(reviewed) and not reasons and not high_risk
    risk_level = "HIGH" if high_risk else "MEDIUM" if max_risk >= 0.45 else "LOW"
    return {
        "status": "CLEARED" if clearance else "BLOCKED",
        "clearance": clearance,
        "market_bias": bias,
        "decision": decision,
        "directional_score": round(directional_score, 4),
        "risk_score": round(max_risk, 4),
        "risk_level": risk_level,
        "event_count": len(reviewed),
        "events": reviewed,
        "reason_codes": sorted(set(reasons)),
        "source_policy": "SourceReliability",
        "freshness_limit_hours": int(NEWS_MAX_AGE.total_seconds() / 3600),
        "news_fetch_performed": False,
    }


def run_council_review(
    payload: Mapping[str, Any], *, now: str | datetime | None = None
) -> dict[str, Any]:
    """Run ATLAS Council + executive decision after deterministic news/risk gates.

    Returns a PAPER decision proposal only. It never submits orders, publishes
    externally, changes Council weights or claims that an outcome is guaranteed.
    """
    from app.intelligence.council import AgentOpinion, AtlasCouncilCoordinator
    from app.intelligence.executive import AtlasExecutiveAgent

    if not isinstance(payload, Mapping):
        raise ValueError("Council payload must be an object")
    symbol = str(payload.get("symbol", "")).strip().upper()
    snapshot_id = str(payload.get("snapshot_id", "")).strip()
    if not symbol or not snapshot_id:
        raise ValueError("symbol and snapshot_id are required")

    news = analyze_news_events(payload.get("news_events", []), now=now, symbol=symbol)
    opinions = []
    for index, raw in enumerate(payload.get("opinions") or []):
        if not isinstance(raw, Mapping):
            raise ValueError(f"opinions[{index}] must be an object")
        opinions.append(AgentOpinion(
            agent=str(raw.get("agent", "")),
            decision=str(raw.get("decision", "HOLD")),
            confidence=_unit_interval(raw.get("confidence", 0), field="opinion.confidence"),
            evidence=tuple(str(item) for item in (raw.get("evidence") or [])),
            snapshot_id=str(raw.get("snapshot_id") or snapshot_id),
        ))

    # News is an independent Council seat. Missing, stale, unverified or
    # unreliable news is a veto, never an implicit green light.
    news_opinion = AgentOpinion(
        agent="news_intelligence",
        decision=news["decision"] if news["clearance"] else "HOLD",
        confidence=min(1.0, abs(news["directional_score"])) if news["clearance"] else 0.0,
        evidence=tuple(news["reason_codes"] or [f"NEWS_{news['risk_level']}"]),
        snapshot_id=snapshot_id,
    )
    opinions.append(news_opinion)

    risk_input = payload.get("senior_risk") or {}
    if not isinstance(risk_input, Mapping):
        raise ValueError("senior_risk must be an object")
    risk = dict(risk_input)
    if news["risk_level"] == "HIGH":
        risk.update(assessment="RISK_REJECT", reason="NEWS_RISK_VETO")
    elif not news["clearance"]:
        risk.update(assessment="RISK_REJECT", reason="NEWS_EVIDENCE_NOT_CLEARED")
    elif str(risk.get("assessment", "")).upper() != "RISK_ACCEPTABLE":
        risk["assessment"] = "RISK_REJECT"

    council = AtlasCouncilCoordinator().build_package(
        symbol=symbol,
        snapshot_id=snapshot_id,
        opinions=opinions,
        senior_risk=risk,
        data_quality=_unit_interval(payload.get("data_quality", 0), field="data_quality"),
        agent_profile=payload.get("agent_profile"),
    )
    decision = AtlasExecutiveAgent().decide(council)
    if not news["clearance"]:
        decision["decision"] = "HOLD"
        decision["confidence"] = 0.0
        decision["reason_codes"] = sorted(set(
            decision["reason_codes"] + news["reason_codes"] + ["NEWS_CLEARANCE_REQUIRED"]
        ))
    decision.update({
        "status": "COUNCIL_REVIEW",
        "news_clearance": news["clearance"],
        "broker_execution_allowed": False,
        "paper_execution_performed": False,
        "council_weights_changed": False,
        "model_registered": False,
        "human_review_required_before_publication": True,
    })
    return {
        "schema_version": 2,
        "generated_at": _aware_datetime(now or datetime.now(timezone.utc), field="now").isoformat(),
        "symbol": symbol,
        "snapshot_id": snapshot_id,
        "council": council,
        "news": news,
        "decision": decision,
        "governance": {
            "role": "ATLAS_COUNCIL_EXECUTIVE",
            "decision_authority": "PAPER_ADVISORY_ONLY",
            "broker_execution_allowed": False,
            "live_activation_allowed": False,
            "council_weights_changed": False,
            "external_messages_sent": False,
        },
    }


def review_council_performance(outcomes: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Evaluate settled, caller-supplied outcomes and recommend (not apply) improvements."""
    if not isinstance(outcomes, list):
        raise ValueError("outcomes must be a list")
    if not outcomes:
        raise ValueError("at least one settled outcome is required")
    correct = []
    brier = []
    pnl_values = []
    for index, row in enumerate(outcomes):
        if not isinstance(row, Mapping):
            raise ValueError(f"outcomes[{index}] must be an object")
        prediction = str(row.get("prediction", "")).upper()
        actual = str(row.get("actual", "")).upper()
        if prediction not in VALID_DIRECTIONS or actual not in VALID_DIRECTIONS:
            raise ValueError(f"outcomes[{index}] has an invalid direction")
        confidence = _unit_interval(row.get("confidence"), field="outcome.confidence")
        is_correct = prediction == actual
        correct.append(1.0 if is_correct else 0.0)
        brier.append((confidence - (1.0 if is_correct else 0.0)) ** 2)
        pnl = row.get("pnl_r")
        if pnl is not None:
            try:
                pnl = float(pnl)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError("pnl_r must be finite") from exc
            if not np.isfinite(pnl):
                raise ValueError("pnl_r must be finite")
            pnl_values.append(pnl)

    accuracy = float(np.mean(correct))
    calibration_error = float(np.mean(brier))
    mean_r = float(np.mean(pnl_values)) if pnl_values else None
    equity = peak = 0.0
    max_drawdown = 0.0
    for value in pnl_values:
        equity += value
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)

    recommendations = []
    if len(outcomes) < 30:
        recommendations.append("COLLECT_AT_LEAST_30_SETTLED_OUTCOMES_BEFORE_WEIGHT_CHANGES")
    if accuracy < 0.55:
        recommendations.append("REVIEW_FEATURES_AND_AGENT_DECISION_RULES")
    if calibration_error > 0.25:
        recommendations.append("RECALIBRATE_CONFIDENCE_USING_CHRONOLOGICAL_HOLDOUTS")
    if mean_r is not None and mean_r <= 0:
        recommendations.append("REVIEW_EXPECTANCY_FEES_SLIPPAGE_AND_STOP_PLACEMENT")
    if not pnl_values:
        recommendations.append("RECORD_NET_PNL_R_AFTER_FEES_AND_SLIPPAGE")
    if not recommendations:
        recommendations.append("CONTINUE_SHADOW_MONITORING_AND_REVIEW_ON_NEXT_SAMPLE")
    return {
        "status": "PERFORMANCE_REVIEW",
        "sample_size": len(outcomes),
        "accuracy": round(accuracy, 4),
        "confidence_brier": round(calibration_error, 4),
        "mean_pnl_r": round(mean_r, 4) if mean_r is not None else None,
        "max_drawdown_r": round(max_drawdown, 4) if pnl_values else None,
        "outcomes_with_pnl": len(pnl_values),
        "recommendations": recommendations,
        "weights_changed": False,
        "model_retrained": False,
        "broker_execution_allowed": False,
        "metric_note": "Confidence Brier compares stated confidence with directional correctness; it is not a win-probability guarantee.",
    }


def build_distribution_payload(review: Mapping[str, Any]) -> dict[str, Any]:
    """Prepare channel-specific copy; transport services must send it separately."""
    if not isinstance(review, Mapping) or not isinstance(review.get("decision"), Mapping):
        raise ValueError("A complete Council review is required")
    decision = review["decision"]
    symbol = str(review.get("symbol", "UNKNOWN"))
    direction = str(decision.get("decision", "HOLD")).upper()
    confidence = _unit_interval(decision.get("confidence", 0), field="decision.confidence")
    news = review.get("news") if isinstance(review.get("news"), Mapping) else {}
    publishable = (
        direction in {"BUY", "SELL"}
        and decision.get("news_clearance") is True
        and decision.get("broker_execution_allowed") is False
    )
    label = "PAPER RESEARCH SIGNAL" if publishable else "ATLAS MARKET WATCH"
    text = (
        f"ATLAS | {label}\n"
        f"Asset: {symbol}\n"
        f"Council view: {direction}\n"
        f"Confidence score: {confidence:.0%} (not a win probability)\n"
        f"News risk: {news.get('risk_level', 'UNKNOWN')}\n"
        f"Evidence status: {'CLEARED' if news.get('clearance') else 'NOT CLEARED'}\n"
        "Research information only; not a promise of return. Verify live price, "
        "entry, invalidation, liquidity and risk before any action. No order was placed."
    )
    return {
        "delivery_ready": bool(publishable),
        "messages": {"telegram": text, "whatsapp": text},
        "sent": False,
        "transport_integrated": False,
        "requires_human_publication_approval": True,
        "broker_execution_allowed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="ATLAS scikit-learn offline shadow evaluation (no broker/MLflow)."
    )
    parser.add_argument("--check", action="store_true", help="In-memory native backend smoke check")
    parser.add_argument("--csv", help="Existing chronological OHLC CSV; never generated here")
    parser.add_argument("--council-json", help="JSON input for governed ATLAS Council review")
    parser.add_argument("--performance-json", help="JSON list of settled Council outcomes")
    parser.add_argument("--agent", default="research", help="Review label only, not a Council install")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--report", help="Optional standalone research JSON output path")
    args = parser.parse_args(argv)

    selected_inputs = [bool(args.csv), bool(args.council_json), bool(args.performance_json)]
    if args.check and (any(selected_inputs) or args.report):
        parser.error("--check cannot be combined with input files or --report")
    if not args.check and sum(selected_inputs) != 1:
        parser.error("Specify exactly one of --csv, --council-json or --performance-json unless --check is specified")

    try:
        if args.check:
            result = backend_check()
        elif args.council_json:
            payload = json.loads(Path(args.council_json).read_text(encoding="utf-8"))
            result = run_council_review(payload)
        elif args.performance_json:
            payload = json.loads(Path(args.performance_json).read_text(encoding="utf-8"))
            result = review_council_performance(payload)
        else:
            result = evaluate_csv(args.csv, agent=args.agent, folds=args.folds)
        if args.report:
            write_shadow_report(args.report, result)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({
            "status": "ERROR", "reason": str(exc),
            "broker_execution_allowed": False,
            "council_weight_activation": False,
        }), file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
