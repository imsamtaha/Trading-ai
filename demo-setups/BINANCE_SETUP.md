# Binance Demo and Live Account Setup

The ATLAS dashboard now includes a **read-only Binance Spot market-data adapter** for public prices, candles, and deterministic technical/structure analysis. It does not authenticate a Binance account, read private balances/positions, or submit orders. The credential templates below are preparation only; they do not prove that a private account is connected.

## Account label

The requested account owner label is `business.samirtaha@gmail.com`. This is metadata only; Binance authentication requires API credentials created inside the Binance account.

## 1. Binance Demo Trading

1. Sign in to Binance and open [Demo Trading](https://www.binance.com/en/demo-trading).
2. Open API Management from within the Demo Trading environment and create a dedicated demo API key.
3. Keep the key separate from production credentials.
4. Copy `binance-demo.env.example` to a private runtime environment file.
5. Set `BINANCE_API_KEY` and `BINANCE_API_SECRET` in the secret manager.
6. Use the official Spot Demo REST base URL: `https://demo-api.binance.com/api`.
7. Test connectivity and account permissions before implementing any order workflow.

Official API reference: [Binance Spot Demo Mode](https://developers.binance.com/en/docs/products/spot/demo-mode/general-info).

Binance notes that Demo Trading is a simulated environment and may differ from production in pricing, order-book behavior, and execution. Availability can vary by region and product.

## 2. Binance Live account — read-only

1. In the live Binance account, create a separate API key dedicated to ATLAS.
2. Grant **read-only/account-read permissions only**. Do not enable Spot Trading, Margin, Futures, Withdrawals, or transfer permissions.
3. Apply IP restrictions for the server's fixed outbound IP where available.
4. Copy `binance-live-readonly.env.example` into a private server environment.
5. Store the production API key and secret in AWS Secrets Manager or an equivalent secret manager.
6. Verify account identity and read-only permissions before exposing any account telemetry to a dashboard.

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

## 4. Current implementation status

- Demo credential template: added.
- Live read-only credential template: added.
- Setup instructions: added.
- Binance adapter, authentication, account verification, and dashboard telemetry: **not implemented or tested by these documentation/configuration changes**.
- No credentials were supplied or stored.
