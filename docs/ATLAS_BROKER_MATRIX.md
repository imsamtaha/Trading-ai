# ATLAS broker matrix: Binance + FxPro MT5

ATLAS supports two broker contexts in the dashboard:

| Broker | Demo | Live |
|---|---|---|
| Binance | Spot Demo and USDⓈ-M Futures Demo, with separate credentials | Read-only account context; order execution locked |
| FxPro MT5 | MT5 demo account via dedicated terminal | Read-only account context; order execution locked |

## Status endpoint

- `GET /dashboard/broker-modes` reports whether required credential fields exist (never returns secrets), selected dashboard context, and the hard-disabled live execution gate.
- `ATLAS_SELECTED_BROKER` accepts `binance` or `fxpro_mt5`; `ATLAS_SELECTED_MODE` accepts `demo` or `live`. These are dashboard context values, not proof of a broker connection and not an order-routing command.

## Credentials and hosting

Use `demo-setups/atlas-broker-matrix.env.example` as a variable-name template. Store actual credentials in AWS Secrets Manager or the deployment secret store. Never commit secrets or paste them into chat. Binance Spot, Binance USDⓈ-M Futures, FxPro MT5 Demo, and FxPro MT5 Live require separate credentials.

FxPro MT5 Python integration requires a Windows host with the MT5 terminal installed and logged into the intended account. Host the MT5 worker separately from the public dashboard; do not assume the Linux web process can operate the terminal.

## Live execution safety

Live mode is read-only in this release. No live orders, strategy deployment to real-money accounts, withdrawals, or transfers are enabled. A separate release must validate broker/account identity, symbol specifications, risk sizing, stop-loss protection, margin/leverage/liquidation constraints, idempotent submission, reconciliation, loss limits, kill switch, and explicit operator activation.

## Simple Binance connection (partner-gated)

ATLAS's intended customer flow is a one-button **Connect Binance** authorization using Binance Fast API. The partner-readiness checklist and application profile are in [BINANCE_FAST_API_PARTNER_READINESS.md](BINANCE_FAST_API_PARTNER_READINESS.md). This flow is not active yet: Binance requires entity verification and OAuth Security KYB, then issues client credentials and approves scopes. Until those steps are complete, the existing registry must not be described as a connected account or one-click integration. Each customer must authorize their own Binance account; ATLAS must isolate credentials, balances, orders, positions and risk limits per user.
