export const STEP = 300
export const HORIZON = 3 * STEP
export const RULES = 'paper-pilot-v1'
export const SOURCE = 'Alpha Vantage FX_INTRADAY'
export const WINDOWS = { '5m': STEP, '15m': 900, '30m': 1800, '1h': 3600 } as const
export type Window = keyof typeof WINDOWS
export type Candle = { time: number; open: number; high: number; low: number; close: number }
export type Direction = 'LONG' | 'SHORT' | 'NO_TRADE'
export type Report = { stance: Direction; rationale: string }
export type Config = { enabled: boolean; capitalUsd: number; riskUsd: number; maxDrawdownR: number }
export type News = { title: string; source: string; url: string; publishedAt: string }

export function record(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : null
}

function positive(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value) && value > 0
}

export function parseConfig(value: unknown): Config | null {
  const row = record(value)
  if (!row || typeof row.enabled !== 'boolean' || !positive(row.capitalUsd) ||
      !positive(row.riskUsd) || row.riskUsd > row.capitalUsd || !positive(row.maxDrawdownR)) return null
  return { enabled: row.enabled, capitalUsd: row.capitalUsd, riskUsd: row.riskUsd, maxDrawdownR: row.maxDrawdownR }
}

export function validCandle(bar: Candle): boolean {
  return Number.isSafeInteger(bar.time) && bar.time > 0 && bar.time % STEP === 0 &&
    positive(bar.open) && positive(bar.close) && positive(bar.high) && positive(bar.low) &&
    bar.high >= Math.max(bar.open, bar.close) && bar.low <= Math.min(bar.open, bar.close)
}

export function aggregate(bars: Candle[], seconds: number): Candle[] {
  if (seconds === STEP) return bars
  const groups = new Map<number, Candle[]>()
  for (const bar of bars) {
    const start = Math.floor(bar.time / seconds) * seconds
    const group = groups.get(start)
    if (group) group.push(bar)
    else groups.set(start, [bar])
  }
  return [...groups].flatMap(([time, group]) => {
    if (group.length !== seconds / STEP || group.some((bar, i) => bar.time !== time + i * STEP)) return []
    return [{ time, open: group[0].open, close: group.at(-1)!.close,
      high: Math.max(...group.map(bar => bar.high)), low: Math.min(...group.map(bar => bar.low)) }]
  })
}

export function checkEvidence(bars: Candle[], now: number): Candle[] | null {
  const recent = bars.slice(-20)
  const last = recent.at(-1)
  if (recent.length !== 20 || !last || now < last.time + STEP || now - last.time - STEP > 2 * STEP) return null
  return recent.every((bar, i) => validCandle(bar) && (!i || bar.time - recent[i - 1].time === STEP)) ? recent : null
}

export function chair(technical: Report, macro: Report): Direction {
  return technical.stance === macro.stance ? technical.stance : 'NO_TRADE'
}

export function drawdown(outcomes: number[]): number {
  let sum = 0, peak = 0, worst = 0
  for (const outcome of outcomes) {
    if (!Number.isFinite(outcome)) return NaN
    sum += outcome
    peak = Math.max(peak, sum)
    worst = Math.max(worst, peak - sum)
  }
  return worst
}

export function risk(config: Config, bars: Candle[], outcomes: number[], pending: boolean) {
  if (!config.enabled) return { ok: false, reason: 'The session switch is disabled.' } as const
  if (pending) return { ok: false, reason: 'A directional observation is still pending.' } as const
  const observedDrawdown = drawdown(outcomes)
  if (!Number.isFinite(observedDrawdown) || observedDrawdown >= config.maxDrawdownR) {
    return { ok: false, reason: 'The observational drawdown limit was reached or its evidence is invalid.' } as const
  }
  const price = bars.at(-1)?.close ?? NaN
  const distance = Math.max(...bars.map(bar => bar.high - bar.low))
  const units = Math.floor(Math.min(config.riskUsd / distance, config.capitalUsd / price))
  if (!positive(distance) || !Number.isSafeInteger(units) || units < 1) {
    return { ok: false, reason: 'The observed price range or paper sizing inputs are invalid.' } as const
  }
  return { ok: true, units, distance } as const
}

export function evaluate(side: Direction, referenceClose: number, observedClose: number, distance: number) {
  if (side === 'NO_TRADE' || !positive(referenceClose) || !positive(observedClose) || !positive(distance)) return null
  const value = (observedClose - referenceClose) / distance * (side === 'LONG' ? 1 : -1)
  return Number.isFinite(value) ? value : null
}
