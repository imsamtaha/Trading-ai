"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { getDashboardState } from "@/lib/api/dashboard";
import { AtlasApiError } from "@/lib/api/client";
import type { DashboardViewModel } from "@/lib/api/types";
import { AtlasHeaderBrand } from "@/components/brand/atlas-header-brand";
import { PublicMarketPanel } from "@/features/market/public-market-panel";
import { ProviderStatusPanel } from "@/features/execution/provider-status-panel";
import { NewsBriefingPanel } from "@/features/market/news-briefing-panel";
import styles from "./shield.module.css";

const views = [
  ["#overview", "Overview", "نظرة عامة"],
  ["#market", "Public markets", "الأسواق العامة"],
  ["#news", "Publisher news", "الأخبار المنشورة"],
  ["#connections", "Data sources", "مصادر البيانات"],
  ["#research", "Council research", "أبحاث المجلس"],
  ["/connect", "Connections", "الاتصالات"],
] as const;

export default function DashboardPage() {
  const [language, setLanguage] = useState<"ar" | "en">("ar");
  const [data, setData] = useState<DashboardViewModel | null>(null);
  const [status, setStatus] = useState<"loading" | "signedOut" | "error" | "ready">("loading");
  const [attempt, setAttempt] = useState(0);
  const ar = language === "ar";

  useEffect(() => {
    try {
      if (localStorage.getItem("atlas-dashboard-language") === "en") setLanguage("en");
    } catch {}
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    getDashboardState(controller.signal)
      .then(result => {
        if (!controller.signal.aborted) {
          setData(result);
          setStatus("ready");
        }
      })
      .catch(error => {
        if (!controller.signal.aborted) {
          setStatus(error instanceof AtlasApiError && error.status === 401 ? "signedOut" : "error");
        }
      });
    return () => controller.abort();
  }, [attempt]);

  function switchLanguage() {
    const next = ar ? "en" : "ar";
    setLanguage(next);
    try { localStorage.setItem("atlas-dashboard-language", next); } catch {}
  }

  return (
    <main className={styles.center} lang={language} dir={ar ? "rtl" : "ltr"}>
      <header className={styles.bar}>
        <AtlasHeaderBrand />
        <span className={styles.mode} aria-label="Paper workspace; all broker execution disabled">
          PAPER WORKSPACE <i /> EXECUTION DISABLED
        </span>
        <button type="button" onClick={switchLanguage} lang={ar ? "en" : "ar"}>
          {ar ? "English" : "العربية"}
        </button>
      </header>

      <section className={styles.hero} id="overview">
        <Image src="/atlas-jaguar-shield.svg" width={512} height={512} alt="ATLAS Jaguar Shield" priority />
        <div>
          <p className={styles.eyebrow}>ATLAS INTELLIGENT / JUST AI</p>
          <h1>{ar ? "مركز معلومات أطلس" : "ATLAS INTELLIGENT"}</h1>
          <p>{ar
            ? "لوحة موحدة للبيانات العامة ومخططات السوق ومراجع المجلس، مع مساحة عمل ورقية وضوابط قراءة فقط."
            : "A unified workspace for public market references, charts, Council research notes, and paper-first workspace controls."}</p>
          <a className={styles.primary} href="#market">{ar ? "استعراض بيانات السوق" : "Explore public market data"}</a>
        </div>
      </section>

      <nav className={styles.views} aria-label={ar ? "مساحة العمل" : "Workspace"}>
        {views.map(([href, en, arabic]) => (
          <a key={href} href={href}>{ar ? arabic : en}</a>
        ))}
      </nav>

      <section className={styles.trustbar} aria-label={ar ? "ضوابط المنصة" : "Platform safeguards"}>
        <span><i className={styles.trustBlue} /> {ar ? "تسجيل دخول خاص" : "Private sign-in"}</span>
        <span><i className={styles.trustGreen} /> {ar ? "بيانات السوق للقراءة فقط" : "Read-only market data"}</span>
        <span><i className={styles.trustAmber} /> {ar ? "تنفيذ الوسيط غير متاح" : "Broker execution unavailable"}</span>
      </section>

      <PublicMarketPanel language={language} />
      <NewsBriefingPanel language={language} />
      <ProviderStatusPanel language={language} />

      <section className={styles.research} id="research">
        <header>
          <div>
            <p className={styles.eyebrow}>ATLAS COUNCIL · RESEARCH WORKSPACE</p>
            <h2>{ar ? "ملاحظات أبحاث المجلس" : "Council research notes"}</h2>
          </div>
          <span className={styles.researchState}>{ar ? "تحليل وصفي فقط" : "OBSERVATIONAL ONLY"}</span>
        </header>
        <div className={styles.researchGrid}>
          <article>
            <strong>{ar ? "مراقبة السوق" : "Market observation"}</strong>
            <p>{ar ? "استعرض الأسعار المرجعية والبيانات التاريخية العامة دون ربط حساب." : "Review public reference prices and historical candles without connecting an account."}</p>
          </article>
          <article>
            <strong>{ar ? "سجل الملاحظات" : "Research notes"}</strong>
            <p>{ar ? "دوّن فرضياتك ومصادرها وحدود البيانات بشكل مستقل عن أي تنفيذ." : "Record hypotheses, evidence, and data limitations separately from any execution system."}</p>
          </article>
          <article>
            <strong>{ar ? "ضوابط النظام" : "System safeguards"}</strong>
            <p>{ar ? "لا توجد بيانات دخول وسيط أو أوامر أو تفعيل تداول في مساحة العمل العامة." : "No broker credentials, order controls, or trading activation are available in the public workspace."}</p>
          </article>
        </div>
      </section>

      <section className={styles.account} aria-labelledby="workspace-access-title">
        <header>
          <h2 id="workspace-access-title">{ar ? "حالة الوصول" : "Workspace access"}</h2>
          <a href="/connect">{ar ? "مصادر البيانات" : "Data sources"}</a>
        </header>
        <div role="status">
          {status === "loading" && (ar ? "جارٍ التحقق من جلسة الدخول…" : "Checking your sign-in session…")}
          {status === "signedOut" && <a href="/login?returnTo=/dashboard">{ar ? "سجّل الدخول لفتح مساحة العمل" : "Sign in to open your workspace"}</a>}
          {status === "error" && (
            <>
              {ar ? "تعذّر التحقق من الجلسة. " : "Could not verify your session. "}
              <button type="button" onClick={() => { setStatus("loading"); setAttempt(n => n + 1); }}>{ar ? "إعادة المحاولة" : "Retry"}</button>
            </>
          )}
          {status === "ready" && (ar ? "تم التحقق من الجلسة الخاصة. مساحة العمل في وضع القراءة فقط." : "Private session verified. Workspace is read-only.")}
        </div>
        {status === "ready" && data?.userEmail && <small>{data.userEmail}</small>}
        <small>{ar ? "بيانات الحساب والوسيط غير مستخدمة أو معروضة." : "Broker account telemetry is not accessed or displayed."}</small>
      </section>
      <footer className={styles.footer}>
        <span>ATLAS INTELLIGENT · justai-atlas.online</span>
        <span>{ar ? "بيانات عامة · قراءة فقط · دون تنفيذ" : "Public data · read only · no execution"}</span>
      </footer>
    </main>
  );
}
