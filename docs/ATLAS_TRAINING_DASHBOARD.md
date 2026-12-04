# ATLAS training dashboard

Owner-only panel at /dashboard#training, refreshed every 30 seconds through GET /api/runtime/training. The route verifies the existing authenticated owner identity before reading data and returns private, no-store aggregates. No trading state, risk setting, or broker order is modified.

Sources: the local paper ledger, live Council profile, settled Council journal, shadow report, and a bounded tail of the signal journal. Raw trades, account identifiers, paths, tokens, evidence and free-text event reasons are not returned.

Weights compare against the reconstructed profile immediately before the current UTC date. Missing history appears as a dash. Weight is influence, not a probability. Lower Brier is better. Asset classifications use the monitor's canonical universe registry. Unknown instruments remain Other.

Selector readiness requires both the configured minimum of settled examples and distinct UTC entry dates. Meeting these minimums does not bypass purging, label variation, or evaluation gates and never activates live trading.

Rejection counts are recent sampled events, not unique opportunities or the daily total. The API reads at most 512 KiB and 1,000 event lines, with explicit sample timestamps and a stale indicator after 180 seconds without a current event. Missing sources are unknown, never silently zero.

R returns are risk-normalized paper results; spread is included, commissions/fees excluded. Reports are exploratory, not proof of 80% success.

Deployment: ops/deploy_atlas_web_preserving.py validates TypeScript, builds a unique isolated candidate, checks pages and assets on local port 8014, then promotes the candidate. Every previous production bundle is retained under a unique name and restored on failed health checks. No recursive cleanup runs.

## AWS scheduled Council research (owner only; opt-in visibility)

The owner-only training endpoint can now include `aws_council_training`, a
sanitized read-only status from the private AWS PAPER challenger session
reports. This is a **separate** population from the historical holdout and
forward paired-score totals; do **not** add its counts to those totals.

Enable it on the *private API server only* with:

```text
ATLAS_AWS_COUNCIL_RESEARCH_REGION=us-east-1
ATLAS_AWS_COUNCIL_RESEARCH_BUCKET=<private-s3-bucket-from-cloudformation-output>
```

On the existing ATLAS AWS deployment, the research bucket is the
`PrivateResearchBucket` output of `AtlasCouncilResearchSessions`.
The API must use an AWS instance/task role with the minimum read-only S3
permissions: `s3:GetObject` for the input object and the bounded research
report prefix, plus `s3:ListBucket` restricted to those prefixes. Do not
put IAM keys or the bucket name in `NEXT_PUBLIC_*` browser environment
variables, GitHub source, or Telegram bot configuration.

The server requests only the HEAD of
`paper/atlas_council_training.jsonl` and bounded JSON reports from
`research/council-training/sessions/`, never the underlying journal bytes.
It returns only the session status, approximate evidence count, input
presence, UTC timestamp and immutable safety flags; no raw snapshots,
agent weights, bucket identifiers, AWS credentials, trade details or
model profiles are included.

Status meanings: `UNCONFIGURED` means no AWS integration is set;
`UNAVAILABLE` is AWS permission/network/error or incomplete listings;
`NO_INPUT` means the journal is missing; `NO_SESSIONS` means no
session report is present; `INSUFFICIENT_DATA` means fewer than
100 valid unique settled PAPER examples in the most recent run;
`CHALLENGER_RESEARCH_GENERATED` is research-only, not promotion.
`INVALID_REPORT` and `STALE_REPORT` (over 48h old) are
fail-closed. The backend always retains
`automatic_promotion_allowed=false` and
`broker_execution_allowed=false`.

The existing authentication/owner check is still enforced by
`/api/runtime/training`, with private `no-store` responses. This change
does not deploy an HTTPS backend or publish a website. The Telegram
Supabase project remains unrelated to ATLAS and is not reused for PAPER.
