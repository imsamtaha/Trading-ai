# ATLAS Platform Architecture

## Product shape

ATLAS is one platform with four independently permissioned experiences, backed by one canonical market-data and intelligence core.

1. **Autonomous Desk** — scans configured spot and USDⓈ-M Futures universes, enriches market context, evaluates strategies, applies risk controls, routes eligible orders, and monitors positions.
2. **Signals Network** — publishes approved signal events to Telegram and WhatsApp audiences, with tier-aware delivery and an auditable delivery ledger.
3. **Public Dashboard** — public market overview, selected delayed/aggregated quotes, educational analysis, published track record, and subscription conversion.
4. **Subscriber Dashboard** — authenticated paid workspace with real-time/plan-appropriate data, full signal history, advanced analysis, alerts, portfolio/risk views, and billing entitlements.

## Shared architecture

- **Market Data Gateway:** CoinMarketCap aggregate crypto quotes for broad market context; Binance Spot and USDⓈ-M Futures WebSocket streams for exchange-specific executable prices, order books, trades and candles. Normalize all events with provider, instrument, market type, exchange timestamp, receive timestamp, and staleness.
- **Research & Discovery:** symbol universe scanner, liquidity/volume filters, volatility/regime detection, news/event context, strategy candidate generation.
- **Analysis Engine:** deterministic indicators/market structure plus AI-assisted explanation and scenario analysis. AI may summarize evidence but must not bypass deterministic validation or risk policy.
- **Signal Registry:** immutable signal IDs, strategy/version, entry zone, invalidation, targets, risk/reward, confidence methodology, timestamps, expiry, status, and later outcome attribution.
- **Risk & Execution:** separate Spot and Futures adapters; pre-trade validation for allowed symbols, max notional, leverage, margin mode, exposure, daily loss, drawdown, slippage, spread, funding, liquidation distance, duplicate orders, and kill switch. Paper/demo first. Live execution requires explicit operator activation and independent risk gates.
- **Distribution:** event queue/outbox, subscriber entitlements, channel preferences, rate limits, retries, idempotency, delivery receipts, unsubscribe and consent state.
- **Identity & Billing:** one user identity, subscription status, role/plan entitlements, payment webhooks, access revocation, audit trail.
- **API & Web Apps:** public API separated from authenticated subscriber API and private operator API.
- **Observability:** structured logs, metrics, traces, data freshness, execution reconciliation, delivery failures, and incident alerts.

## Market data policy

CoinMarketCap is an aggregated reference source and is suitable for broad context, rankings, market capitalization and cross-market comparison. Do not treat CMC quotes as an exchange order-book price or as the price to submit an order against. For order decisions, validate the latest bid/ask, depth, symbol filters and mark/index/funding data from the exact Binance market being traded. Label timestamps and stale data; stop signal generation and execution when critical feeds exceed configured freshness limits. Check CMC plan entitlements, rate limits, attribution and redistribution terms before showing data to public or paid users.

## Autonomous workflow

1. Scan enabled symbols and market types on a schedule and from streaming events.
2. Reject instruments failing liquidity, spread, volatility, data-freshness or exchange-status filters.
3. Build multi-timeframe features and regime context.
4. Generate strategy candidates with deterministic strategies; use AI to explain, compare and summarize, not to invent missing price facts.
5. Run backtest/walk-forward and paper validation for strategy/version before promotion.
6. Pass candidate through risk engine and portfolio exposure checks.
7. In phase one, send to demo execution only; reconcile order, fill, fees, funding and position state.
8. Promote to live only after an explicit human-controlled enablement, independent approvals, tested kill switch, strict caps and monitoring.
9. Monitor open positions and exit conditions; reconcile exchange state as source of truth.
10. Store every decision, rejected candidate, order event, fill, model/strategy version and operator action.

## Signal lifecycle and delivery

Signal states: `CANDIDATE -> VALIDATED -> APPROVED -> PUBLISHED -> ACTIVE -> CLOSED/EXPIRED/CANCELLED`.
Only approved signals are distributed. Updates and closures reference the original signal ID. Telegram bots can publish to configured channels after bot admin access is granted. WhatsApp distribution must use the official WhatsApp Business Platform/Cloud API or an approved provider, with opt-in consent, approved templates where required, and opt-out handling. Do not use unofficial WhatsApp Web automation. Every delivery is entitlement checked, idempotent and logged.

## Dashboard access tiers

### Public
- Public market snapshot and selected CMC reference quotes with freshness/attribution labels.
- A limited set of delayed or explicitly public analysis.
- Published performance methodology and verified historical statistics, including fees and drawdowns.
- Product, pricing, risk disclosures and signup.

### Subscriber
- Authenticated account, plan and renewal state.
- Entitled signal feed, full signal lifecycle/history and push notifications.
- Advanced multi-timeframe analysis, watchlists and alert rules.
- Portfolio journal and risk analytics; exchange account connections should begin read-only.
- Higher data refresh quotas according to the data-provider license and plan.

### Operator/Admin (private)
- Scanner universe and strategy deployment controls.
- Demo/live environment state, risk caps, kill switch and execution reconciliation.
- Subscriber support, entitlements, channel delivery health and audit logs.
- No public route may expose secrets, exchange account data or private operational controls.

## Suggested delivery phases

### Phase 0 — Foundation
Canonical schemas, identity/roles, data gateway, event bus, observability, secrets management, CI tests, and environment separation.

### Phase 1 — Research and Demo Autonomous Desk
CMC context plus Binance Spot/Futures streaming market feeds; scanner, analysis, signal registry, paper and Demo execution. No live orders.

### Phase 2 — Signals Network
Telegram channel delivery, then WhatsApp Business API after business verification, consent and template setup. Add subscription tiers and delivery audit.

### Phase 3 — Public and Subscriber Dashboards
Public landing/dashboard, authenticated premium dashboard, billing webhooks, entitlements, access revocation, performance reporting and admin console.

### Phase 4 — Controlled Live Execution
Only after sustained demo evidence and independent review: limited symbols, low notional caps, leverage ceiling, daily loss stop, drawdown stop, manual approval, exchange-side key restrictions, and tested emergency shutdown. Expand gradually from measured evidence.

## Non-negotiable controls

- Live trading defaults to OFF; public and subscriber dashboard services have no exchange trading credentials.
- Separate Spot Demo, Spot Live, Futures Demo and Futures Live credentials and service identities.
- Withdrawal and transfer permissions remain disabled.
- CMC is not the execution price source.
- No AI-generated order can bypass deterministic risk validation.
- All public performance claims are net of fees/funding where possible and include methodology, sample size and drawdown.
- Subscriber access requires valid payment/entitlement state; channel opt-out and consent must be enforced.
- Secrets never enter source control or browser clients.
