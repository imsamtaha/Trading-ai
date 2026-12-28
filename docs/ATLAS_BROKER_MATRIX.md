# ATLAS broker matrix: Binance + FxPro MT5

ATLAS supports two broker contexts in the dashboard:

| Broker | Demo | Live |
|---|---|---|
| Binance | Spot Demo and USDⓈ-M Futures Demo, with separate credentials | Read-only account context; order execution locked |
| FxPro MT5 | MT5 demo account via dedicated terminal | Owner-confirmed manual live route exists; disabled unless every server-side gate is explicitly enabled |

## Status endpoint

- `GET /dashboard/broker-modes` reports whether required credential fields exist (never returns secrets), selected dashboard context, and the hard-disabled live execution gate.
- `ATLAS_SELECTED_BROKER` accepts `binance` or `fxpro_mt5`; `ATLAS_SELECTED_MODE` accepts `demo` or `live`. These are dashboard context values, not proof of a broker connection and not an order-routing command.

## Credentials and hosting

Use `demo-setups/atlas-broker-matrix.env.example` as a variable-name template. Store actual credentials in AWS Secrets Manager or the deployment secret store. Never commit secrets or paste them into chat. Binance Spot, Binance USDⓈ-M Futures, FxPro MT5 Demo, and FxPro MT5 Live require separate credentials.

FxPro MT5 Python integration requires a Windows host with the MT5 terminal installed and logged into the intended account. Host the MT5 worker separately from the public dashboard; do not assume the Linux web process can operate the terminal.

## Live execution safety

FxPro MT5 has a guarded manual live-order pathway (`POST /mt5/prepare-order` followed by `POST /mt5/test-order`). It remains disabled by default and requires all of: `ATLAS_LIVE_TRADING=true`, `ATLAS_LIVE_CONFIRMATION_ENABLED=true`, `ATLAS_FXPRO_MT5_MANUAL_READY=true`, owner execution token, exact owner MT5 login/server identity, and a fresh one-time confirmation bound to the exact order. The live endpoint now enforces the same FxPro-specific manual route policy as the broker selector. The order path performs a fresh quote/risk preflight and rechecks account and position state before submission. Automatic execution remains independently gated and is not enabled by this manual pathway. Binance and cTrader order submission remain locked. No production environment variables were changed and no live order was placed. Before enabling real-money execution, verify the Windows MT5 terminal is logged into the intended FxPro account, test the entire flow on demo, inspect broker symbol/volume/stop constraints, verify loss limits and emergency stop behavior, and obtain explicit operator activation.

## Simple Binance connection (partner-gated)

ATLAS's intended customer flow is a one-button **Connect Binance** authorization using Binance Fast API. The partner-readiness checklist and application profile are in [BINANCE_FAST_API_PARTNER_READINESS.md](BINANCE_FAST_API_PARTNER_READINESS.md). This flow is not active yet: Binance requires entity verification and OAuth Security KYB, then issues client credentials and approves scopes. Until those steps are complete, the existing registry must not be described as a connected account or one-click integration. Each customer must authorize their own Binance account; ATLAS must isolate credentials, balances, orders, positions and risk limits per user.
