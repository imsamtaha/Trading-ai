import { DurableObject } from 'cloudflare:workers'
import { createRemoteJWKSet, jwtVerify } from 'jose'
import { aggregate, chair, checkEvidence, evaluate, HORIZON, parseConfig, risk, RULES, SOURCE, STEP, WINDOWS, type Candle, type Direction, type Window } from './domain'
import { market, news, seat } from './providers'

interface Env {
  DB: D1Database
  CONFIG: KVNamespace
  STREAM: DurableObjectNamespace<MarketStream>
  ACCESS_ISSUER?: string
  ACCESS_AUD?: string
  APP_ORIGIN?: string
  LOCAL_DEV?: string
  ALPHA_VANTAGE_API_KEY?: string
  ANTHROPIC_API_KEY?: string
  CLAUDE_MODEL?: string
}

const keys = new Map<string, ReturnType<typeof createRemoteJWKSet>>()

async function authorize(req: Request, env: Env): Promise<boolean> {
  const url = new URL(req.url)
  if (env.LOCAL_DEV === 'true' && ['127.0.0.1', 'localhost'].includes(url.hostname)) return true
  if (!env.ACCESS_ISSUER || !env.ACCESS_AUD || url.origin !== env.APP_ORIGIN ||
      !/^https:\/\/[a-z0-9-]+\.cloudflareaccess\.com$/.test(env.ACCESS_ISSUER)) return false
  const token = req.headers.get('Cf-Access-Jwt-Assertion')
  if (!token) return false
  try {
    let jwks = keys.get(env.ACCESS_ISSUER)
    if (!jwks) {
      jwks = createRemoteJWKSet(new URL('/cdn-cgi/access/certs', env.ACCESS_ISSUER))
      keys.set(env.ACCESS_ISSUER, jwks)
    }
    await jwtVerify(token, jwks, {
      issuer: env.ACCESS_ISSUER, audience: env.ACCESS_AUD, algorithms: ['RS256'], requiredClaims: ['exp', 'sub'],
    })
    return true
  } catch {
    return false
  }
}

type Pending = { slot: number; decision: Direction; reference_time: number; reference_price: number; risk_distance: number }

async function resolveObservations(db: D1Database) {
  const { results } = await db.prepare(`
    SELECT s.slot, s.decision, s.reference_time, s.reference_price, s.risk_distance, c.close
    FROM sessions s JOIN candles c ON c.time = s.reference_time + ?
    WHERE s.decision IN ('LONG', 'SHORT')
      AND NOT EXISTS (SELECT 1 FROM observations o WHERE o.slot = s.slot)
    ORDER BY s.slot LIMIT 20`).bind(HORIZON).all<Pending & { close: number }>()
  if (!results.length) return
  const inserts = results.flatMap(row => {
    const r = evaluate(row.decision, row.reference_price, row.close, row.risk_distance)
    return r === null ? [] : [db.prepare('INSERT INTO observations VALUES (?, ?, ?, ?) ON CONFLICT(slot) DO NOTHING')
      .bind(row.slot, row.reference_time + HORIZON + STEP, row.close, r)]
  })
  if (inserts.length) await db.batch(inserts)
}

