"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { getDashboardState } from "@/lib/api/dashboard";
import { atlasFetch } from "@/lib/api/client";
import { apiPath } from "@/lib/api/config";
import { AtlasApiError } from "@/lib/api/client";
import type { DashboardViewModel } from "@/lib/api/types";
import { PositionsPanel } from "@/features/trades/positions-panel";
import { RiskPanel } from "@/features/risk/risk-panel";
import { ActivityPanel } from "@/features/activity/activity-panel";
import { BrokerRoutingPanel } from "@/features/execution/broker-routing-panel";
import { AtlasHeaderBrand } from "@/components/brand/atlas-header-brand";
import { MarketIndicatorsPanel } from "@/features/market/market-indicators-panel";

type BinanceMarketView = { symbol: string; price: number; interval: string; technical?: { trend?: string; momentum?: string; macd_signal?: string; volume_state?: string; indicators?: { ema_20?: number | null; ema_50?: number | null; rsi_14?: number | null; atr_14?: number | null; macd?: { macd?: number | null; signal?: number | null; histogram?: number | null } | null }; levels?: { support?: number | null; resistance?: number | null } | null }; structure?: { structure?: string }; smc?: { bias?: string; break_of_structure?: string | null; liquidity_sweeps?: unknown[]; fair_value_gaps?: unknown[]; setup_status?: string; evidence?: string[] }; higher_timeframe_bias?: string; higher_timeframe_alignment?: boolean; setup_status?: string; as_of: string; execution: "disabled" };
import styles from "./shield.module.css";

import { commandCenterUrl as site } from "@/lib/navigation";
const views = [
  ["#overview", "Paper portfolio", "المحفظة الورقية"],
  ["#market", "Market data", "بيانات السوق"],
  ["#trader", "Paper trader", "التداول الورقي"],
  ["#training", "Council training", "تدريب المجلس"],
  ["#workspace", "Saved workspace", "مساحة العمل المحفوظة"],
  ["#connections", "Connections", "مركز الربط"],
  ["titan/", "TITAN Council", "مجلس تايتن"],
  ["owner-paper.html", "Owner paper review", "مراجعة المالك الورقية"],
  ["discover/", "Discover", "اكتشف"],
] as const;

