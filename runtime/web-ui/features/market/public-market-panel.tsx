"use client";

import { useEffect, useState } from "react";
import { atlasFetch } from "@/lib/api/client";
import { apiPath } from "@/lib/api/config";
import { TradingChart } from "@/features/chart/trading-chart";
import type { Candle } from "@/lib/api/types";
import styles from "./public-market-panel.module.css";

type Language = "ar" | "en";
type SymbolCode = "BTCUSDT" | "ETHUSDT" | "BNBUSDT" | "SOLUSDT" | "XRPUSDT";
type Interval = "1m" | "5m" | "15m" | "1h" | "4h" | "1d";
type PublicMarket = {
  provider: string;
  data_scope: "PUBLIC_MARKET_REFERENCE_ONLY";
  symbol: SymbolCode;
  interval: Interval;
  quote: {
    last_price: number;
    price_change_percent_24h: number;
    high_price_24h: number;
    low_price_24h: number;
    base_volume_24h: number;
    quote_volume_24h: number;
    open_time: number;
    close_time: number;
  };
  candles: Candle[];
  candles_count: number;
  as_of: string;
  account_access: "NOT_AVAILABLE";
  order_execution: "DISABLED";
  disclaimer: string;
};

const symbols: SymbolCode[] = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"];
const intervals: Interval[] = ["1m", "5m", "15m", "1h", "4h", "1d"];
const money = (value: number | undefined) =>
  typeof value === "number" && Number.isFinite(value)
    ? value.toLocaleString("en-US", { maximumFractionDigits: value >= 1000 ? 2 : 6 })
    : "—";

export function PublicMarketPanel({ language = "en" }: { language?: Language }) {
  const ar = language === "ar";
  const [symbol, setSymbol] = useState<SymbolCode>("BTCUSDT");
  const [interval, setInterval] = useState<Interval>("15m");
  const [market, setMarket] = useState<PublicMarket | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "unavailable">("loading");
  const [lastUpdated, setLastUpdated] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const refresh = () => {
      setState(current => current === "ready" ? current : "loading");
      const query = new URLSearchParams({ symbol, interval, limit: "120" });
      atlasFetch<PublicMarket>(apiPath(`/dashboard/binance-futures-public?${query.toString()}`), {
        cache: "no-store",
        signal: controller.signal,
      }).then(value => {
        if (!active || controller.signal.aborted) return;
        setMarket(value);
        setLastUpdated(value.as_of);
        setState("ready");
      }).catch(() => {
        if (!active || controller.signal.aborted) return;
        setState("unavailable");
      });
    };
    refresh();
    const timer = window.setInterval(refresh, 30000);
    return () => {
      active = false;
      window.clearInterval(timer);
      controller.abort();
    };
  }, [symbol, interval]);

  const metrics = market ? [
    [ar ? "السعر المرجعي" : "Reference price", money(market.quote.last_price)],
    [ar ? "التغير خلال 24 ساعة" : "24h change", `${market.quote.price_change_percent_24h.toFixed(2)}%`],
    [ar ? "أعلى سعر 24 ساعة" : "24h high", money(market.quote.high_price_24h)],
    [ar ? "أدنى سعر 24 ساعة" : "24h low", money(market.quote.low_price_24h)],
    [ar ? "حجم التداول الأساسي" : "Base volume", money(market.quote.base_volume_24h)],
    [ar ? "حجم التداول المقابل" : "Quote volume", money(market.quote.quote_volume_24h)],
  ] : [];

  return (
    <section className={styles.panel} id="market" aria-labelledby="atlas-public-market-title" dir={ar ? "rtl" : "ltr"}>
      <header className={styles.header}>
        <div>
          <span className={styles.eyebrow}>ATLAS INTELLIGENT · PUBLIC MARKET DATA</span>
          <h2 id="atlas-public-market-title">{ar ? "أسواق العقود الآجلة — بيانات عامة" : "Futures market reference"}</h2>
          <p>{ar ? "أسعار ومخططات عامة من Binance، دون ربط حساب أو تنفيذ أوامر." : "Public Binance prices and candles. No account connection or order execution."}</p>
        </div>
        <span className={styles.status}>{ar ? "قراءة فقط" : "READ ONLY"}</span>
      </header>
      <div className={styles.toolbar}>
        <label>
          <span>{ar ? "الأصل" : "Symbol"}</span>
          <select aria-label={ar ? "الأصل" : "Symbol"} value={symbol} onChange={event => setSymbol(event.target.value as SymbolCode)}>
            {symbols.map(item => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
        <label>
          <span>{ar ? "الإطار الزمني" : "Interval"}</span>
          <select aria-label={ar ? "الإطار الزمني" : "Interval"} value={interval} onChange={event => setInterval(event.target.value as Interval)}>
            {intervals.map(item => <option key={item} value={item}>{item}</option>)}
          </select>
        </label>
      </div>
      {state === "loading" && <p className={styles.message} role="status">{ar ? "جارٍ تحميل بيانات السوق…" : "Loading public market data…"}</p>}
      {state === "unavailable" && <p className={styles.message} role="status">{ar ? "بيانات Binance العامة غير متاحة حالياً. أعد المحاولة لاحقاً." : "Public Binance data is temporarily unavailable. Please retry later."}</p>}
      {state === "ready" && market && (
        <>
          <div className={styles.metrics}>
            {metrics.map(([label, value]) => <div className={styles.metric} key={label}><span>{label}</span><strong>{value}</strong></div>)}
          </div>
          <div className={styles.chart}>
            <TradingChart candles={market.candles} />
          </div>
          <div className={styles.footer}>
            <span>{market.provider}</span>
            <span>{market.candles_count} {ar ? "شمعة" : "candles"}</span>
            {lastUpdated && <time dateTime={lastUpdated}>{ar ? "آخر تحديث" : "Updated"}: {new Date(lastUpdated).toLocaleTimeString()}</time>}
          </div>
        </>
      )}
      <p className={styles.disclaimer}>{ar ? "المعلومات للعرض والتعلّم فقط؛ لا تتضمن توصية أو توصيفاً لاتجاه السوق. التنفيذ معطّل." : "Reference data for display and learning only; no directional recommendation. Execution is disabled."}</p>
    </section>
  );
}