async function cycle(env: Env, slot: number): Promise<void> {
  const db = env.DB
  const claim = await db.prepare("INSERT INTO sessions(slot,status) VALUES (?, 'PROCESSING') ON CONFLICT(slot) DO NOTHING").bind(slot).run()
  if (!claim.meta.changes) return
  const save = (reason: string, evidence: object = {}, reports: object = {}, side: Direction = 'NO_TRADE',
    trade: { time: number; close: number; distance: number; units: number } | null = null) =>
    db.prepare(`UPDATE sessions SET status='RECORDED', decision=?, reason=?, evidence=?, reports=?,
      reference_time=?, reference_price=?, risk_distance=?, candidate_units=? WHERE slot=? AND status='PROCESSING'`)
      .bind(side, reason, JSON.stringify({ rules: RULES, ...evidence }), JSON.stringify(reports),
        trade?.time ?? null, trade?.close ?? null, trade?.distance ?? null, trade?.units ?? null, slot).run()
  let verifiedEvidence: object = {}
  let verifiedReports: object = {}
  try {
    const cfg = parseConfig(await env.CONFIG.get('pilot', 'json'))
    if (!cfg?.enabled) { await save('Paper sessions disabled or risk settings unavailable.'); return }
    if (!env.ALPHA_VANTAGE_API_KEY) { await save('Market-data credentials unavailable.'); return }
    const now = Math.floor(Date.now() / 1000)
    if (now < slot || now - slot > STEP) { await save('Scheduled cycle arrived outside its time window.'); return }
    const bars = await market(env.ALPHA_VANTAGE_API_KEY, now)
    await db.prepare(`INSERT INTO candles(time, open, high, low, close)
      SELECT json_extract(value,'$.time'), json_extract(value,'$.open'), json_extract(value,'$.high'),
             json_extract(value,'$.low'), json_extract(value,'$.close') FROM json_each(?) WHERE 1
      ON CONFLICT(time) DO NOTHING`).bind(JSON.stringify(bars)).run()
    await resolveObservations(db)
    const recent = checkEvidence(bars, now)
    const capturedAt = new Date(now * 1000).toISOString()
    if (!recent) { await save('Market evidence is stale or incomplete.', { source: SOURCE, capturedAt, candles: bars.slice(-20) }); return }
    const evidence = { source: SOURCE, capturedAt, candles: recent }
    verifiedEvidence = evidence
    const readRisk = await db.batch<{ value: number }>([
      db.prepare('SELECT directional_r AS value FROM observations ORDER BY observed_at, slot'),
      db.prepare(`SELECT COUNT(*) AS value FROM sessions s WHERE
        (s.status='PROCESSING' AND s.slot<>? AND s.slot>?)
        OR (s.decision IN ('LONG','SHORT') AND NOT EXISTS(SELECT 1 FROM observations WHERE slot=s.slot))`).bind(slot, slot - STEP),
    ])
    const verdict = risk(cfg, recent, readRisk[0].results.map(row => row.value), !!readRisk[1].results[0]?.value)
    if (!verdict.ok) { await save(verdict.reason, evidence, { risk: verdict }); return }
    verifiedReports = { risk: verdict }
    if (!env.ANTHROPIC_API_KEY || !env.CLAUDE_MODEL) {
      await save('Claude seats are unconfigured.', evidence, { risk: verdict }); return
    }
    const headlines = await news(env.ALPHA_VANTAGE_API_KEY, now)
    if (!headlines.length) { await save('Recent USD news evidence unavailable.', evidence, { risk: verdict }); return }
    const audit = { ...evidence, headlines, model: env.CLAUDE_MODEL, riskConfig: cfg }
    verifiedEvidence = audit
    const [technical, macro] = await Promise.allSettled([
      seat(env.ANTHROPIC_API_KEY, env.CLAUDE_MODEL, 'technical', recent),
      seat(env.ANTHROPIC_API_KEY, env.CLAUDE_MODEL, 'macro', headlines),
    ])
    const reports = {
      technical: technical.status === 'fulfilled' ? technical.value : null,
      macro: macro.status === 'fulfilled' ? macro.value : null,
      risk: verdict,
    }
    verifiedReports = reports
    if (!reports.technical || !reports.macro) { await save('A Claude seat report was unavailable.', audit, reports); return }
    const side = chair(reports.technical, reports.macro)
    if (side === 'NO_TRADE') { await save('The evidence seats did not agree on a direction.', audit, reports); return }
    const enabled = parseConfig(await env.CONFIG.get('pilot', 'json'))
    if (!enabled?.enabled || JSON.stringify(enabled) !== JSON.stringify(cfg) ||
        !checkEvidence(bars, Math.floor(Date.now() / 1000))) {
      await save('Risk settings or evidence changed before decision recording.', audit, reports); return
    }
    const last = recent.at(-1)!
    const existing = await db.prepare("SELECT 1 FROM sessions WHERE reference_time=? AND decision IN ('LONG','SHORT')").bind(last.time).first()
    if (existing) { await save('This closed candle already has a directional decision.', audit, reports); return }
    await save('Both evidence seats agreed. Deterministic risk passed.', audit, reports, side,
      { ...last, distance: verdict.distance, units: verdict.units })
  } catch {
    await save('Council evidence or an upstream service could not be verified.', verifiedEvidence, verifiedReports)
  }
}

