"""Read-only Council quality review of private paired PAPER/SHADOW research.

Never imports execution adapters, updates a model, or promotes Council weights.
The on-disk aggregate report is self-reported evidence: raw trade-ID uniqueness
and actual account/commission data cannot be independently verified here.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

MAX_BYTES = 2 * 1024 * 1024
MIN_PAIRED = 100
MIN_DAYS = 5
STALE_AFTER = timedelta(hours=24)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        with path.open(encoding="utf-8") as handle:
            value = json.load(handle)
        return value if isinstance(value, dict) else None
    except (OSError, ValueError, UnicodeError):
        return None


def _utc(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo else None
    except (ValueError, OverflowError):
        return None


def _count(value: object) -> int | None:
    return value if type(value) is int and 0 <= value <= 10_000_000 else None


def _metric(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (ValueError, TypeError, OverflowError):
        return None


def _stats(value: object, paired: int) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    n = _count(value.get("samples"))
    selected = _count(value.get("selected"))
    brier = _metric(value.get("brier"))
    if n != paired or selected is None or selected > n:
        return None
    if n == 0 and brier is not None:
        return None
    if n > 0 and (brier is None or not 0 <= brier <= 1):
        return None
    result = {
        "samples": n,
        "selected": selected,
        "coverage": round(selected / n, 6) if n else None,
        "brier": round(brier, 6) if brier is not None else None,
        # Brier measures calibration, not trading advantage.
        "mean_selected_r": None,
        "profit_factor_r": None,
    }
    if selected:
        mean_r = _metric(value.get("mean_selected_r"))
        pf = _metric(value.get("profit_factor_r"))
        # A None profit factor can mean zero losses, not proven profitability.
        result["mean_selected_r"] = mean_r
        result["profit_factor_r"] = pf if pf is None or pf >= 0 else None
    return result


def _historical_evidence(
    experiment: Mapping[str, Any], comparison: Mapping[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:
    """Count historical holdout cases, separately from scored and forward pairs."""
    primary = experiment.get("historical_replay")
    secondary = comparison.get("historical_replay")
    if primary is None and secondary is None:
        return None, None
    if primary is not None and secondary is not None and primary != secondary:
        return None, "HISTORICAL_REPLAY_MISMATCH"
    replay = primary if primary is not None else secondary
    if not isinstance(replay, Mapping):
        return None, "HISTORICAL_REPLAY_INVALID"
    baseline_raw, dense_raw = replay.get("baseline"), replay.get("dense")
    if not isinstance(baseline_raw, Mapping) or not isinstance(dense_raw, Mapping):
        return None, "HISTORICAL_REPLAY_INVALID"
    baseline_n = _count(baseline_raw.get("samples"))
    dense_n = _count(dense_raw.get("samples"))
    if baseline_n is None or dense_n != baseline_n:
        return None, "HISTORICAL_REPLAY_INVALID"
    baseline = _stats(baseline_raw, baseline_n)
    dense = _stats(dense_raw, baseline_n)
    if baseline is None or dense is None:
        return None, "HISTORICAL_REPLAY_INVALID"

    # The historical test may contain unsupported symbol/strategy pairs.
    # Count all test cases separately from the subset scored by both models.
    ids = experiment.get("historical_test_ids")
    if ids is None:
        cases = baseline_n
        basis = "PAIRED_SUPPORTED_COUNT_ONLY"
    else:
        if (
            not isinstance(ids, list)
            or any(not isinstance(item, str) or not item for item in ids)
            or len(set(ids)) != len(ids)
            or len(ids) < baseline_n
        ):
            return None, "HISTORICAL_HOLDOUT_IDS_INVALID"
        cases = len(ids)
        basis = "FROZEN_HOLDOUT_IDS"
    if cases > 10_000_000:
        return None, "HISTORICAL_HOLDOUT_IDS_INVALID"
    return {
        "source": "EXPLORATORY_HISTORICAL_HOLDOUT",
        "counted_in_total": True,
        "counts_as_forward_evidence": False,
        "test_cases_reported": cases,
        "count_basis": basis,
        "paired_scored_reported": baseline_n,
        "unsupported_or_unscored_reported": cases - baseline_n,
        "baseline": baseline,
        "dense": dense,
    }, None


def review_paper_quality(directory: str | Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Read privacy-safe aggregates for owner review, *never* model activation."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("Review requires a timezone-aware instant")
    current = current.astimezone(timezone.utc)
    folder = Path(directory)
    output: dict[str, Any] = {
        "status": "UNAVAILABLE",
        "decision": "COLLECT_FORWARD_EVIDENCE",
        "mode": "PAPER_SHADOW_RESEARCH",
        "broker_execution_allowed": False,
        "active_council_weights_changed": False,
        "automatic_promotion_allowed": False,
        "reported_threshold": {"paired_outcomes": MIN_PAIRED, "independent_days": MIN_DAYS},
        "uniqueness_independently_verified": False,
        "commission_verified": False,
        "generated_at": None,
        "experiment_id": None,
        "forward": None,
        "historical": None,
        "results_total": None,
        "quality": None,
        "reason_codes": [],
    }
    experiment = _read_json(folder / "density-experiment.json")
    comparison = _read_json(folder / "density-comparison.json")
    quality = _read_json(folder / "quality-summary.json")
    if experiment is None or comparison is None:
        output["reason_codes"] = [
            "MISSING_OR_INVALID_EXPERIMENT" if experiment is None
            else "MISSING_OR_INVALID_COMPARISON"
        ]
        return output

    eid = experiment.get("experiment_id")
    created = _utc(experiment.get("created_at"))
    generated = _utc(comparison.get("generated_at"))
    if (
        not isinstance(eid, str) or not 1 <= len(eid) <= 100
        or comparison.get("experiment_id") != eid
        or experiment.get("status") != "FROZEN_SHADOW"
        or experiment.get("broker_execution_allowed") is not False
        or experiment.get("changes_trade_decision") is not False
        or comparison.get("broker_execution_allowed") is not False
        or comparison.get("changes_trade_decision") is not False
        or comparison.get("decision") != "COLLECT_FORWARD_EVIDENCE"
        or created is None or generated is None or not created <= generated <= current
    ):
        output.update(status="INVALID_EVIDENCE", reason_codes=["RESEARCH_PROVENANCE_INVALID"])
        return output

    forward = comparison.get("forward")
    if not isinstance(forward, Mapping):
        output.update(status="INVALID_EVIDENCE", reason_codes=["FORWARD_AGGREGATE_INVALID"])
        return output
    paired = _count(forward.get("paired_outcomes"))
    days = _count(forward.get("observed_days"))
    if paired is None or days is None or days > paired:
        output.update(status="INVALID_EVIDENCE", reason_codes=["FORWARD_COUNTS_INVALID"])
        return output
    baseline = _stats(forward.get("baseline"), paired)
    dense = _stats(forward.get("dense"), paired)
    if baseline is None or dense is None:
        output.update(status="INVALID_EVIDENCE", reason_codes=["PAIRED_MODEL_METRICS_INVALID"])
        return output
    if forward.get("net_profit_after_fees") is not None:
        # This research format has no audited fee model; don't call this net.
        output.update(status="INVALID_EVIDENCE", reason_codes=["UNVERIFIED_NET_PROFIT_FIELD"])
        return output

    historical, historical_error = _historical_evidence(experiment, comparison)
    if historical_error is not None:
        output.update(status="INVALID_EVIDENCE", reason_codes=[historical_error])
        return output
    historical_cases = historical["test_cases_reported"] if historical is not None else 0
    historical_scored = historical["paired_scored_reported"] if historical is not None else 0
    output["historical"] = historical
    # A descriptive count only: holdout opportunities and forward settled
    # outcomes have different eligibility. No pooled performance calculation.
    output["results_total"] = {
        "historical_test_cases_reported": historical_cases,
        "historical_paired_scored_reported": historical_scored,
        "forward_paired_outcomes_reported": paired,
        "evaluated_cases_reported": historical_cases + paired,
        "paired_scored_reported": historical_scored + paired,
        "counting_method": "HISTORICAL_PLUS_FORWARD_DESCRIPTIVE_ONLY",
        "pooled_performance_metrics": None,
        "unique_across_slices_independently_verified": False,
        "forward_review_gate_uses_historical": False,
    }
    output["experiment_id"] = eid
    output["generated_at"] = generated.isoformat()
    output["forward"] = {
        "paired_outcomes_reported": paired,
        "independent_days_reported": days,
        "minimum_window_reported_met": paired >= MIN_PAIRED and days >= MIN_DAYS,
        "baseline": baseline,
        "dense": dense,
        "net_profit_after_fees": None,
    }
    if quality is not None:
        closed = _count(quality.get("closed"))
        evidenced = _count(quality.get("with_entry_evidence"))
        legacy = _count(quality.get("legacy_without_entry_evidence"))
        overshot = _count(quality.get("overshot_stop_count"))
        if (
            quality.get("broker_execution_allowed") is False
            and closed is not None and evidenced is not None and legacy is not None
            and closed == evidenced + legacy and overshot is not None and overshot <= closed
        ):
            output["quality"] = {
                "closed_reported": closed,
                "with_entry_evidence": evidenced,
                "legacy_without_entry_evidence": legacy,
                "overshot_stop_count": overshot,
                "technical_score_is_win_probability": False,
            }
            output["commission_verified"] = quality.get("commission_verified") is True
    reasons = ["FORWARD_TRADE_IDS_NOT_INDEPENDENTLY_VERIFIED", "FEES_AND_SLIPPAGE_UNVERIFIED"]
    if historical is not None:
        reasons.append("HISTORICAL_INCLUDED_IN_TOTAL_NOT_FORWARD_GATE")
    if not paired:
        reasons.append("NO_PAIRED_FORWARD_OUTCOMES")
    if not (paired >= MIN_PAIRED and days >= MIN_DAYS):
        reasons.append("MINIMUM_REVIEW_WINDOW_NOT_MET")
    if baseline["selected"] == 0 or dense["selected"] == 0:
        reasons.append("ZERO_SELECTED_NO_TRADING_EDGE_EVIDENCE")
    if output["quality"] is None:
        reasons.append("QUALITY_SUMMARY_UNAVAILABLE")
    if current - generated > STALE_AFTER:
        reasons.append("STALE_RESEARCH_REPORT")
        output["status"] = "STALE_EVIDENCE"
    elif paired >= MIN_PAIRED and days >= MIN_DAYS:
        output["status"] = "REVIEW_REQUIRED_NOT_PROMOTED"
    else:
        output["status"] = "COLLECT_FORWARD_EVIDENCE"
    output["reason_codes"] = reasons
    return output
