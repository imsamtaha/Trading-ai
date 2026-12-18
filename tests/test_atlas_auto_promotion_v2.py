import hashlib
import json

import pytest

from app.intelligence.auto_promotion import (
    profile_digest,
    promote_council_profile,
    verify_audit_chain,
)
from app.intelligence.council_training import AtlasCouncilTrainer, PaperTrainingExample


def fixtures():
    current = {"version": 4, "agents": {"technical": {"weight": 1.0}}}
    candidate = {"version": 5, "agents": {"technical": {"weight": 1.2}}}
    report = {
        "sample_size": 120,
        "out_of_sample": True,
        "execution_environment": "PAPER",
        "broker_execution_allowed": False,
        "candidate_profile_sha256": profile_digest(candidate),
        "incumbent_accuracy": 0.60,
        "candidate_accuracy": 0.64,
        "incumbent_max_drawdown_pct": 8.0,
        "candidate_max_drawdown_pct": 7.5,
        "risk_checks": {
            "max_drawdown": "PASS",
            "daily_loss": "PASS",
            "data_quality": "PASS",
            "leakage": "PASS",
        },
    }
    return current, candidate, report


def test_trainer_uses_requested_monotonic_profile_version():
    example = PaperTrainingExample(
        snapshot_id="paper-001",
        realized_direction="BUY",
        opinions=({"agent": "technical", "decision": "BUY", "confidence": 0.8},),
    )
    profile = AtlasCouncilTrainer().fit([example], profile_version=5)
    assert profile["version"] == 5


def test_promotes_only_when_candidate_digest_matches_evaluation(tmp_path):
    current, candidate, report = fixtures()
    profile_path = tmp_path / "active.json"
    audit_path = tmp_path / "audit.jsonl"
    profile_path.write_text(json.dumps(current), encoding="utf-8")

    result = promote_council_profile(
        current, candidate, report, profile_path=profile_path, audit_path=audit_path
    )

    assert result["status"] == "PROMOTED"
    assert json.loads(profile_path.read_text(encoding="utf-8")) == candidate
    assert (tmp_path / "active_v4.json").exists()
    assert verify_audit_chain(audit_path) is True


def test_rejects_stale_evaluation_for_different_candidate(tmp_path):
    current, candidate, report = fixtures()
    candidate["agents"]["technical"]["weight"] = 1.3
    profile_path = tmp_path / "active.json"
    original = json.dumps(current)
    profile_path.write_text(original, encoding="utf-8")

    result = promote_council_profile(
        current, candidate, report, profile_path=profile_path,
        audit_path=tmp_path / "audit.jsonl",
    )

    assert result["status"] == "REJECTED"
    assert result["reason"] == "CANDIDATE_DIGEST_MISMATCH"
    assert profile_path.read_text(encoding="utf-8") == original


def test_corrupt_audit_chain_blocks_promotion_before_active_profile_changes(tmp_path):
    current, candidate, report = fixtures()
    profile_path = tmp_path / "active.json"
    audit_path = tmp_path / "audit.jsonl"
    original = json.dumps(current)
    profile_path.write_text(original, encoding="utf-8")
    audit_path.write_text('{"event_hash":"forged","previous_hash":"GENESIS"}\n', encoding="utf-8")

    with pytest.raises(ValueError, match="[Aa]udit"):
        promote_council_profile(
            current, candidate, report, profile_path=profile_path, audit_path=audit_path
        )

    assert profile_path.read_text(encoding="utf-8") == original


def test_audit_chain_checks_predecessor_link_not_only_event_hash(tmp_path):
    current, candidate, report = fixtures()
    audit_path = tmp_path / "audit.jsonl"
    profile_path = tmp_path / "active.json"
    profile_path.write_text(json.dumps(current), encoding="utf-8")
    promote_council_profile(
        current, candidate, report, profile_path=profile_path, audit_path=audit_path
    )
    rows = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    rows[0]["previous_hash"] = "WRONG_PREDECESSOR"
    body = {key: value for key, value in rows[0].items() if key != "event_hash"}
    rows[0]["event_hash"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()
    audit_path.write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="predecessor"):
        verify_audit_chain(audit_path)


def test_unwritable_audit_log_blocks_profile_replacement(tmp_path):
    current, candidate, report = fixtures()
    profile_path = tmp_path / "active.json"
    audit_parent_file = tmp_path / "not-a-directory"
    audit_parent_file.write_text("x", encoding="utf-8")
    original = json.dumps(current)
    profile_path.write_text(original, encoding="utf-8")

    with pytest.raises((OSError, ValueError)):
        promote_council_profile(
            current, candidate, report,
            profile_path=profile_path,
            audit_path=audit_parent_file / "audit.jsonl",
        )

    assert profile_path.read_text(encoding="utf-8") == original
