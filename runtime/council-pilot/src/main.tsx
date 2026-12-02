import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider, useQuery, useQueryClient } from '@tanstack/react-query'
import { CandlestickSeries, ColorType, createChart, type UTCTimestamp } from 'lightweight-charts'
import { WINDOWS, type Candle, type Window } from '../worker/domain'
import './styles.css'

type Session = { slot: number; status: string; decision: string; reason: string | null; reports: string | null; evidence: string | null; directional_r: number | null }
type Dashboard = { mode: 'PAPER'; source: string; rules: string; asOf: number | null; stale: boolean; candles: Candle[]; sessions: Session[]; evaluationSamples: number }
const times = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', dateStyle: 'medium', timeStyle: 'short' })
const date = (stamp: number) => times.format(stamp * 1000) + ' UTC'
const seats = [
  { id: 'chair', label: 'Chair', detail: 'Consensus' },
  { id: 'technical', label: 'Market Structure', detail: 'Closed candles' },
  { id: 'macro', label: 'Macro / News', detail: 'USD headlines' },
  { id: 'risk', label: 'Risk Manager', detail: 'Deterministic veto' },
  { id: 'evaluator', label: 'Evaluator', detail: '15-minute observation' },
] as const

async function fetchDashboard(interval: Window, signal: AbortSignal): Promise<Dashboard> {
  const response = await fetch('/api/dashboard?interval=' + interval, { signal })
  if (response.status === 403) throw new Error('Sign in through Cloudflare Access to open this dashboard.')
  if (!response.ok || !response.headers.get('Content-Type')?.includes('application/json')) {
    throw new Error('The dashboard API is unavailable.')
  }
  return response.json()
}

function useMarketStream(enabled: boolean) {
  const query = useQueryClient()
  const [connected, setConnected] = useState(false)
  useEffect(() => {
    if (!enabled) return
    let active = true
    let retry: ReturnType<typeof setTimeout> | undefined
    let socket: WebSocket | undefined
    let wait = 1000
    const connect = () => {
      socket = new WebSocket((location.protocol === 'https:' ? 'wss:' : 'ws:') + '//' + location.host + '/api/stream')
      socket.onopen = () => {
        if (!active) return
        setConnected(true)
        wait = 1000
        void query.invalidateQueries({ queryKey: ['dashboard'] })
      }
      socket.onmessage = event => {
        if (active && event.data === 'refresh') void query.invalidateQueries({ queryKey: ['dashboard'] })
      }
      socket.onclose = () => {
        if (!active) return
        setConnected(false)
        retry = setTimeout(connect, wait)
        wait = Math.min(wait * 2, 30_000)
      }
    }
    connect()
    return () => { active = false; clearTimeout(retry); socket?.close(); setConnected(false) }
  }, [enabled, query])
  return connected
}

function Chart({ candles }: { candles: Candle[] }) {
  const container = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!container.current || !candles.length) return
    const chart = createChart(container.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: '#171717' }, textColor: '#b9b4ac', attributionLogo: true },
      grid: { vertLines: { color: '#242424' }, horzLines: { color: '#242424' } },
      timeScale: { timeVisible: true, borderColor: '#323232' },
      rightPriceScale: { borderColor: '#323232' },
    })
    const series = chart.addSeries(CandlestickSeries, {
      upColor: '#67c69f', downColor: '#f79061', borderVisible: false, wickUpColor: '#67c69f', wickDownColor: '#f79061',
      priceFormat: { type: 'price', precision: 5, minMove: 0.00001 },
    })
    series.setData(candles.map(candle => ({ ...candle, time: candle.time as UTCTimestamp })))
    chart.timeScale().fitContent()
    return () => chart.remove()
  }, [candles])
  return <div ref={container} className="chart" aria-label="EUR/USD candlestick chart">
    {!candles.length && <div className="chart-empty">No source candles available</div>}
  </div>
}

function describe(row: Session | undefined, seatId: typeof seats[number]['id']) {
  if (!row || row.status !== 'RECORDED') return 'Awaiting session'
  if (seatId === 'chair') return row.decision.replaceAll('_', ' ')
  if (seatId === 'evaluator') {
    if (row.directional_r !== null) return String(row.directional_r) + ' R observed'
    return row.decision === 'NO_TRADE' ? 'No directional observation' : 'Awaiting horizon candle'
  }
  try {
    const reports = JSON.parse(row.reports ?? '{}')
    const report = reports[seatId]
    if (seatId === 'risk') return report ? (report.ok ? 'Passed' : 'Veto') : 'Unavailable'
    return report?.stance?.replaceAll('_', ' ') ?? 'Unavailable'
  } catch { return 'Unavailable' }
}

