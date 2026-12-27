# ATLAS Multi-Broker Routing

The broker catalog is exposed at `GET /brokers`. It is metadata only: it does
not connect to an account, authorize a user, or submit an order.

## Registered choices

| Broker | Current integration state | Order submission |
|---|---|---|
| Binance USDⓈ-M Futures | Public market data and signed account reads | Disabled; no Futures order adapter |
| FxPro MT5 | Existing MT5 adapter and owner live gate | Existing guarded path; route policy is independently gated |
| cTrader | Provider selected for future adapter work | Disabled; OAuth/account adapter not yet implemented |

## Modes

Each broker account/strategy is intended to select its own mode:

- `signals_only`: read-only; never submits orders.
- `manual`: requires a fresh, exact-order, one-time owner confirmation.
- `automatic`: separately gated; does not inherit manual approval.

The route policy helper is `app.execution.broker_routing.resolve_broker_route`.
It resolves a policy decision only. A positive policy result is not a substitute
for provider authentication, account ownership checks, instrument constraints,
risk checks, idempotency, emergency stop, broker response reconciliation, or
immutable audit records.

## Fail-closed environment controls

All controls default to false.

- `ATLAS_LIVE_TRADING=true`: global live-execution kill switch.
- `ATLAS_LIVE_CONFIRMATION_ENABLED=true`: enables the existing manual-confirmation path.
- `ATLAS_FXPRO_MT5_MANUAL_READY=true`: operator readiness flag for FxPro manual routing.
- `ATLAS_AUTO_EXECUTION_ENABLED=true`: separate automatic-mode master switch.
- `ATLAS_FXPRO_MT5_AUTO_READY=true`: operator readiness flag for FxPro automatic routing.

Binance Futures and cTrader order submission remain disabled at code level until
their provider adapters and broker-specific safety suites are implemented.
Setting environment flags cannot override that code-level capability.

Do not put API keys, MT5 passwords, OAuth tokens, or owner execution tokens in
source code, frontend configuration, logs, or dashboard responses. Use the
deployment secret manager.

## Current scope / not yet complete

This change adds the broker catalog, fail-closed policy preview API, and a responsive broker selector on the dashboard and connection workspace. The UI can preview signals-only, manual, and automatic policy states per selected broker. The preview is deliberately non-persistent and never submits an order. Binance order submission, cTrader OAuth, durable per-user broker preferences, broker account connection management for Binance/cTrader, and automatic-order dispatch are still not implemented. It does not change production environment variables, deploy the service, or enable live trading.