export default function DashboardPage() {
  const [language, setLanguage] = useState<"ar" | "en">("ar");
  const [data, setData] = useState<DashboardViewModel | null>(null);
  const [status, setStatus] = useState<"loading" | "signedOut" | "error" | "ready">("loading");
  const [attempt, setAttempt] = useState(0);
  const [binance, setBinance] = useState<BinanceMarketView | null>(null);
  const [binanceStatus, setBinanceStatus] = useState<"loading" | "ready" | "unavailable">("loading");
  const [demoBridge, setDemoBridge] = useState("checking");
  const ar = language === "ar";

  useEffect(() => {
    try { if (localStorage.getItem("atlas-dashboard-language") === "en") setLanguage("en"); } catch {}
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    getDashboardState(controller.signal).then(result => {
      if (!controller.signal.aborted) { setData(result); setStatus("ready"); }
    }).catch(error => {
      if (!controller.signal.aborted) setStatus(error instanceof AtlasApiError && error.status === 401 ? "signedOut" : "error");
    });
    return () => controller.abort();
  }, [attempt]);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      atlasFetch<BinanceMarketView>(apiPath("/dashboard/binance-scalping?symbol=BTCUSDT&interval=1m&limit=180"), { cache: "no-store", signal: controller.signal }),
      atlasFetch<{ status: string; order_execution: string }>(apiPath("/dashboard/binance-status"), { cache: "no-store", signal: controller.signal }),
      atlasFetch<{ bridge: string; order_execution: string }>(apiPath("/dashboard/binance-demo-status"), { cache: "no-store", signal: controller.signal }),
    ]).then(([market, , demo]) => { if (!controller.signal.aborted) { setBinance(market); setBinanceStatus("ready"); setDemoBridge(demo.bridge); } })
      .catch(() => { if (!controller.signal.aborted) { setBinanceStatus("unavailable"); setDemoBridge("unavailable"); } });
    const refresh = window.setInterval(() => {
      atlasFetch<BinanceMarketView>(apiPath("/dashboard/binance-scalping?symbol=BTCUSDT&interval=1m&limit=180"), { cache: "no-store", signal: controller.signal })
        .then(market => { if (!controller.signal.aborted) { setBinance(market); setBinanceStatus("ready"); } })
        .catch(() => { if (!controller.signal.aborted) setBinanceStatus("unavailable"); });
    }, 20000);
    return () => { window.clearInterval(refresh); controller.abort(); };
  }, []);

  function switchLanguage() {
    const next = ar ? "en" : "ar";
    setLanguage(next);
    try { localStorage.setItem("atlas-dashboard-language", next); } catch {}
  }

  return <main className={styles.center} lang={language} dir={ar ? "rtl" : "ltr"}>
    <header className={styles.bar}>
      <AtlasHeaderBrand />
      <span className={styles.mode} aria-label="Paper environment; live execution disabled">PAPER MODE <i /> LIVE EXECUTION OFF</span>
      <button onClick={switchLanguage} lang={ar ? "en" : "ar"}>{ar ? "English" : "العربية"}</button>
    </header>
    <section className={styles.hero}>
      <Image src="/atlas-jaguar-shield.svg" width={512} height={512} alt="ATLAS Jaguar Shield" priority />
      <div>
        <p className={styles.eyebrow}>MARKET INTELLIGENCE / COUNCIL WORKSPACE</p>
        <h1>{ar ? "مركز قيادة أطلس" : "Jaguar Shield Command Center"}</h1>
        <p>{ar ? "راجع المحفظة الورقية، وحلّل الأسواق، واختبر قرارات المجلس." : "Review your paper portfolio, inspect markets, and test Council decisions."}</p>
        <a className={styles.primary} href={site + "#overview"}>{ar ? "افتح المحفظة الورقية" : "Open paper portfolio"}</a>
      </div>
    </section>
    <nav className={styles.views} aria-label={ar ? "مساحة العمل" : "Workspace"}>
      {views.map(([hash, en, arabic]) => <a key={hash} href={site + hash}>{ar ? arabic : en}</a>)}
    </nav>
    <section className={styles.trustbar} aria-label={ar ? "ضوابط المنصة" : "Platform safeguards"}>
      <span><i className={styles.trustBlue} /> {ar ? "تسجيل دخول خاص" : "Private sign-in"}</span>
      <span><i className={styles.trustGreen} /> {ar ? "بيانات السوق للقراءة فقط" : "Read-only market data"}</span>
      <span><i className={styles.trustAmber} /> {ar ? "التنفيذ المباشر معطّل" : "Live execution disabled"}</span>
    </section>
    <section className={styles.account} aria-labelledby="live-status-title">
      <header>
        <h2 id="live-status-title">{ar ? "حالة التداول المباشر" : "Live trading status"}</h2>
        <span>{ar ? "مراقبة فقط" : "MONITORING ONLY"}</span>
      </header>
      <div className={styles.statusGrid}>
        <div>
          <strong>{ar ? "حالة التنفيذ" : "Execution status"}</strong>
          <span className={styles.locked}>{ar ? "مقفل — المراقبة فقط" : "Execution locked — monitoring only"}</span>
        </div>
        <div>
          <strong>{ar ? "بيانات السوق" : "Market data"}</strong>
          <span>{binanceStatus === "ready" ? (ar ? "متاح" : "Available") : (ar ? "غير متاح / قيد الفحص" : "Unavailable / checking")}</span>
        </div>
        <div>
          <strong>{ar ? "جسر الحساب التجريبي" : "Demo bridge"}</strong>
          <span>{demoBridge}</span>
        </div>
      </div>
      <small>{ar ? "هذه اللوحة تعرض الحالة فقط. لا يوجد اتصال هنا لإرسال أوامر حقيقية إلى وسيط." : "Status visibility only. This panel does not place orders or send real orders to a broker."}</small>
    </section>
    <section className={styles.account} aria-labelledby="signals-title">
      <header>
        <h2 id="signals-title">{ar ? "إشارات الشراء / البيع (محاكاة)" : "Buy / Sell signals (simulation)"}</h2>
        <span>{ar ? "تعليمي" : "SIMULATED"}</span>
      </header>
      <p className={styles.signalNotice}>{ar ? "إشارات المحاكاة فقط — لا يتم إرسال أي أوامر." : "Simulated signals only — no orders are placed."}</p>
      <div className={styles.signalGrid}>
        <div>
          <strong className={styles.buySignal}>{ar ? "شراء" : "BUY"}</strong>
          <span>{ar ? "بانتظار إشارة موثّقة" : "Awaiting verified signal"}</span>
        </div>
        <div>
          <strong className={styles.sellSignal}>{ar ? "بيع" : "SELL"}</strong>
          <span>{ar ? "بانتظار إشارة موثّقة" : "Awaiting verified signal"}</span>
        </div>
        <div>
          <strong>{ar ? "انتظار" : "HOLD"}</strong>
          <span>{ar ? "لا توجد إشارة مؤكدة حالياً" : "No confirmed signal currently"}</span>
        </div>
      </div>
      <small>{ar ? "لن تظهر إشارة اتجاهية إلا بعد التحقق من مصدر البيانات وقواعد الإشارة. هذه ليست توصية استثمارية." : "Directional signals require verified data and signal rules. This is not investment advice."}</small>
    </section>
    <BrokerRoutingPanel language={language} />
    <MarketIndicatorsPanel market={binance} language={language} status={binanceStatus} />
    <section className={styles.account} aria-labelledby="account-title">
      <header><h2 id="account-title">{ar ? "حالة الحساب" : "Account status"}</h2><a href="/connect">{ar ? "إدارة الاتصال" : "Manage connection"}</a></header>
      <div role="status">
        {status === "loading" && (ar ? "جارٍ تحميل الحساب…" : "Loading account…")}
        {status === "signedOut" && <a href="/login?returnTo=/dashboard">{ar ? "سجّل الدخول لعرض حسابك" : "Sign in to view your account"}</a>}
        {status === "error" && <>{ar ? "تعذّر تحميل بيانات الحساب. " : "Account data is unavailable. "}<button onClick={() => { setStatus("loading"); setAttempt(n => n + 1); }}>{ar ? "إعادة المحاولة" : "Retry"}</button></>}
        {status === "ready" && (data?.connection === "connected" ? (ar ? "الحساب متصل" : "Account connected") : (ar ? "الحساب غير متصل" : "Account disconnected"))}
      </div>
    </section>
    {data?.connection === "connected" && <div className={styles.panels}>
      <PositionsPanel positions={data.positions} available language={language} />
      <RiskPanel risk={data.risk} language={language} />
      <ActivityPanel events={data.activity} language={language} />
    </div>}
  </main>;
}