function AuditDetails({ session }: { session: Session }) {
  if (!session.reports || !session.evidence) return null
  try {
    const reports = JSON.parse(session.reports)
    const evidence = JSON.parse(session.evidence)
    const technical = reports.technical?.rationale
    const macro = reports.macro?.rationale
    const risk = reports.risk?.ok ? 'Passed' : reports.risk?.reason
    return <details className="audit-details">
      <summary>Session evidence</summary>
      <dl>
        <dt>Rules</dt><dd>{evidence.rules}</dd>
        {evidence.capturedAt && <><dt>Source</dt><dd>{evidence.source} · {evidence.capturedAt}</dd></>}
        {Array.isArray(evidence.candles) && <><dt>Closed candles</dt><dd>{evidence.candles.length}</dd></>}
        {technical && <><dt>Market Structure</dt><dd>{technical}</dd></>}
        {macro && <><dt>Macro / News</dt><dd>{macro}</dd></>}
        {risk && <><dt>Risk Manager</dt><dd>{risk}</dd></>}
      </dl>
    </details>
  } catch { return null }
}

function App() {
  const [interval, setInterval] = useState<Window>('5m')
  const state = useQuery({ queryKey: ['dashboard', interval], queryFn: ({ signal }) => fetchDashboard(interval, signal),
    retry: false, refetchInterval: 30_000, staleTime: 15_000 })
  const stream = useMarketStream(state.isSuccess)
  const data = state.data
  const latest = data?.sessions[0]
  const last = data?.candles.at(-1)
  return <div className="shell">
    <header><div className="wordmark"><span className="mark" aria-hidden="true" /> ATLAS</div><span className="paper">PAPER ONLY</span></header>
    <main>
      <div className="intro"><h1>Council dashboard</h1><p>EUR/USD · Internal pilot</p></div>
      {state.isError && <div className="notice" role="alert">{state.error.message} <button onClick={() => void state.refetch()}>Retry</button></div>}
      <div className="layout">
        <section className="panel market" aria-labelledby="market">
          <div className="panel-heading">
            <div><h2 id="market">EUR/USD</h2><p>{last ? String(last.close) + ' · Last chart close' : 'Price unavailable'}</p></div>
            <div className="windows" aria-label="Chart timeframe">
              {(Object.keys(WINDOWS) as Window[]).map(window =>
                <button key={window} onClick={() => setInterval(window)} aria-pressed={interval === window}>{window}</button>)}
            </div>
          </div>
          <Chart candles={data?.candles ?? []} />
          <div className="feed"><span>{data?.source ?? 'Alpha Vantage FX_INTRADAY'}</span>
            <span>{data?.asOf ? date(data.asOf) : 'No data timestamp'}{data?.asOf && data.stale ? ' · Stale' : ''}</span>
            <span>{stream ? 'Update stream connected' : 'Periodic refresh'}</span>
          </div>
        </section>
        <section className="panel seats" aria-labelledby="seats">
          <div className="panel-heading"><div><h2 id="seats">Council seats</h2><p>{latest ? date(latest.slot) : 'No sessions recorded'}</p></div></div>
          {seats.map(seat => <div className="seat" key={seat.id}><div><strong>{seat.label}</strong><small>{seat.detail}</small></div>
            <span>{describe(latest, seat.id)}</span></div>)}
        </section>
      </div>
      <section className="panel history" aria-labelledby="audit">
        <div className="panel-heading"><div><h2 id="audit">Decision audit</h2><p>{data ? data.evaluationSamples + ' evaluated directional decisions' : 'Evaluation sample unavailable'}</p></div></div>
        {!data?.sessions.length ? <p className="history-empty">{state.isPending ? 'Loading sessions…' : 'No session records available.'}</p> :
          <div className="table-wrap"><table>
            <thead><tr><th scope="col">Session</th><th scope="col">Decision</th><th scope="col">Reason</th><th scope="col">Observation</th></tr></thead>
            <tbody>{data.sessions.map(row => <tr key={row.slot}>
              <td>{date(row.slot)}</td><td>{row.status === 'PROCESSING' ? 'Processing' : row.decision.replaceAll('_', ' ')}</td>
              <td>{row.reason ?? 'Pending record'}<AuditDetails session={row} /></td><td>{describe(row, 'evaluator')}</td>
            </tr>)}</tbody>
          </table></div>}
      </section>
    </main>
  </div>
}

createRoot(document.getElementById('root')!).render(<QueryClientProvider client={new QueryClient()}><App /></QueryClientProvider>)
