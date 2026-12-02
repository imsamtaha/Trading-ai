"""Read-only Council quality review: fake research fixtures, no MT5 or orders."""
from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.intelligence.council_quality_review import review_paper_quality

NOW = datetime(2026, 10, 14, 12, tzinfo=timezone.utc)


def save(directory, name, data):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(json.dumps(data), encoding="utf-8")


def create_research(directory, *, paired=0, days=0, generated=NOW, selected=0):
    sample = {
        "samples": paired, "selected": selected,
        "coverage": selected / paired if paired else None,
        "brier": 0.22 if paired else None,
        "selected_sum_r": -1.0 if selected else 0,
        "profit_factor_r": 0.7 if selected else None,
        "mean_selected_r": -1.0 / selected if selected else None,
    }
    historical = {
        "samples": 42,
        "selected": 0,
        "coverage": 0.0,
        "brier": 0.24115,
        "selected_sum_r": 0.0,
        "profit_factor_r": None,
        "mean_selected_r": None,
    }
    experiment = {
        "status": "FROZEN_SHADOW",
        "experiment_id": "frozen-test-123",
        "created_at": (NOW - timedelta(days=3)).isoformat(),
        "trained_through": (NOW - timedelta(days=4)).isoformat(),
        "models": {"baseline": {}, "dense": {}},
        "broker_execution_allowed": False,
        "changes_trade_decision": False,
        "historical_replay": {"baseline": dict(historical), "dense": dict(historical)},
        "historical_test_ids": [f"holdout-{i}" for i in range(42)],
        "private_token": "never-echo-this",
    }
    comparison = {
        "experiment_id": "frozen-test-123",
        "generated_at": generated.isoformat(),
        "decision": "COLLECT_FORWARD_EVIDENCE",
        "broker_execution_allowed": False,
        "changes_trade_decision": False,
        "evidence_status": "INSUFFICIENT_FORWARD_DATA",
        "historical_replay": {"baseline": dict(historical), "dense": dict(historical)},
        "forward": {
            "paired_outcomes": paired, "observed_days": days,
            "net_profit_after_fees": None,
            "baseline": dict(sample), "dense": dict(sample),
        },
        "token": "secret-from-comparison",
    }
    quality = {
        "broker_execution_allowed": False,
        "score_type": "DESCRIPTIVE_UNVALIDATED_NOT_WIN_PROBABILITY",
        "commission_verified": False,
        "closed": 408, "with_entry_evidence": 2,
        "legacy_without_entry_evidence": 406, "overshot_stop_count": 2,
        "secret": "secret-from-quality",
    }
    save(directory, "density-experiment.json", experiment)
    save(directory, "density-comparison.json", comparison)
    save(directory, "quality-summary.json", quality)
    return experiment, comparison


def test_missing_reports_never_enable_training(tmp_path):
    result = review_paper_quality(tmp_path, now=NOW)
    assert result["status"] == "UNAVAILABLE"
    assert result["automatic_promotion_allowed"] is False
    assert result["active_council_weights_changed"] is False
    assert result["broker_execution_allowed"] is False


def test_historical_test_is_counted_in_results_but_not_forward_gate(tmp_path):
    create_research(tmp_path)
    result = review_paper_quality(tmp_path, now=NOW)
    assert result["status"] == "COLLECT_FORWARD_EVIDENCE"
    assert result["forward"]["paired_outcomes_reported"] == 0
    assert result["forward"]["baseline"]["brier"] is None
    assert result["forward"]["dense"]["selected"] == 0
    assert "NO_PAIRED_FORWARD_OUTCOMES" in result["reason_codes"]
    assert "ZERO_SELECTED_NO_TRADING_EDGE_EVIDENCE" in result["reason_codes"]
    assert result["historical"]["test_cases_reported"] == 42
    assert result["historical"]["paired_scored_reported"] == 42
    assert result["historical"]["baseline"]["brier"] == 0.24115
    assert result["historical"]["baseline"]["selected"] == 0
    assert result["historical"]["counts_as_forward_evidence"] is False
    assert result["results_total"]["historical_test_cases_reported"] == 42
    assert result["results_total"]["evaluated_cases_reported"] == 42
    assert result["results_total"]["forward_review_gate_uses_historical"] is False
    assert "HISTORICAL_INCLUDED_IN_TOTAL_NOT_FORWARD_GATE" in result["reason_codes"]


def test_minimum_review_window_never_promotes_model(tmp_path):
    create_research(tmp_path, paired=100, days=5, selected=20)
    result = review_paper_quality(tmp_path, now=NOW)
    assert result["status"] == "REVIEW_REQUIRED_NOT_PROMOTED"
    assert result["forward"]["minimum_window_reported_met"] is True
    assert result["results_total"]["evaluated_cases_reported"] == 142
    assert result["results_total"]["paired_scored_reported"] == 142
    assert result["automatic_promotion_allowed"] is False
    assert result["uniqueness_independently_verified"] is False
    assert result["commission_verified"] is False
    assert result["quality"]["closed_reported"] == 408
    assert result["quality"]["technical_score_is_win_probability"] is False
    serialized = json.dumps(result)
    assert "never-echo-this" not in serialized
    assert "secret-from-comparison" not in serialized
    assert "secret-from-quality" not in serialized


