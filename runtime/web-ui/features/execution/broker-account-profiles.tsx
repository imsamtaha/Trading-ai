"use client";

import { useEffect, useMemo, useState } from "react";
import { createClient } from "@/utils/supabase/client";

type Language = "en" | "ar";
type BrokerId = "binance_usdm_futures" | "fxpro_mt5";
type Environment = "DEMO" | "LIVE";
type Profile = {
  id: string;
  broker_id: BrokerId;
  label: string;
  account_identifier: string;
  server: string | null;
  environment: Environment;
};

const brokers: { id: BrokerId; name: string; capability: string }[] = [
  { id: "binance_usdm_futures", name: "Binance USDⓈ-M Futures", capability: "Market data available; live order adapter not enabled" },
  { id: "fxpro_mt5", name: "FxPro MT5", capability: "MT5 connection flow available; live execution remains server-gated" },
];

export function BrokerAccountProfiles({ language = "en" }: { language?: Language }) {
  const ar = language === "ar";
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [brokerId, setBrokerId] = useState<BrokerId>("binance_usdm_futures");
  const [label, setLabel] = useState("");
  const [accountIdentifier, setAccountIdentifier] = useState("");
  const [server, setServer] = useState("");
  const [environment, setEnvironment] = useState<Environment>("DEMO");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const supabase = createClient();
        const { data, error: queryError } = await supabase
          .from("atlas_user_broker_profiles")
          .select("id, broker_id, label, account_identifier, server, environment")
          .order("created_at", { ascending: false });
        if (queryError) throw queryError;
        if (active) {
          const rows = (data ?? []) as Profile[];
          setProfiles(rows);
          setSelectedId(rows[0]?.id ?? "");
        }
      } catch {
        if (active) setError(ar ? "تعذّر تحميل ملفات الحسابات. تحقق من تسجيل الدخول وتحديث قاعدة البيانات." : "Could not load account profiles. Check sign-in and apply the latest database migration.");
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, [ar]);

  const selected = useMemo(() => profiles.find((profile) => profile.id === selectedId), [profiles, selectedId]);

  async function saveProfile(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const supabase = createClient();
      const { data, error: insertError } = await supabase
        .from("atlas_user_broker_profiles")
        .insert({
          broker_id: brokerId,
          label: label.trim(),
          account_identifier: accountIdentifier.trim(),
          server: server.trim() || null,
          environment,
        })
        .select("id, broker_id, label, account_identifier, server, environment")
        .single();
      if (insertError) throw insertError;
      const profile = data as Profile;
      setProfiles((current) => [profile, ...current]);
      setSelectedId(profile.id);
      setLabel("");
      setAccountIdentifier("");
      setServer("");
      setMessage(ar ? "تم حفظ الملف — الوسيط غير متصل بعد." : "Profile saved — broker not connected.");
    } catch {
      setError(ar ? "تعذّر حفظ الملف. سجّل الدخول وتحقق من صلاحيات قاعدة البيانات." : "Could not save profile. Sign in and verify database permissions.");
    } finally {
      setSaving(false);
    }
  }

  return <section className="atlas-card atlas-broker-profiles" aria-labelledby="atlas-broker-profiles-title" dir={ar ? "rtl" : "ltr"} lang={language}>
    <header>
      <span className="atlas-card-label">ATLAS BROKER ACCOUNTS</span>
      <h2 id="atlas-broker-profiles-title">{ar ? "ملفات حسابات الوسطاء" : "Broker account profiles"}</h2>
      <p>{ar ? "احفظ عدة حسابات واختر الحساب النشط. تُحفظ بيانات التعريف فقط — لا تحفظ كلمات المرور أو مفاتيح API هنا." : "Save multiple accounts and select the active profile. Only account metadata is stored here — never passwords or API secrets."}</p>
    </header>
    <label>{ar ? "الحساب النشط" : "Broker account profile"}
      <select aria-label={ar ? "الحساب النشط" : "Broker account profile"} value={selectedId} onChange={(event) => setSelectedId(event.target.value)} disabled={loading || profiles.length === 0}>
        {profiles.length === 0 && <option value="">{loading ? (ar ? "جارٍ التحميل…" : "Loading…") : (ar ? "لا توجد ملفات محفوظة" : "No saved profiles")}</option>}
        {profiles.map((profile) => <option key={profile.id} value={profile.id}>{profile.label} · {brokers.find((broker) => broker.id === profile.broker_id)?.name ?? profile.broker_id} · {profile.environment}</option>)}
      </select>
    </label>
    {selected && <div className="atlas-broker-routing__meta" role="status">
      <span>{selected.account_identifier}</span>
      <span>{selected.server || "Server not specified"}</span>
      <strong>{ar ? "ملف محفوظ — غير متصل" : "Saved profile — not connected"}</strong>
      <small>{brokers.find((broker) => broker.id === selected.broker_id)?.capability}</small>
    </div>}
    <form onSubmit={(event) => void saveProfile(event)}>
      <label>{ar ? "الوسيط" : "Broker"}
        <select aria-label={ar ? "الوسيط" : "Broker"} value={brokerId} onChange={(event) => setBrokerId(event.target.value as BrokerId)}>
          {brokers.map((broker) => <option key={broker.id} value={broker.id}>{broker.name}</option>)}
        </select>
      </label>
      <label>{ar ? "اسم الملف" : "Profile name"}
        <input aria-label={ar ? "اسم الملف" : "Profile name"} required maxLength={60} value={label} onChange={(event) => setLabel(event.target.value)} placeholder="e.g. Binance Main" />
      </label>
      <label>{ar ? "اسم المستخدم أو رقم الحساب" : "Account username or ID"}
        <input aria-label={ar ? "اسم المستخدم أو رقم الحساب" : "Account username or ID"} required maxLength={120} value={accountIdentifier} onChange={(event) => setAccountIdentifier(event.target.value)} />
      </label>
      <label>{ar ? "الخادم (اختياري)" : "Server (optional)"}
        <input aria-label={ar ? "الخادم (اختياري)" : "Server (optional)"} maxLength={120} value={server} onChange={(event) => setServer(event.target.value)} placeholder="FxPro-MT5 Demo" />
      </label>
      <label>{ar ? "نوع الحساب" : "Account environment"}
        <select aria-label={ar ? "نوع الحساب" : "Account environment"} value={environment} onChange={(event) => setEnvironment(event.target.value as Environment)}>
          <option value="DEMO">{ar ? "تجريبي" : "Demo"}</option>
          <option value="LIVE">{ar ? "حقيقي" : "Live"}</option>
        </select>
      </label>
      <button className="atlas-primary-button" type="submit" disabled={saving || loading}>{saving ? (ar ? "جارٍ الحفظ…" : "Saving…") : (ar ? "حفظ الملف" : "Save profile")}</button>
    </form>
    {message && <p role="status">{message}</p>}
    {error && <p role="alert">{error}</p>}
  </section>;
}
