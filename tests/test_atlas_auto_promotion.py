import json

import pytest

from app.intelligence.auto_promotion import promote_council_profile


def profiles():
    current = {"version": 4, "agents": {"technical": {"weight": 1.0}}}
    candidate = {"version": 5, "agents": {"technical": {"weight": 1.2}}}
    report = {
        "sample_size": 120,
        "out_of_sample": True,
        "execution_environment": "PAPER",
        "broker_execution_allowed": False,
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


def test_promotes_only_after_minimum_out_of_sample_improvement_and_risk_checks(tmp_path):
    current, candidate, report = profiles()
    profile_path = tmp_path / "atlas_council_profile.json"
    audit_path = tmp_path / "audit_changelog.jsonl"
    profile_path.write_text(json.dumps(current), encoding="utf-8")

    result = promote_council_profile(
        current, candidate, report, profile_path=profile_path, audit_path=audit_path
    )

    saved = json.loads(profile_path.read_text(encoding="utf-8"))
    assert result["status"] == "PROMOTED"
    assert saved["agents"]["technical"]["weight"] == 1.2
    assert (tmp_path / "atlas_council_profile_v4.json").exists()
    assert json.loads(audit_path.read_text(encoding="utf-8"))["source"] == "auto_promoter"


@pytest.mark.parametrize("mutate, expected", [
    (lambda r: r.update(sample_size=99), "INSUFFICIENT_SAMPLE"),
    (lambda r: r.update(out_of_sample=False), "NOT_OUT_OF_SAMPLE"),
    (lambda r: r.update(candidate_accuracy=0.61), "IMPROVEMENT_BELOW_THRESHOLD"),
    (lambda r: r.update(candidate_max_drawdown_pct=9.0), "RISK_REGRESSION"),
    (lambda r: r.update(execution_environment="LIVE"), "NON_PAPER_EVIDENCE"),
    (lambda r: r.update(broker_execution_allowed=True), "BROKER_EXECUTION_EVIDENCE"),
    (lambda r: r["risk_checks"].update(leakage="FAIL"), "RISK_CHECK_FAILED"),
])
def test_rejects_candidate_without_mutating_profile(tmp_path, mutate, expected):
    current, candidate, report = profiles()
    mutate(report)
    profile_path = tmp_path / "atlas_council_profile.json"
    audit_path = tmp_path / "audit_changelog.jsonl"
    original = json.dumps(current)
    profile_path.write_text(original, encoding="utf-8")

    result = promote_council_profile(
        current, candidate, report, profile_path=profile_path, audit_path=audit_path
    )

    assert result["status"] == "REJECTED"
    assert result["reason"] == expected
    assert profile_path.read_text(encoding="utf-8") == original
    assert not list(tmp_path.glob("atlas_council_profile_v*.json"))


def test_audit_records_are_hash_chained(tmp_path):
    current, candidate, report = profiles()
    profile_path = tmp_path / "profile.json"
    audit_path = tmp_path / "audit.jsonl"
    profile_path.write_text(json.dumps(current), encoding="utf-8")

    promote_council_profile(current, candidate, report, profile_path=profile_path, audit_path=audit_path)
    second = dict(candidate)
    second["version"] = 6
    promote_council_profile(second, second, {**report, "incumbent_accuracy": 0.64, "candidate_accuracy": 0.68},
                            profile_path=profile_path, audit_path=audit_path)

    rows = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines()]
    assert rows[0]["previous_hash"] == "GENESIS"
    assert rows[1]["previous_hash"] == rows[0]["event_hash"]
    assert rows[0]["event_hash"] != rows[1]["event_hash"]


def test_rejects_non_finite_metrics(tmp_path):
    current, candidate, report = profiles()
    report["candidate_accuracy"] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        promote_council_profile(current, candidate, report,
                                profile_path=tmp_path / "profile.json",
                                audit_path=tmp_path / "audit.jsonl")
