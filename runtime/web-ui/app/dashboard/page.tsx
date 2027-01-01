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
import { AtlasHeaderBrand } from "@/components/brand/atlas-header-brand";

type BinanceMarketView = { symbol: string; price: number; as_of: string; execution: "disabled" };
import styles from "./shield.module.css";

import { commandCenterUrl as site } from "@/lib/navigation";
const views = [
  ["#overview", "Paper portfolio", "المحفظة الورقية"],
  ["#market", "Market data", "بيانات السوق"],
  ["#trader", "Paper trader", "التداول الورقي"],
  ["#council", "Council review", "مراجعة المجلس"],
  ["#training", "Council training", "تدريب المجلس"],
  ["#workspace", "Saved workspace", "مساحة العمل المحفوظة"],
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
        <p className={styles.eyebrow}>ATLAS INTELLIGENCE / COUNCIL WORKSPACE</p>
        <h1>{ar ? "مركز قيادة أطلس" : "Jaguar Shield Command Center"}</h1>
        <p>{ar ? "مساحة موحّدة لمراقبة بيانات السوق، ومراجعة المجلس، وسجلات المحاكاة ضمن ضوابط واضحة." : "A unified workspace for market-data monitoring, Council review, and transparent simulation records."}</p>
        <a className={styles.primary} href="#council">{ar ? "افتح مساحة المجلس" : "Open Council workspace"}</a>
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
    <section className={styles.account} aria-labelledby="execution-status-title">
      <header>
        <div>
          <p className={styles.sectionEyebrow}>{ar ? "الحالة والضوابط" : "STATUS & SAFEGUARDS"}</p>
          <h2 id="execution-status-title">{ar ? "حماية المنصة" : "Platform safeguards"}</h2>
        </div>
        <span className={styles.readOnly}>{ar ? "قراءة فقط" : "READ ONLY"}</span>
      </header>
      <div className={styles.statusGrid}>
        <div>
          <strong>{ar ? "صلاحية التنفيذ" : "Execution permission"}</strong>
          <span className={styles.locked}>{ar ? "معطّلة" : "Disabled"}</span>
        </div>
        <div>
          <strong>{ar ? "بيانات السوق" : "Market data"}</strong>
          <span>{binanceStatus === "ready" ? (ar ? "متاحة للعرض" : "Available for display") : (ar ? "غير متاحة / قيد الفحص" : "Unavailable / checking")}</span>
        </div>
        <div>
          <strong>{ar ? "حالة المحاكاة" : "Simulation bridge"}</strong>
          <span>{demoBridge}</span>
        </div>
      </div>
      <small>{ar ? "تظل جميع إجراءات الوسيط والتنفيذ الحقيقي غير متاحة من هذه الواجهة." : "Broker actions and real-order execution are unavailable from this interface."}</small>
    </section>

    <section className={styles.account + " " + styles.council} id="council" aria-labelledby="council-overview-title">
      <header>
        <div>
          <p className={styles.sectionEyebrow}>ATLAS COUNCIL / REVIEW WORKSPACE</p>
          <h2 id="council-overview-title">{ar ? "مراجعة المجلس" : "Council Review"}</h2>
        </div>
        <span className={styles.paperTag}>{ar ? "المراجعة الورقية فقط" : "Paper review only"}</span>
      </header>
      <p className={styles.councilIntro}>{ar ? "مراحل عرض توضيحية لمراجعة الأدلة والضوابط. هذه اللوحة لا تصدر أوامر ولا تفعّل أي إجراء لدى وسيط." : "A read-only overview of evidence and safeguards. This workspace does not issue orders or trigger broker actions."}</p>
      <div className={styles.councilGrid}>
        <article>
          <span className={styles.step}>01</span>
          <div>
            <strong>{ar ? "الأدلة والتحقق" : "Evidence & validation"}</strong>
            <p>{ar ? "عرض مصدر البيانات ووقت آخر تحديث." : "Display data provenance and the latest observation time."}</p>
          </div>
          <small>{ar ? "مراجعة" : "REVIEW"}</small>
        </article>
        <article>
          <span className={styles.step}>02</span>
          <div>
            <strong>{ar ? "مراجعة المخاطر" : "Risk review"}</strong>
            <p>{ar ? "إظهار حدود السلامة وجودة البيانات فقط." : "Surface safety boundaries and data-quality status only."}</p>
          </div>
          <small>{ar ? "مراقبة" : "MONITOR"}</small>
        </article>
        <article>
          <span className={styles.step}>03</span>
          <div>
            <strong>{ar ? "القرار في المحاكاة فقط" : "Simulation record only"}</strong>
            <p>{ar ? "أي نتيجة تبقى ضمن سجل المحاكاة." : "Any outcome remains within the simulation journal."}</p>
          </div>
          <small>{ar ? "محاكاة" : "PAPER"}</small>
        </article>
      </div>
    </section>

    <section className={styles.account + " " + styles.market} aria-labelledby="market-snapshot-title">
      <header>
        <div>
          <p className={styles.sectionEyebrow}>{ar ? "بيانات عامة" : "PUBLIC DATA"}</p>
          <h2 id="market-snapshot-title">{ar ? "ملخص السوق الفوري" : "Spot market snapshot"}</h2>
        </div>
        <span className={styles.readOnly}>{ar ? "قراءة فقط" : "READ ONLY"}</span>
      </header>
      {binanceStatus === "loading" && <p role="status">{ar ? "جارٍ تحميل بيانات السوق…" : "Loading market data…"}</p>}
      {binanceStatus === "unavailable" && <p role="status">{ar ? "بيانات السوق غير متاحة حالياً." : "Market data is currently unavailable."}</p>}
      {binanceStatus === "ready" && binance && <div className={styles.marketSnapshot}>
        <div><span>{ar ? "الأداة" : "Instrument"}</span><strong>{binance.symbol}</strong></div>
        <div><span>{ar ? "آخر سعر وارد" : "Last reported price"}</span><strong>{Number.isFinite(Number(binance.price)) ? Number(binance.price).toLocaleString(undefined, { maximumFractionDigits: 8 }) : "—"}</strong></div>
        <div><span>{ar ? "وقت الملاحظة" : "Observation time"}</span><strong>{binance.as_of && Number.isFinite(Date.parse(binance.as_of)) ? new Date(binance.as_of).toLocaleString() : "—"}</strong></div>
      </div>}
      <small>{ar ? "معلومات وصفية من موجز البيانات فقط؛ لا تتضمن توصيات أو تعليمات تنفيذ." : "Descriptive feed information only; no recommendations or execution instructions are provided."}</small>
    </section>

    <section className={styles.account} aria-labelledby="account-title">
      <header><h2 id="account-title">{ar ? "الوصول إلى الحساب" : "Account access"}</h2><span className={styles.readOnly}>{ar ? "مساحة خاصة" : "PRIVATE WORKSPACE"}</span></header>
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
