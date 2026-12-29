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
import { BrokerAccountProfiles } from "@/features/execution/broker-account-profiles";
import { AtlasWordmark } from "@/components/brand/atlas-wordmark";

type BinanceMarketView = { symbol: string; price: number; interval: string; technical?: { trend?: string }; structure?: { structure?: string }; smc?: { bias?: string; break_of_structure?: string | null; setup_status?: string; evidence?: string[] }; higher_timeframe_bias?: string; higher_timeframe_alignment?: boolean; setup_status?: string; as_of: string; execution: "disabled" };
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
      <AtlasWordmark />
      <strong lang="en">ATLAS INTELLIGENCE</strong>
      <span className={styles.mode} aria-label="Live trading is not connected; execution locked">TRADING LIVE <i /> NOT CONNECTED</span>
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
    <BrokerRoutingPanel language={language} />
    <BrokerAccountProfiles language={language} />
    <section className={styles.account} aria-labelledby="binance-title">
      <header><h2 id="binance-title">{ar ? "تحليل Binance الفوري" : "Binance Spot Market Analysis"}</h2><span>{ar ? "قراءة فقط" : "READ ONLY"}</span></header>
      <div role="status">
        {binanceStatus === "loading" && (ar ? "جارٍ تحميل بيانات Binance…" : "Loading Binance market data…")}
        {binanceStatus === "unavailable" && (ar ? "بيانات Binance غير متاحة حالياً." : "Binance market data is currently unavailable.")}
        {binanceStatus === "ready" && binance && <div>
          <strong>{binance.symbol}</strong> · {Number(binance.price).toLocaleString(undefined, { maximumFractionDigits: 8 })}
          <p>{ar ? "الاتجاه" : "Trend"}: {binance.technical?.trend ?? "—"} · SMC: {binance.smc?.bias ?? "—"} · {ar ? "الهيكل" : "Structure"}: {binance.structure?.structure ?? "—"}</p>
          <p>{ar ? "حالة الإعداد" : "Setup"}: {binance.setup_status ?? "—"} · HTF: {binance.higher_timeframe_bias ?? "—"} · BOS: {binance.smc?.break_of_structure ?? "—"}</p>
          <small>{ar ? "تحديث كل 20 ثانية · بيانات عامة · تنفيذ الأوامر معطّل." : "Refreshes every 20 seconds · Public market data · Order execution disabled."}</small>
          <small>{ar ? "جسر حساب Binance التجريبي" : "Binance Demo account bridge"}: {demoBridge}</small>
        </div>}
      </div>
    </section>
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
