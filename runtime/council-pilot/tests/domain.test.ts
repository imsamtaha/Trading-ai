import assert from 'node:assert/strict'
import test from 'node:test'
import { aggregate, chair, checkEvidence, drawdown, evaluate, parseConfig, risk, STEP, type Candle } from '../worker/domain'
import { parseCandles } from '../worker/providers'

const start = Date.parse('2026-01-02T00:00:00Z') / 1000
const TEST_ONLY = Array.from({ length: 24 }, (_, i): Candle => ({
  time: start + i * STEP, open: 1, close: 1, high: 1.1, low: 0.9,
}))
const TEST_ONLY_CONFIG = { enabled: true, capitalUsd: 1000, riskUsd: 10, maxDrawdownR: 3 }

test('chart aggregation excludes incomplete intervals and keeps provider OHLC', () => {
  const bars = aggregate(TEST_ONLY.slice(1), 900)
  assert.equal(bars.length, 7)
  assert.deepEqual(bars[0], { ...TEST_ONLY[3] })
})

test('candle gate rejects an unfinished last candle, a stale feed and a gap', () => {
  const now = start + 24 * STEP
  assert.equal(checkEvidence(TEST_ONLY, now)?.length, 20)
  assert.equal(checkEvidence(TEST_ONLY, now - 1), null)
  assert.equal(checkEvidence(TEST_ONLY, now + 3 * STEP), null)
  assert.equal(checkEvidence(TEST_ONLY.filter((_, i) => i !== 18), now), null)
})

test('risk rejects pending decisions, invalid config and a reached drawdown limit', () => {
  assert.equal(parseConfig({ ...TEST_ONLY_CONFIG, riskUsd: '10' }), null)
  assert.equal(risk(TEST_ONLY_CONFIG, TEST_ONLY, [], true).ok, false)
  assert.equal(risk(TEST_ONLY_CONFIG, TEST_ONLY, [1, -2, 1, -2], false).ok, false)
  assert.equal(risk(TEST_ONLY_CONFIG, TEST_ONLY, [], false).ok, true)
  assert.equal(drawdown([-2, 3, -1]), 2)
})

test('chair abstains when the seats disagree and evaluator does not fabricate a fill', () => {
  assert.equal(chair({ stance: 'LONG', rationale: 'a' }, { stance: 'SHORT', rationale: 'b' }), 'NO_TRADE')
  assert.equal(evaluate('SHORT', 10, 9, 2), 0.5)
  assert.equal(evaluate('LONG', 10, 11, 0), null)
})

test('provider parser requires UTC EUR/USD and excludes unfinished candles', () => {
  const row = { '1. open': '1', '2. high': '1.1', '3. low': '0.9', '4. close': '1' }
  const metadata = { '7. Time Zone': 'UTC', '2. From Symbol': 'EUR', '3. To Symbol': 'USD', '5. Interval': '5min' }
  const payload = { 'Meta Data': metadata, 'Time Series FX (5min)': { '2026-01-02 00:00:00': row, '2026-01-02 00:05:00': row } }
  assert.deepEqual(parseCandles(payload, start + STEP), [TEST_ONLY[0]])
  assert.throws(() => parseCandles({ ...payload, 'Meta Data': { ...metadata, '7. Time Zone': 'EST' } }, start + STEP))
  assert.throws(() => parseCandles({ ...payload, 'Time Series FX (5min)': { '2026-02-30 00:00:00': row } }, start))
})
