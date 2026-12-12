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
import { AtlasWordmark } from "@/components/brand/atlas-wordmark";

type BinanceMarketView = { symbol: string; price: number; interval: string; signal?: { decision?: string }; technical?: { trend?: string }; as_of: string; execution: "disabled" };
type BinanceAccountView = { status: "connected" | "not_configured"; environment: string; account_type?: string; order_execution: "disabled"; balances_exposed: false };
type BinanceTickerView = { symbol: string; price: number };
type BinanceDemoStatusView = { bridge: string; credentials_configured: boolean; bridge_token_configured: boolean; demo_order_submission_enabled: boolean; environment: string; atlas_live_trading: boolean };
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
  const [binanceAccount, setBinanceAccount] = useState<BinanceAccountView | null>(null);
  const [binanceAccountStatus, setBinanceAccountStatus] = useState<"loading" | "ready" | "unavailable">("loading");
  const [binancePrices, setBinancePrices] = useState<BinanceTickerView[]>([]);
  const [binancePricesAt, setBinancePricesAt] = useState<string>("");
  const [binanceDemo, setBinanceDemo] = useState<BinanceDemoStatusView | null>(null);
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
    atlasFetch<BinanceMarketView>(apiPath("/dashboard/binance-market?symbol=BTCUSDT&interval=1h&limit=120"), { cache: "no-store", signal: controller.signal })
      .then(market => { if (!controller.signal.aborted) { setBinance(market); setBinanceStatus("ready"); } })
      .catch(() => { if (!controller.signal.aborted) setBinanceStatus("unavailable"); });
    atlasFetch<BinanceAccountView>(apiPath("/dashboard/binance-account-status"), { cache: "no-store", signal: controller.signal })
      .then(account => { if (!controller.signal.aborted) { setBinanceAccount(account); setBinanceAccountStatus("ready"); } })
      .catch(() => { if (!controller.signal.aborted) setBinanceAccountStatus("unavailable"); });
    atlasFetch<BinanceDemoStatusView>(apiPath("/dashboard/binance-demo-status"), { cache: "no-store", signal: controller.signal })
      .then(demo => { if (!controller.signal.aborted) setBinanceDemo(demo); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    const refresh = async () => {
      try {
        const result = await atlasFetch<{ prices: BinanceTickerView[]; as_of: string }>(
          apiPath("/dashboard/binance-tickers"),
          { cache: "no-store", signal: controller.signal },
        );
        if (active) { setBinancePrices(result.prices ?? []); setBinancePricesAt(result.as_of ?? ""); }
      } catch {
        if (active && !controller.signal.aborted) setBinancePrices([]);
      }
    };
    void refresh();
    const timer = window.setInterval(() => { void refresh(); }, 10000);
    return () => { active = false; window.clearInterval(timer); controller.abort(); };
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
      <button onClick={switchLanguage} lang={ar ? "en" : "ar"}>{ar ? "English" : "العربية"}</button>
    </header>
    <section className={styles.hero}>
      <Image src="/atlas-tiger-shield.webp" width={480} height={360} alt="" priority />
      <div>
        <h1>{ar ? "مركز قيادة أطلس" : "Tiger Shield Command Center"}</h1>
        <p>{ar ? "راجع المحفظة الورقية، وحلّل الأسواق، واختبر قرارات المجلس." : "Review your paper portfolio, inspect markets, and test Council decisions."}</p>
        <a className={styles.primary} href={site + "#overview"}>{ar ? "افتح المحفظة الورقية" : "Open paper portfolio"}</a>
      </div>
    </section>
    <nav className={styles.views} aria-label={ar ? "مساحة العمل" : "Workspace"}>
      {views.map(([hash, en, arabic]) => <a key={hash} href={site + hash}>{ar ? arabic : en}</a>)}
    </nav>
    <section className={styles.account} aria-labelledby="binance-title">
      <header><h2 id="binance-title">{ar ? "تحليل Binance الفوري" : "Binance Spot Market Analysis"}</h2><span>{ar ? "قراءة فقط" : "READ ONLY"}</span></header>
      <div role="status">
        {binanceStatus === "loading" && (ar ? "جارٍ تحميل بيانات Binance…" : "Loading Binance market data…")}
        {binanceStatus === "unavailable" && (ar ? "بيانات Binance غير متاحة حالياً." : "Binance market data is currently unavailable.")}
        {binanceStatus === "ready" && binance && <div>
          <strong>{binance.symbol}</strong> · {Number(binance.price).toLocaleString(undefined, { maximumFractionDigits: 8 })}
          <p>{ar ? "الاتجاه" : "Trend"}: {binance.technical?.trend ?? "—"} · {ar ? "الإشارة" : "Signal"}: {binance.signal?.decision ?? "—"}</p>
          <small>{ar ? "بيانات السوق العامة من Binance. تنفيذ الأوامر معطّل." : "Public Binance market data. Order execution is disabled."}</small>
        </div>}
        <p aria-live="polite">
          {binanceAccountStatus === "loading" && (ar ? "جارٍ التحقق من اتصال حساب Binance…" : "Checking Binance account connection…")}
          {binanceAccountStatus === "unavailable" && (ar ? "التحقق من حساب Binance غير متاح." : "Binance account verification is unavailable.")}
          {binanceAccountStatus === "ready" && binanceAccount?.status === "connected" && (ar ? "حساب Binance متصل · " + binanceAccount.environment + " · قراءة فقط" : "Binance account connected · " + binanceAccount.environment + " · read-only client")}
          {binanceAccountStatus === "ready" && binanceAccount?.status === "not_configured" && (ar ? "لم يتم إعداد مفاتيح Binance على الخادم." : "Binance API credentials are not configured on the server.")}
        </p>
        <small>{ar ? "لا يعرض فحص الاتصال الأرصدة. أوامر التجريبي عبر جسر منفصل ومحمي ومقفول افتراضياً." : "Balances are not exposed by the read-only status check. Demo orders use a separate protected bridge and remain disabled by default."}</small>
      </div>
    </section>
    <section className={styles.account} aria-labelledby="binance-prices-title">
      <header><h2 id="binance-prices-title">{ar ? "أسعار Binance المباشرة" : "Live Binance Spot Prices"}</h2><span>{ar ? "تحديث كل 10 ثوانٍ" : "10-second refresh"}</span></header>
      <div className={styles.panels}>
        {binancePrices.map(item => <div className={styles.account} key={item.symbol}>
          <strong>{item.symbol}</strong>
          <p>{Number(item.price).toLocaleString(undefined, { maximumFractionDigits: 8 })}</p>
        </div>)}
        {!binancePrices.length && <p role="status">{ar ? "بيانات الأسعار غير متاحة حالياً." : "Live prices are temporarily unavailable."}</p>}
      </div>
      <small>{ar ? "مصدر البيانات: Binance Spot API العام · آخر تحديث: " : "Source: public Binance Spot API · Last update: "}{binancePricesAt || "—"}</small>
    </section>
    <section className={styles.account} aria-labelledby="binance-demo-title">
      <header><h2 id="binance-demo-title">{ar ? "جسر Binance التجريبي" : "Binance Demo Trading Bridge"}</h2><span>{ar ? "بيئة تجريبية فقط" : "DEMO ENVIRONMENT ONLY"}</span></header>
      <p>{ar ? "حالة الجسر: " : "Bridge status: "}<strong>{binanceDemo?.bridge ?? "checking"}</strong></p>
      <p>{ar ? "بيانات اعتماد التجريبي: " : "Demo credentials: "}<strong>{binanceDemo?.credentials_configured ? (ar ? "موجودة" : "present") : (ar ? "بانتظار الإعداد" : "awaiting setup")}</strong></p>
      <p>{ar ? "إرسال أوامر تجريبية: " : "Demo order submission: "}<strong>{binanceDemo?.demo_order_submission_enabled ? (ar ? "مفعّل بإعداد الخادم" : "server opt-in enabled") : (ar ? "مقفول افتراضياً" : "locked by default")}</strong></p>
      <small>{ar ? "لا يسمح هذا الجسر بالتداول بأموال حقيقية." : "This bridge does not permit real-money trading."}</small>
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
