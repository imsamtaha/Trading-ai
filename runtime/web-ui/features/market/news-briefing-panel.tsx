"use client";

import { useEffect, useState } from "react";
import { getMarketBriefing, type Headline } from "@/lib/api/briefing";
import styles from "./news-briefing-panel.module.css";

type Language = "ar" | "en";

export function NewsBriefingPanel({ language = "en" }: { language?: Language }) {
  const ar = language === "ar";
  const [headlines, setHeadlines] = useState<Headline[]>([]);
  const [status, setStatus] = useState<"loading" | "ready" | "empty">("loading");

  useEffect(() => {
    let active = true;
    getMarketBriefing(language)
      .then(items => {
        if (!active) return;
        setHeadlines(items.slice(0, 3));
        setStatus(items.length ? "ready" : "empty");
      })
      .catch(() => {
        if (active) {
          setHeadlines([]);
          setStatus("empty");
        }
      });
    return () => { active = false; };
  }, [language]);

  return (
    <section className={styles.panel} id="news" aria-labelledby="atlas-news-title" dir={ar ? "rtl" : "ltr"}>
      <header className={styles.header}>
        <div>
          <span className={styles.eyebrow}>ATLAS · PUBLICATION FEED</span>
          <h2 id="atlas-news-title">{ar ? "موجز الأخبار الموثّقة" : "Verified publisher headlines"}</h2>
          <p>{ar ? "عناوين منشورة من مصادرها الأصلية؛ دون توصيات أو توقعات." : "Headlines from publisher-origin feeds; no forecasts or trading recommendations."}</p>
        </div>
        <span className={styles.readonly}>{ar ? "معلومات فقط" : "INFORMATION ONLY"}</span>
      </header>
      {status === "loading" && <p className={styles.message} role="status">{ar ? "جارٍ تحميل العناوين…" : "Loading publisher headlines…"}</p>}
      {status === "empty" && <p className={styles.message} role="status">{ar ? "لا توجد عناوين متاحة حالياً." : "No verified headlines are available right now."}</p>}
      {status === "ready" && (
        <ol className={styles.list}>
          {headlines.map((item, index) => (
            <li key={item.url ?? `${item.source ?? "publisher"}-${index}`}>
              <div className={styles.copy}>
                <strong>{item.title}</strong>
                <span>{item.source ?? (ar ? "مصدر منشور" : "Publisher source")}</span>
              </div>
              {item.url && <a href={item.url} target="_blank" rel="noopener noreferrer">{ar ? "المصدر" : "Source"}</a>}
            </li>
          ))}
        </ol>
      )}
      <p className={styles.disclaimer}>{ar ? "التحقق يثبت مصدر النشر ونطاق الرابط، ولا يعني التحقق المستقل من صحة كل ادعاء." : "Publisher-origin checks validate source domains, not the truth of every claim in an article."}</p>
    </section>
  );
}
