# ATLAS Council PAPER Training and Promotion

## Safety boundary

- Council training accepts settled PAPER outcomes only.
- Every training example must retain `execution_environment=PAPER` and
  `broker_execution_allowed=false` provenance.
- Training writes a challenger profile to
  `data/atlas_council_candidate_profile.json`; it never writes the active
  profile.
- Promotion is a separate explicit operation. It does not connect to a broker,
  submit orders, or enable live execution.
- Do not promote using synthetic, guessed, in-sample, or unverified market data.

## Train a challenger

```bash
python scripts/train_atlas_council.py \
  --journal data/atlas_council_training.jsonl \
  --output data/atlas_council_candidate_profile.json
```

The CLI derives the next profile version from the current active profile when
one exists. The output path is rejected if it resolves to the active profile.

## Evaluation report required for promotion

The independent evaluator must write a JSON report containing:

```json
{
  "sample_size": 120,
  "out_of_sample": true,
  "execution_environment": "PAPER",
  "broker_execution_allowed": false,
  "candidate_profile_sha256": "<SHA-256 of canonical candidate JSON>",
  "incumbent_accuracy": 0.60,
  "candidate_accuracy": 0.64,
  "incumbent_max_drawdown_pct": 8.0,
  "candidate_max_drawdown_pct": 7.5,
  "risk_checks": {
    "max_drawdown": "PASS",
    "daily_loss": "PASS",
    "data_quality": "PASS",
    "leakage": "PASS"
  }
}
```

The default gate requires at least 100 independent out-of-sample PAPER examples,
an absolute accuracy improvement of at least 0.02, no maximum-drawdown
regression, and PASS for all four risk checks. The digest binds the report to
the exact candidate profile; retraining or editing the candidate invalidates
the report.

## Explicit promotion

```bash
python scripts/train_atlas_council.py \
  --journal data/atlas_council_training.jsonl \
  --output data/atlas_council_candidate_profile.json \
  --active-profile data/atlas_council_profile.json \
  --evaluation-report data/atlas_council_evaluation.json \
  --audit-log data/audit_changelog.jsonl \
  --promote
```

Promotion verifies the complete hash chain, including each event's
`previous_hash`, before changing the active profile. A durable
`PROMOTION_PREPARED` audit event is appended before the atomic profile
replacement, followed by `PROMOTION_APPLIED`. If final audit append fails,
the result is reported as `PROMOTED_AUDIT_FINALIZATION_PENDING`; it is not
reported as fully audited.

The previous active profile is backed up before replacement. Rejected
candidates are audited and do not modify the active profile.

## CloudShell helper

`scripts/atlas_paper_cloudshell_session.sh --check` validates the settled
PAPER journal without changing files. `--train` writes only the challenger
profile. It never invokes promotion or starts a broker, worker, or listener.
