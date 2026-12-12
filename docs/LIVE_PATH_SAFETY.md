# ATLAS Live Path — Readiness Only

The repository now contains an isolated live-path readiness evaluator at
`app/execution/live_readiness.py`. It checks data freshness/completeness,
risk-control validity, council consensus, audit logging, and operator review.

## Current behavior

- This is a readiness/reporting component only.
- It does not connect to MT5, cTrader, an exchange, or a broker.
- It does not accept credentials and cannot submit, amend, or cancel orders.
- A successful checklist returns `READY_FOR_REVIEW`, not permission to trade.
- The result always includes `live_execution_disabled_by_safety_policy`.
- No production deployment or broker-side permission was changed.

## Required environment policy

```env
ATLAS_LIVE_TRADING=false
ATLAS_DASHBOARD_ONLY=true
ATLAS_AGENT_PAPER_EXECUTION_ENABLED=false
```

Use paper simulation and read-only market data for testing. Any future change
to execution permissions requires a separate safety, authorization, and
compliance review; this module intentionally provides no activation switch.
