# Council PAPER-quality review — 29 November 2026

This update adds a read-only Council evidence review, NOT a new trading strategy,
an active learning model, or a permission to place broker orders.

## Historical source and implementation status

The user's October 13 report assessed 348 settled PAPER trades with mean
-1.1222R and profit factor in R of 0.367. Its later 11:36 Beirut-time update
reported 408 closed and 10 open PAPER trades, two new entry-quality cards,
zero broker positions and a healthy Windows monitor. Those numbers are
HISTORICAL observations, not current November 29 host telemetry.

The frozen paired density experiment reported baseline training 119, dense
training 237, common calibration 73, historical test 42 and ZERO selected
historical predictions at threshold 0.8. That does not prove a profitable
training benefit. The first post-install check had no verified paired forward
settled results. The original source is preserved in
sources/ATLAS-Paper-Quality-Training-Plan-20261013.md.

The main repository currently lacks the experimental paper-quality writer
from the diverged branch codex/paper-quality-density-20261013. This
read-only review does not merge that branch or start its Windows monitor.

## What the new Council review reads

app/intelligence/council_quality_review.py consumes three private files in
the existing research directory (if they exist):

- density-experiment.json
- density-comparison.json
- quality-summary.json

It verifies a frozen SHADOW experiment, PAPER-only flags, matching experiment
IDs, chronological timestamps, paired baseline/dense reported counts and
finite summary metrics. Reports older than 24 hours are marked stale.
Historical holdout cases ARE included in the descriptive total of evaluated
results, while separately displaying paired cases scored by BOTH models.
Historical results remain excluded from forward-only evidence counts and
promotion review gates. Optional quality counts disclose legacy trades without
entry evidence and overshot simulated stops. Raw trading passwords, account
IDs and private ledger data are never copied to the review response.

The sanitized owner training overview exposes a council_quality_review
object. Its possible statuses are UNAVAILABLE, INVALID_EVIDENCE,
STALE_EVIDENCE, COLLECT_FORWARD_EVIDENCE and
REVIEW_REQUIRED_NOT_PROMOTED. Reaching >=100 reported paired settled
forward outcomes across >=5 distinct reported days is an initial REVIEW
trigger only. It is not a statistical guarantee, successful backtest,
profitable strategy, proof of unique trade IDs, or activation approval.

The report always sets automatic_promotion_allowed=false,
broker_execution_allowed=false and active_council_weights_changed=false.
It does NOT write Council profile weights or interfere with MT5 telemetry.

## Run without starting another monitor

In the existing Windows ATLAS working directory, PowerShell:

    .\.venv\Scripts\python.exe scripts\review_atlas_council_quality.py --directory .runtime\research\paper-quality

In a Linux checkout with a PRIVATE copy of the three research JSON files:

    python3 scripts/review_atlas_council_quality.py --directory /private/atlas/.runtime/research/paper-quality

The command only reads and prints sanitized aggregates. Exit code 0 means
readable current evidence; 1 means unavailable/stale; 2 means invalid
provenance. No status activates the Council challenger.

## Next scientific checks before any decision change

1. Audit unique closed PAPER trade_id/snapshot_id links, entry-time
   predictions, timestamps and no overlapping/future outcome leakage.
2. Audit extreme negative R (especially TRON/STELLAR), bid/ask,
   spread-to-stop, tick age, gap/slippage/commission and fill model.
3. Compare baseline and dense on identical subsequent opportunities,
   including abstentions; use purged temporal splits.
4. Measure net R separately from cash net P&L, costs, chronological
   drawdown, Brier, selection coverage and day/session/symbol/regime
   diversity, with uncertainty estimates and technical-agent ablation.
5. Verify a current Windows heartbeat, journal rotation and actual
   runtime risk limits. Do not open trades to meet a sample quota.
6. Require an explicit human-reviewed champion/challenger decision;
   never auto-promote.

IMPORTANT: the historical host report listed 10 concurrent/150 daily
entries/7% daily loss/3% aggregate open risk/2 per category, whereas
the checked-in main ops/run-atlas-paper-monitor.ps1 sets 5 concurrent
and 100 daily entries. Review actual host configuration first; this
change intentionally modifies NEITHER set of risk limits.

No local Windows host state, Council weights, broker account or
PAPER monitor were changed by this repository-only feature.

## 2 December 2026: historical test now included in Council results

Per owner request, the report and owner dashboard display:
- historical.test_cases_reported: frozen historical holdout opportunities;
- historical.paired_scored_reported: historical cases supported by both models;
- forward.paired_outcomes_reported: newly settled, paired forward PAPER outcomes;
- results_total.evaluated_cases_reported: historical holdout case count PLUS
  forward paired outcome count;
- results_total.paired_scored_reported: paired historical scored PLUS paired
  forward scored outcome count.

If the frozen manifest lacks historical_test_ids, the evaluator uses only
the number of historical cases scored by both models and labels that count
basis explicitly. If the manifest does contain IDs, duplicate or malformed
IDs and inconsistent model counts are rejected rather than padded.
Conflicting historical replay content between the experiment and comparison
is rejected. No identifiers are copied to the browser.

As of the historical October 13 installation check: historical holdout
reported 42 test cases; new forward paired settled results were zero;
the descriptive total therefore was 42. Zero predictions were selected
at threshold 0.8 in that historical holdout. These are historical facts
from a dated report, NOT a fresh verification of Windows or AWS state.

The combined count is not a pooled return or a count of profitable trades.
It does not independently prove the historical and forward sets are
distinct. Do NOT combine historical and forward Brier scores, mean R or
profit factor, nor claim an out-of-sample improvement based on raw counts.
The original >=100 forward paired settled outcomes across >=5 distinct
forward dates remains an initial human-review trigger, still without
automatic champion/challenger model promotion or trading permission.

The dashboard change requires deployment of the private API and web UI
on the host and the three private JSON research reports to be available.
Pulling GitHub code alone does not generate historical or forward results.
