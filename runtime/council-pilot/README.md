# ATLAS Council pilot

Internal EUR/USD decision support with five roles. The React dashboard displays completed Alpha Vantage candles at 5m, 15m, 30m and 1h. Longer windows use complete contiguous sets of 5m candles. A Durable Object pushes refresh notifications after scheduled pulls, and TanStack Query retrieves a timestamped snapshot. The feed has a five-minute target cadence.

Market Structure and Macro / News receive only their scoped evidence through Claude's structured outputs. The deterministic Chair requires agreement. The deterministic Risk Manager requires fresh evidence, configured limits, and no unresolved directional observation. It caps the indicative EUR/USD units by paper risk budget and capital, and stops new directions at the historical observation drawdown threshold. The Evaluator records the close exactly 15 minutes after the reference close, and directional movement divided by the reference risk distance. These observations measure directional movement before costs. They carry no fills, orders, portfolio P&L, or promotion authority.

D1 stores decisions before their evaluated outcomes, including the input evidence, rule version, model, and available seat reports. Cron slots and observations have unique keys. A missing horizon candle leaves the decision unresolved and blocks later directions until a source candle exists. KV stores operator configuration. The dashboard remains readable while sessions are disabled. There are no broker adapters or write routes in this pilot.

## Run locally

From this directory, with Node 22 or newer:

```sh
npm ci
npm test
npm run build
npm run db:local
npm run worker -- --local --test-scheduled --port 8787 --var LOCAL_DEV:true
```

In another terminal, run `npm run dev` and open `http://127.0.0.1:5173`. The local scheduled-event endpoint is `http://127.0.0.1:8787/__scheduled`. This development setup displays empty states and records a closed result when a session lacks configured evidence. The release configuration contains no local auth override.

## Deploy privately

1. Provision a Cloudflare Pages project, a same-zone proxied hostname, D1 and KV. Apply the D1 migration using `npx wrangler d1 migrations apply DB --remote` with the real database ID.
2. Protect the **entire** Pages custom hostname with a hostname-based Cloudflare Access application restricted to the internal team. Protect preview URLs and apply an Access policy or redirect for the default public Pages hostname. Keep the Worker’s development and preview URLs disabled. Add a Worker route matching only `<internal-hostname>/api/*` in the zone. The frontend and API use this single origin, including WebSocket upgrades.
3. Set Worker variables `APP_ORIGIN` to the exact HTTPS origin, `ACCESS_ISSUER` to the team issuer, `ACCESS_AUD` to the application's audience tag, and `CLAUDE_MODEL` to an account-enabled model supporting structured outputs. Use `wrangler secret put` for `ALPHA_VANTAGE_API_KEY` and `ANTHROPIC_API_KEY`. The Alpha Vantage account needs FX_INTRADAY and NEWS_SENTIMENT access at the selected cadence.
4. Deploy the Worker with the committed Cron list empty. Build and deploy Pages with `npx wrangler pages deploy dist --project-name <project>`. Verify the hostname and API require sign-in, the WebSocket upgrades for an authorized browser, and no source data is fabricated in empty states.
5. Set the `pilot` KV value to a JSON object with `enabled` (boolean), `capitalUsd`, `riskUsd`, and `maxDrawdownR` (positive numbers). Choose actual internal paper limits before enabling. Start with `enabled: false` and set Cron to `*/5 * * * *` after input and access verification. Enable the KV switch after verifying the deployment, then inspect the first recorded session. KV changes propagate eventually. Disable the Cron trigger when pausing scheduled provider calls at deployment level.

Keep the previous ATLAS runtime and dashboards on their existing routes. This pilot has its own bindings and hostname. Funding, paid users and real execution are outside its scope.
