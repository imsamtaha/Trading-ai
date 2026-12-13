# ATLAS v4.2 SMC Scalping and Binance Demo Bridge

## Scope

This release adds a deterministic Smart Money Concepts (SMC) research profile to the existing ATLAS market-analysis stack. It does not replace the production Council coordinator, Senior Risk controls, Executive decision layer, or Paper ledger.

The analysis extracts:
- Confirmed swing highs/lows and descriptive structure bias.
- Break-of-structure (BOS) events.
- Wick-through / close-back liquidity sweeps.
- Three-candle fair-value-gap (FVG) zones.
- ATR(14) and candidate opposing-candle order blocks after displacement.

SMC labels are derived from OHLC data. They do not prove institutional participation, intent, or future direction.

## Timeframe policy

- 1m / 3m / 5m: entry timing only.
- 5m / 15m / 30m / 1h: higher-timeframe directional context.
- A setup is marked WATCH only when all four context frames agree on a directional bias and the selected entry frame agrees. Otherwise the response is WAIT_FOR_ALIGNMENT.
- The service returns analysis only. It does not create an executable trade intent or place orders.

## API

- `GET /dashboard/binance-scalping?symbol=BTCUSDT&interval=1m&limit=180`
- `GET /dashboard/binance-demo-status` — configuration readiness only; it does not authenticate the private account.
- `GET /dashboard/binance-demo-account` — signed, read-only Demo account summary; requires `X-Atlas-Demo-Token`.

## Binance Demo bridge configuration

Set these as server-side environment variables or deployment secrets. Never put them in browser variables, source code, logs, or a public dashboard bundle:

```env
BINANCE_ENVIRONMENT=demo
BINANCE_REST_BASE_URL=https://testnet.binance.vision/api
BINANCE_API_KEY=
BINANCE_API_SECRET=
ATLAS_BINANCE_DEMO_BRIDGE_TOKEN=
ATLAS_LIVE_TRADING=false
```

Use a Binance Spot Demo API key with account-read permission only. The adapter rejects non-Demo environments and any REST base URL other than the official Demo endpoint. The adapter intentionally has no order-submission method or route.

The status endpoint can report configured-but-unverified. A connected state is reported only after the signed account read succeeds. If credentials are not configured, account connectivity remains unverified.

## Operational verification

1. Keep `ATLAS_LIVE_TRADING=false`.
2. Set the Demo key, secret and a strong private bridge token in the backend secret store.
3. Check `GET /dashboard/binance-demo-status`.
4. Call `GET /dashboard/binance-demo-account` with the private token header from an authenticated operator environment.
5. Confirm `environment=demo`, `order_execution=disabled`, and `live_trading=false`.
6. Run the full Python tests and frontend build before deploying.

No production deployment or account connection is implied by a successful source-code build.
