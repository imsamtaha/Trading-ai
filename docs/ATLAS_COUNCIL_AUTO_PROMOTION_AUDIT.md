# ATLAS Council Auto-Promotion and Audit

## Safety model

- Council training always consumes settled `PAPER` outcomes with explicit
  `broker_execution_allowed=false` provenance.
- Training writes a challenger profile to
  `data/atlas_council_candidate_profile.json`; it does not overwrite the
  active Council profile.
- Promotion is a separate, explicit operation requiring an independent
  out-of-sample evaluation report.
- Promotion does not enable broker execution. Live order execution remains
  disabled and outside this module's authority.

## Promotion gates

The evaluator report must be JSON with these fields:

```json
{
  "sample_size": 120,
  "out_of_sample": true,
  "execution_environment": "PAPER",
  "broker_execution_allowed": false,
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

The default gate requires at least 100 independent settled examples and at
least +0.02 absolute accuracy improvement (two percentage points), no
increase in maximum drawdown, and every named risk check to pass. This is a
minimum engineering gate, not proof of future profitability. The evaluation
pipeline must use the same market-data provenance and a genuinely untouched
holdout period; do not evaluate on the training examples.

## Commands

Train and save a challenger only:

```bash
python scripts/train_atlas_council.py
```

Promote only after the independent evaluator has produced a report:

```bash
python scripts/train_atlas_council.py --promote \
  --evaluation-report data/atlas_council_evaluation.json
```

The active profile is backed up as
`atlas_council_profile_v{version}.json` before replacement. Every promotion
and rejection is appended to `data/audit_changelog.jsonl` with a SHA-256
hash chain, previous/current versions, timestamp, gate outcome, and source.
If the audit chain is malformed or altered, the operation fails closed.

## Operational limitations

- This implementation provides a guarded promotion function and explicit CLI
  handoff; it does not fabricate an evaluator report or schedule promotions.
- The current repository's cTrader adapter is account-status read-only; the
  MT5 monitor is read-only and records simulated trades. Neither is an order
  execution adapter.
- Connectors must independently verify real-market provenance, quote freshness,
  spread, missing bars, symbol mapping, and account environment before feeding
  the evaluation pipeline.
- Live account status may be read-only. No broker order endpoints are called.
- The JSONL hash chain is tamper-evident, not immutable storage. For stronger
  audit guarantees, export records to append-only/WORM storage with restricted
  IAM and retention policies.
