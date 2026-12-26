"use client";

import { useEffect, useState } from "react";
import { atlasFetch } from "@/lib/api/client";
import { apiPath } from "@/lib/api/config";

type Language = "ar" | "en";
type Broker = { id: string; name: string; order_submission_ready: boolean; account_auth?: string };
type Catalog = { brokers: Broker[]; default_mode: "signals_only" | "manual" | "automatic"; live_execution_enabled: boolean; automatic_execution_enabled: boolean };
type Mode = "signals_only" | "manual" | "automatic";
type Preview = { broker_id: string; mode: Mode; may_submit_orders: boolean; requires_one_time_confirmation: boolean; status: "read_only" | "ready" | "locked"; policy_only: boolean };

const labels: Record<Mode, { en: string; ar: string }> = {
  signals_only: { en: "Signals only", ar: "الإشارات فقط" },
  manual: { en: "Manual approval", ar: "موافقة يدوية" },
  automatic: { en: "Automatic", ar: "تلقائي" },
};

export function BrokerRoutingPanel({ language = "en" }: { language?: Language }) {
  const ar = language === "ar";
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [brokerId, setBrokerId] = useState("");
  const [mode, setMode] = useState<Mode>("signals_only");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    atlasFetch<Catalog>(apiPath("/brokers"), { cache: "no-store", signal: controller.signal })
      .then((value) => {
        if (controller.signal.aborted) return;
        setCatalog(value);
        setBrokerId(value.brokers[0]?.id ?? "");
        setMode(value.default_mode ?? "signals_only");
      })
      .catch(() => { if (!controller.signal.aborted) setError(ar ? "تعذّر تحميل قائمة الوسطاء." : "Unable to load broker catalog."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [ar]);

  const selected = catalog?.brokers.find((broker) => broker.id === brokerId);

  async function checkAvailability() {
    if (!brokerId) return;
    setBusy(true);
    setError("");
    setPreview(null);
    try {
      const result = await atlasFetch<Preview>(apiPath("/brokers/preview"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ broker_id: brokerId, mode }),
      });
      setPreview(result);
    } catch {
      setError(ar ? "تعذّر التحقق من سياسة التنفيذ." : "Could not check execution policy.");
    } finally {
      setBusy(false);
    }
  }

  return <section className="atlas-card atlas-broker-routing" aria-labelledby="atlas-broker-routing-title" dir={ar ? "rtl" : "ltr"} lang={language}>
    <header className="atlas-broker-routing__header">
      <div>
        <span className="atlas-card-label">ATLAS EXECUTION ROUTER</span>
        <h2 id="atlas-broker-routing-title">{ar ? "اختيار الوسيط ونمط التنفيذ" : "Broker & execution routing"}</h2>
        <p>{ar ? "إعداد مستقل لكل وسيط. التحقق هنا للسياسة فقط ولا يرسل أوامر." : "Choose a broker and preview its account-level policy. This check never submits an order."}</p>
      </div>
      <span className="atlas-broker-routing__safe">{ar ? "مقفل افتراضياً" : "LOCKED BY DEFAULT"}</span>
    </header>
    {loading && <p role="status">{ar ? "جارٍ تحميل الوسطاء…" : "Loading brokers…"}</p>}
    {!loading && catalog && <>
      <div className="atlas-broker-routing__grid">
        <label>{ar ? "الوسيط" : "Broker"}
          <select aria-label={ar ? "الوسيط" : "Broker"} value={brokerId} onChange={(event) => { setBrokerId(event.target.value); setPreview(null); }}>
            {catalog.brokers.map((broker) => <option key={broker.id} value={broker.id}>{broker.name}</option>)}
          </select>
        </label>
        <label>{ar ? "نمط التنفيذ" : "Execution mode"}
          <select aria-label={ar ? "نمط التنفيذ" : "Execution mode"} value={mode} onChange={(event) => { setMode(event.target.value as Mode); setPreview(null); }}>
            {(Object.keys(labels) as Mode[]).map((key) => <option key={key} value={key}>{labels[key][language]}</option>)}
          </select>
        </label>
      </div>
      {selected && <div className="atlas-broker-routing__meta">
        <span>{selected.order_submission_ready ? (ar ? "موصل الأوامر موجود" : "Order adapter present") : (ar ? "موصل الأوامر غير جاهز" : "Order adapter not ready")}</span>
        <span>{catalog.live_execution_enabled ? (ar ? "بوابة التداول الحقيقي مفعّلة" : "Live master gate enabled") : (ar ? "بوابة التداول الحقيقي متوقفة" : "Live master gate off")}</span>
      </div>}
      <button type="button" className="atlas-primary-button" onClick={() => void checkAvailability()} disabled={busy || !brokerId}>
        {busy ? (ar ? "جارٍ التحقق…" : "Checking…") : (ar ? "تحقق من الإتاحة" : "Check availability")}
      </button>
      {selected && !selected.order_submission_ready && <p className="atlas-broker-routing__notice">{ar ? "هذا الوسيط متاح حالياً لبيانات السوق والإشارات فقط." : "Signals only is available for this broker until its order adapter is implemented and tested."}</p>}
      {preview && <div className="atlas-broker-routing__result" role="status" aria-live="polite">
        <strong>{preview.status === "read_only" ? (ar ? "للقراءة فقط" : "Read only") : preview.may_submit_orders ? (ar ? "جاهز وفق السياسة" : "Policy ready") : (ar ? "مقفل" : "Locked")}</strong>
        <span>{preview.mode === "manual" ? (ar ? "الموافقة اليدوية تتطلب تأكيداً لمرة واحدة." : "Manual mode requires a one-time confirmation.") : preview.mode === "automatic" ? (ar ? "التنفيذ التلقائي يتطلب بوابة مستقلة ومخاطر معتمدة." : "Automatic mode requires its own operator gate and approved risk controls.") : (ar ? "لن يتم إرسال أي أوامر." : "No orders can be submitted in signals-only mode.")}</span>
        {preview.policy_only && <small>{ar ? "معاينة سياسة فقط — لا يتم حفظ إعداد أو إرسال صفقة." : "Policy preview only — no settings saved and no trade submitted."}</small>}
      </div>}
    </>}
    {error && <p role="alert">{error}</p>}
  </section>;
}
