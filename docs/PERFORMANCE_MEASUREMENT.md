# ATLAS Performance Measurement Protocol

This runbook implements the internal methodology in the 6 December 2026
"منهجية قياس وتحسين الأداء" presentation against the current FastAPI repository.

## Scope and route mapping

The presentation names four legacy tRPC procedures
(`assistant.send`, `council.runDemo`, `simulator.open`, `owner.overview`).
Those exact procedure names are not present in this repository's FastAPI entry
points. Do not pretend they are measured. Map each user journey to its actual
FastAPI route after inspecting the deployed route table; record the route
template, not the raw URL.

## Telemetry now included

- HTTP duration and status by FastAPI route template.
- p50, p95 and p99, sample count and 5xx count.
- Opaque random request context and allow-listed dependency stage timer
  (`db`, `pool`, `llm`, `app`) for later explicit instrumentation.
- A bounded in-process sample buffer (2,000 requests); process restart clears it.
- `GET /internal/performance` is disabled unless
  `ATLAS_OBSERVABILITY_ENABLED=true` and requires the existing owner dashboard
  Basic credentials (`ATLAS_OWNER_DASHBOARD_USER/PASSWORD`).

No request bodies, response bodies, query strings, raw paths, cookies,
authorization headers, emails, session tokens or ownership identifiers are
read or stored. Stage metrics are absent until a dependency call is explicitly
wrapped with `measure_stage("db" | "pool" | "llm" | "app")`.

## Baseline protocol

1. Enable telemetry only on the isolated test deployment.
2. Record code revision, provider/model, schema/data volume, test window,
   synthetic dataset, request count, concurrency and warm/cold state.
3. Capture a baseline for each mapped journey; retain p50/p95/p99, sample
   count, 5xx and timeout rates, and DB/pool/LLM stage distributions once
   those hooks are instrumented.
4. Change one optimization class at a time.
5. Repeat the exact workload and environment. Report cold and warm runs
   separately; invalidate comparisons when a relevant condition changes.
6. Compute gain per percentile: `(before - after) / before * 100`.
7. Accept a p95 improvement only when `after_p95 <= before_p95 - noise_band`,
   where the initial noise band is the range of three repeated baseline runs.
8. Never call it an improvement if functional correctness, 5xx, timeout,
   authorization or paper-safety checks regress.

## Ordered optimization gates

| Stage | Performance evidence | Functional/security acceptance |
|---|---|---|
| 0 Observability | Decompose total request time into DB, pool, LLM and local work | No response/content change |
| 1 Index review | Named-query EXPLAIN ANALYZE, rows scanned/read, query p95 | Same ordering, counts and ownership boundaries |
| 2 Simulator aggregation | Transaction duration and rows aggregated while locked | 100% match to reference cases |
| 3 Authentication | Remove unnecessary user-row writes | Same roles, denials and profile |
| 4 LLM timeouts | End-to-end time including retries and timeout rate | No council decision after timeout |
| 5 Dashboard/logs | DB round trips, response size and p95 | Newest-first ordering and exact counts |

## Safety gates

- Do not write to or load-test the shared development/production database.
- Use a local or isolated database with synthetic data for writes and load tests.
- EXPLAIN/SHOW INDEX are diagnostic reads only; schema/index changes require
  a separately approved migration window.
- Keep execution PAPER-only; do not enable broker order routes.
- Roll out gradually and revert the application revision if p95, errors,
  timeouts, functional behavior or security regress.
- Current telemetry is process-local and not a substitute for durable
  observability; do not infer historical baselines from a restarted process.
