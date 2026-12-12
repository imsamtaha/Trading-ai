# Binance Demo and Live Account Setup

The ATLAS dashboard now includes public Spot prices/candles, deterministic technical/structure analysis, and a signed **read-only account connectivity check**. The account check verifies access to Binance's signed `/api/v3/account` endpoint but deliberately does not return balances or positions and contains no order-placement methods. The client cannot prove the API key's permission scope; restrict the key to read-only in Binance itself.

## Account label

The requested account owner label is `business.samirtaha@gmail.com`. This is metadata only; Binance authentication requires API credentials created inside the Binance account.

## 1. Binance Demo Trading

1. Sign in to Binance and open [Demo Trading](https://www.binance.com/en/demo-trading).
2. Open API Management from within the Demo Trading environment and create a dedicated demo API key.
3. Keep the key separate from production credentials.
4. Copy `binance-demo.env.example` to a private runtime environment file.
5. Set `BINANCE_API_KEY` and `BINANCE_API_SECRET` in the secret manager.
6. Use the official Spot Demo REST base URL: `https://demo-api.binance.com/api`.
7. Configure ATLAS_BINANCE_DEMO_BRIDGE_TOKEN as a high-entropy server secret. Keep ATLAS_BINANCE_DEMO_TRADING_ENABLED=false until the Demo account and controls are verified.

Official API reference: [Binance Spot Demo Mode](https://developers.binance.com/en/docs/products/spot/demo-mode/general-info).

Binance notes that Demo Trading is a simulated environment and may differ from production in pricing, order-book behavior, and execution. Availability can vary by region and product.

## 2. Binance Live account — read-only

1. In the live Binance account, create a separate API key dedicated to ATLAS.
2. Grant **read-only/account-read permissions only**. Do not enable Spot Trading, Margin, Futures, Withdrawals, or transfer permissions.
3. Apply IP restrictions for the server's fixed outbound IP where available.
4. Copy `binance-live-readonly.env.example` into a private server environment.
5. Store the production API key and secret in AWS Secrets Manager or an equivalent secret manager.
6. Set `BINANCE_ENVIRONMENT=live_read_only` and `BINANCE_LIVE_READ_ONLY_ACK=true` only after checking the key is read-only. The adapter uses separate `BINANCE_LIVE_API_KEY` and `BINANCE_LIVE_API_SECRET` variables.

Live base URL: `https://api.binance.com/api`.

## 3. ATLAS safety boundary

Keep these flags unchanged:

```env
ATLAS_LIVE_TRADING=false
ATLAS_ENVIRONMENT=paper
ATLAS_DASHBOARD_ONLY=true
ATLAS_AGENT_PAPER_EXECUTION_ENABLED=false
```

A live account connection is not the same as live trading. This setup is intended for read-only account observation; it must not enable order placement.

## 4. ATLAS Binance Demo bridge

The repository provides:
- GET /dashboard/binance-tickers — public current Spot quotes for the dashboard, refreshed every 10 seconds.
- GET /dashboard/binance-demo-status — safe bridge readiness only; it reports whether secrets are present but does not verify credentials or claim an account is connected.
- GET /dashboard/binance-demo-account — private account/balance read protected by the X-Atlas-Demo-Token header; use only in a private owner workflow.
- POST /dashboard/binance-demo-order — explicitly confirmed Spot MARKET order on the official Demo REST host only, protected by the same token and a server-side opt-in.

Set these values only in the private server environment:

    BINANCE_ENVIRONMENT=demo
    BINANCE_REST_BASE_URL=https://demo-api.binance.com/api
    BINANCE_API_KEY=<demo-api-key>
    BINANCE_API_SECRET=<demo-api-secret>
    ATLAS_BINANCE_DEMO_BRIDGE_TOKEN=<high-entropy-private-token>
    ATLAS_BINANCE_DEMO_TRADING_ENABLED=false
    ATLAS_LIVE_TRADING=false
    ATLAS_DASHBOARD_ONLY=true

To enable demo order submission after verifying the Demo account, set ATLAS_BINANCE_DEMO_TRADING_ENABLED=true. Every order still requires the private bridge token and explicit confirmed=true. The adapter rejects a production REST URL and refuses operation if ATLAS_LIVE_TRADING=true. Never put the bridge token or API credentials in browser code, GitHub, or chat.

The live price strip uses public REST polling every 10 seconds, not a WebSocket stream. The status panel reports configured secrets only; private account/order routes remain unverified against your Binance Demo account until credentials and the server-side token are configured and a private connectivity test succeeds.

## 5. Current implementation status

- Demo credential template: added.
- Live read-only credential template: added.
- Setup instructions: added.
- Signed demo account connectivity check: implemented at `GET /dashboard/binance-account-status`.
- Signed live read-only connectivity check: implemented behind `BINANCE_LIVE_READ_ONLY_ACK=true` and separate production credentials.
- Dashboard displays market data, account-connection status, live public prices, and Binance Demo bridge readiness; private balances are not exposed by the read-only status check.
- Regression tests cover HMAC signing, environment separation, live opt-in, balance redaction, Demo-only order routing, explicit confirmation, and ticker validation; run them in the deployment environment before release.
- No credentials were supplied or stored. Demo order submission remains disabled by default.
