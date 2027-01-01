"use client";

import { useState } from "react";
import { AtlasShell } from "@/components/layout/atlas-shell";
import { ProviderStatusPanel } from "@/features/execution/provider-status-panel";

export default function ConnectPage() {
  const [language, setLanguage] = useState<"ar" | "en">("ar");
  const ar = language === "ar";
  return (
    <AtlasShell language={language}>
      <section className="atlas-connect-page" dir={ar ? "rtl" : "ltr"} lang={language}>
        <div className="atlas-language-row">
          <button type="button" onClick={() => setLanguage("ar")}>العربية</button>
          <span>|</span>
          <button type="button" onClick={() => setLanguage("en")}>EN</button>
        </div>
        <header className="atlas-card">
          <span className="atlas-card-label">ATLAS INTELLIGENT · READ-ONLY WORKSPACE</span>
          <h1>{ar ? "اتصالات مصادر البيانات" : "Data source connections"}</h1>
          <p>{ar
            ? "تعرض هذه الصفحة حالة مصادر البيانات العامة فقط. لا يتم ربط حسابات وسيط أو جمع كلمات مرور أو إرسال أوامر."
            : "This page reports public data-source availability only. It does not connect broker accounts, collect passwords, or submit orders."}</p>
        </header>
        <ProviderStatusPanel language={language} />
        <section className="atlas-card">
          <h2>{ar ? "مساحة العمل الورقية" : "Paper workspace"}</h2>
          <p>{ar
            ? "يمكنك استعراض البيانات العامة وتدوين ملاحظات تعليمية. لا توجد محفظة وسيط متصلة أو تنفيذ تداول."
            : "Review public reference data and keep educational notes. No broker portfolio is connected and trading execution is unavailable."}</p>
          <a className="atlas-primary-button" href="/dashboard">{ar ? "العودة إلى لوحة أطلس" : "Return to ATLAS dashboard"}</a>
        </section>
      </section>
    </AtlasShell>
  );
}
