"use client";

import { useEffect, useState } from "react";
import { atlasFetch } from "@/lib/api/client";
import { apiPath } from "@/lib/api/config";
import styles from "./provider-status-panel.module.css";

type Language = "ar" | "en";
type Provider = {
  label: string;
  products: string[];
  public_market_data: { enabled: boolean; credential_free?: boolean; status?: string };
  execution: "DISABLED";
};
type ProviderResponse = {
  brokers: { binance: Provider; fxpro_mt5: Provider };
  selected_mode: "read_only";
  market_data_only: true;
  demo_order_execution_enabled: false;
  live_order_execution_enabled: false;
  live_activation_allowed: false;
  reason: string;
};

export function ProviderStatusPanel({ language = "en" }: { language?: Language }) {
  const ar = language === "ar";
  const [data, setData] = useState<ProviderResponse | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "unavailable">("loading");

  useEffect(() => {
    const controller = new AbortController();
    atlasFetch<ProviderResponse>(apiPath("/dashboard/broker-modes"), {
      cache: "no-store",
      signal: controller.signal,
    }).then(value => {
      if (!controller.signal.aborted) {
        setData(value);
        setState("ready");
      }
    }).catch(() => {
      if (!controller.signal.aborted) setState("unavailable");
    });
    return () => controller.abort();
  }, []);

  return (
    <section className={styles.panel} id="connections" aria-labelledby="atlas-provider-title" dir={ar ? "rtl" : "ltr"}>
      <header className={styles.header}>
        <div>
          <span className={styles.eyebrow}>ATLAS · DATA SOURCES</span>
          <h2 id="atlas-provider-title">{ar ? "مصادر البيانات" : "Data sources"}</h2>
        </div>
        <span className={styles.readonly}>{ar ? "قراءة فقط" : "READ ONLY"}</span>
      </header>
      {state === "loading" && <p role="status">{ar ? "جارٍ فحص المصادر…" : "Checking source status…"}</p>}
      {state === "unavailable" && <p role="status">{ar ? "حالة المصادر غير متاحة حالياً." : "Provider status is temporarily unavailable."}</p>}
      {state === "ready" && data && (
        <>
          <div className={styles.grid}>
            <article className={styles.provider}>
              <strong>Binance public markets</strong>
              <span className={data.brokers.binance.public_market_data.enabled ? styles.available : styles.off}>
                {data.brokers.binance.public_market_data.enabled ? (ar ? "البيانات العامة متاحة" : "Public data available") : (ar ? "غير متاح" : "Unavailable")}
              </span>
              <small>{ar ? "أسعار ومخططات عامة دون تسجيل دخول أو مفاتيح API." : "Public reference prices and candles; no account login or API keys."}</small>
            </article>
            <article className={styles.provider}>
              <strong>FxPro MT5</strong>
              <span className={styles.off}>{ar ? "غير متصل" : "Not connected"}</span>
              <small>{ar ? "لا يتم جمع بيانات دخول الوسيط أو قراءة حساباته في مساحة العمل هذه." : "Broker accounts are not connected or queried in this workspace."}</small>
            </article>
          </div>
          <div className={styles.guard}>
            <strong>{ar ? "ضوابط التنفيذ" : "Execution safeguards"}</strong>
            <span>{ar ? "تنفيذ الأوامر معطّل بالكامل." : "Order execution is disabled."}</span>
          </div>
        </>
      )}
    </section>
  );
}