def test_combined_102_results_do_not_trigger_forward_promotion_review(tmp_path):
    create_research(tmp_path, paired=60, days=5, selected=0)
    result = review_paper_quality(tmp_path, now=NOW)
    assert result["status"] == "COLLECT_FORWARD_EVIDENCE"
    assert result["results_total"]["evaluated_cases_reported"] == 102
    assert result["historical"]["test_cases_reported"] == 42
    assert result["forward"]["paired_outcomes_reported"] == 60
    assert result["forward"]["minimum_window_reported_met"] is False
    assert result["automatic_promotion_allowed"] is False


def test_incomplete_historical_report_is_rejected_not_padded(tmp_path):
    experiment, comparison = create_research(tmp_path)
    del comparison["historical_replay"]["dense"]
    save(tmp_path, "density-comparison.json", comparison)
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "INVALID_EVIDENCE"
    comparison["historical_replay"] = experiment["historical_replay"]
    comparison["historical_replay"]["dense"]["samples"] = 41
    save(tmp_path, "density-comparison.json", comparison)
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "INVALID_EVIDENCE"


def test_historical_holdout_may_exceed_scored_pairs(tmp_path):
    experiment, comparison = create_research(tmp_path)
    for report in (experiment["historical_replay"], comparison["historical_replay"]):
        for model in ("baseline", "dense"):
            report[model]["samples"] = 37
            report[model]["selected"] = 0
    save(tmp_path, "density-experiment.json", experiment)
    save(tmp_path, "density-comparison.json", comparison)
    result = review_paper_quality(tmp_path, now=NOW)
    assert result["historical"]["test_cases_reported"] == 42
    assert result["historical"]["paired_scored_reported"] == 37
    assert result["historical"]["unsupported_or_unscored_reported"] == 5
    assert result["results_total"]["evaluated_cases_reported"] == 42
    assert result["results_total"]["paired_scored_reported"] == 37


def test_five_days_are_required_not_just_trade_count(tmp_path):
    create_research(tmp_path, paired=150, days=1, selected=20)
    result = review_paper_quality(tmp_path, now=NOW)
    assert result["status"] == "COLLECT_FORWARD_EVIDENCE"
    assert "MINIMUM_REVIEW_WINDOW_NOT_MET" in result["reason_codes"]


def test_old_data_is_stale_not_current_evidence(tmp_path):
    create_research(tmp_path, paired=100, days=5, selected=20,
                    generated=NOW - timedelta(days=2))
    result = review_paper_quality(tmp_path, now=NOW)
    assert result["status"] == "STALE_EVIDENCE"
    assert "STALE_RESEARCH_REPORT" in result["reason_codes"]


def test_mismatched_experiment_identity_is_rejected(tmp_path):
    _, comparison = create_research(tmp_path, paired=101, days=6)
    comparison["experiment_id"] = "another"
    save(tmp_path, "density-comparison.json", comparison)
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "INVALID_EVIDENCE"


def test_broker_or_decision_change_flags_are_rejected(tmp_path):
    experiment, comparison = create_research(tmp_path)
    experiment["broker_execution_allowed"] = True
    save(tmp_path, "density-experiment.json", experiment)
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "INVALID_EVIDENCE"
    experiment["broker_execution_allowed"] = False
    comparison["changes_trade_decision"] = True
    save(tmp_path, "density-experiment.json", experiment)
    save(tmp_path, "density-comparison.json", comparison)
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "INVALID_EVIDENCE"


def test_incoherent_paired_metrics_and_future_generation_are_rejected(tmp_path):
    _, comparison = create_research(tmp_path, paired=100, days=5)
    comparison["forward"]["baseline"]["samples"] = 99
    save(tmp_path, "density-comparison.json", comparison)
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "INVALID_EVIDENCE"
    comparison["forward"]["baseline"]["samples"] = 100
    comparison["generated_at"] = (NOW + timedelta(days=1)).isoformat()
    save(tmp_path, "density-comparison.json", comparison)
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "INVALID_EVIDENCE"


def test_corrupt_or_oversized_reports_fail_closed(tmp_path):
    create_research(tmp_path)
    (tmp_path / "density-comparison.json").write_text("{invalid", encoding="utf-8")
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "UNAVAILABLE"
    (tmp_path / "density-comparison.json").write_bytes(b" " * (2 * 1024 * 1024 + 1))
    assert review_paper_quality(tmp_path, now=NOW)["status"] == "UNAVAILABLE"


def test_private_owner_training_overview_exposes_only_sanitized_review(tmp_path):
    root = Path(__file__).resolve().parents[1]
    training = root / "runtime/private-api/app/runtime_control/training.py"
    spec = importlib.util.spec_from_file_location("atlas_council_quality_owner_test", training)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    quality_dir = tmp_path / ".runtime/research/paper-quality"
    create_research(quality_dir, paired=30, days=3, selected=0)
    result = module.training_overview(root=tmp_path, now=NOW)
    review = result["council_quality_review"]
    assert review["status"] == "COLLECT_FORWARD_EVIDENCE"
    assert review["automatic_promotion_allowed"] is False
    assert "secret" not in json.dumps(review).lower()