export class MarketStream extends DurableObject<Env> {
  async run(slot: number) {
    try {
      await cycle(this.env, slot)
    } finally {
      for (const socket of this.ctx.getWebSockets()) {
        try { socket.send('refresh') } catch { socket.close() }
      }
    }
  }

  async fetch(request: Request): Promise<Response> {
    if (request.headers.get('Upgrade')?.toLowerCase() !== 'websocket') return new Response(null, { status: 426 })
    if (this.ctx.getWebSockets().length >= 50) return new Response(null, { status: 503 })
    const pair = new WebSocketPair()
    this.ctx.acceptWebSocket(pair[1])
    return new Response(null, { status: 101, webSocket: pair[0] })
  }
}

function reply(value: unknown, status = 200) {
  return Response.json(value, { status, headers: { 'Cache-Control': 'no-store' } })
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url)
    if (!await authorize(request, env)) return reply({ error: 'Internal access required.' }, 403)
    if (request.method !== 'GET') return reply({ error: 'Read-only PAPER API.' }, 405)
    try {
      if (url.pathname === '/api/stream') {
        const local = env.LOCAL_DEV === 'true' && ['localhost', '127.0.0.1'].includes(url.hostname)
        const origin = request.headers.get('Origin')
        if (origin !== (local ? 'http://127.0.0.1:5173' : env.APP_ORIGIN)) return reply({ error: 'Forbidden origin.' }, 403)
        return env.STREAM.getByName('eurusd').fetch(request)
      }
      if (url.pathname === '/api/dashboard') {
        const interval = url.searchParams.get('interval') ?? '5m'
        if (!Object.hasOwn(WINDOWS, interval)) return reply({ error: 'Unsupported timeframe.' }, 400)
        const db = env.DB
        const [prices, sessions, summary] = await db.batch<Candle | { samples: number }>([
          db.prepare('SELECT * FROM candles ORDER BY time DESC LIMIT 1200'),
          db.prepare(`SELECT s.*, o.observed_at, o.observed_close, o.directional_r
            FROM sessions s LEFT JOIN observations o USING(slot) ORDER BY s.slot DESC LIMIT 40`),
          db.prepare('SELECT COUNT(*) AS samples FROM observations'),
        ])
        const bars = (prices.results as Candle[]).reverse()
        const asOf = bars.length ? bars.at(-1)!.time + STEP : null
        return reply({ mode: 'PAPER', source: SOURCE, rules: RULES, asOf,
          candles: aggregate(bars, WINDOWS[interval as Window]).slice(-300),
          stale: !asOf || Date.now() / 1000 - asOf > 2 * STEP,
          sessions: sessions.results, evaluationSamples: (summary.results[0] as { samples: number } | undefined)?.samples ?? 0 })
      }
      return reply({ error: 'Route unavailable.' }, 404)
    } catch {
      return reply({ error: 'Pilot data unavailable.' }, 503)
    }
  },

  async scheduled(controller, env) {
    await env.STREAM.getByName('eurusd').run(Math.floor(controller.scheduledTime / 1000 / STEP) * STEP)
  },
} satisfies ExportedHandler<Env>
