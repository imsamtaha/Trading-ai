import styles from "./market-indicators-panel.module.css";

type IndicatorValue = number | null | undefined;
type MarketData = {
  symbol: string;
  price: IndicatorValue;
  interval: string;
  technical?: {
    trend?: string;
    momentum?: string;
    macd_signal?: string;
    volume_state?: string;
    indicators?: {
      ema_20?: IndicatorValue;
      ema_50?: IndicatorValue;
      rsi_14?: IndicatorValue;
      atr_14?: IndicatorValue;
      macd?: { macd?: IndicatorValue; signal?: IndicatorValue; histogram?: IndicatorValue } | null;
    };
    levels?: { support?: IndicatorValue; resistance?: IndicatorValue } | null;
  };
  structure?: { structure?: string };
  smc?: {
    bias?: string;
    break_of_structure?: string | null;
    liquidity_sweeps?: unknown[];
    fair_value_gaps?: unknown[];
    evidence?: string[];
  };
  higher_timeframe_bias?: string;
  higher_timeframe_alignment?: boolean;
  setup_status?: string;
  as_of?: string;
  execution: "disabled";
};

type Props = {
  market: MarketData | null;
  language: "ar" | "en";
  status: "loading" | "ready" | "unavailable";
};

function value(input: IndicatorValue, digits = 2): string {
  return typeof input === "number" && Number.isFinite(input)
    ? input.toLocaleString(undefined, { maximumFractionDigits: digits })
    : "—";
}

function label(input: string | undefined): string {
  return input ? input.replaceAll("_", " ").toUpperCase() : "—";
}

export function MarketIndicatorsPanel({ market, language, status }: Props) {
  const ar = language === "ar";
  const indicators = market?.technical?.indicators;
  const bias = market?.higher_timeframe_bias ?? market?.smc?.bias ?? "MIXED_OR_NEUTRAL";
  const confirmed = market?.setup_status === "WATCH" && market?.higher_timeframe_alignment === true;
  const directionalWatch = confirmed && (bias === "BULLISH" || bias === "BEARISH")
    ? `${bias} WATCH`
    : "WAIT FOR ALIGNMENT";
  const metrics: Array<[string, string]> = [
    ["EMA (20)", value(indicators?.ema_20, 4)],
    ["EMA (50)", value(indicators?.ema_50, 4)],
    ["RSI (14)", value(indicators?.rsi_14)],
    ["MACD histogram", value(indicators?.macd?.histogram, 6)],
    ["ATR (14)", value(indicators?.atr_14, 6)],
    ["Volume state", label(market?.technical?.volume_state)],
    ["Support", value(market?.technical?.levels?.support, 4)],
    ["Resistance", value(market?.technical?.levels?.resistance, 4)],
  ];

  return (
    <section className={styles.panel} aria-labelledby="atlas-indicators-title">
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>ATLAS COUNCIL v4.2 · SMC RESEARCH</p>
          <h2 id="atlas-indicators-title">{ar ? "مؤشرات وتحليل السوق" : "Market indicators & context"}</h2>
        </div>
        <span className={styles.readonly}>{ar ? "قراءة فقط" : "READ ONLY"}</span>
      </header>
      {status === "loading" && <p role="status">{ar ? "جارٍ تحميل المؤشرات…" : "Loading indicators…"}</p>}
      {status === "unavailable" && <p role="status">{ar ? "بيانات السوق غير متاحة؛ لا توجد قراءة موثوقة حالياً." : "Market data unavailable; no verified readings right now."}</p>}
      {status === "ready" && market && (
        <>
          <div className={styles.summary}>
            <div><span>{ar ? "السوق" : "Market"}</span><strong>{market.symbol}</strong></div>
            <div><span>{ar ? "السعر المرجعي" : "Reference price"}</span><strong>{value(market.price, 8)}</strong></div>
            <div><span>{ar ? "السياق متعدد الأطر" : "Higher-timeframe context"}</span><strong>{label(bias)}</strong></div>
            <div className={styles.watch}><span>{ar ? "حالة التحليل" : "Analysis state"}</span><strong>{directionalWatch}</strong></div>
          </div>
          <div className={styles.metrics}>
            {metrics.map(([name, reading]) => <div className={styles.metric} key={name}><span>{name}</span><strong>{reading}</strong></div>)}
          </div>
          <div className={styles.details}>
            <span>Trend: {label(market.technical?.trend)}</span>
            <span>Momentum: {label(market.technical?.momentum)}</span>
            <span>MACD: {label(market.technical?.macd_signal)}</span>
            <span>Structure: {label(market.structure?.structure)}</span>
            <span>SMC BOS: {label(market.smc?.break_of_structure ?? undefined)}</span>
            <span>Liquidity sweeps: {market.smc?.liquidity_sweeps?.length ?? 0}</span>
            <span>FVG zones: {market.smc?.fair_value_gaps?.length ?? 0}</span>
          </div>
          <p className={styles.note}>
            {ar
              ? "مخرجات تعليمية وبحثية فقط؛ ليست توصية شراء أو بيع. التنفيذ معطّل."
              : "Research only—not a buy or sell recommendation. Order execution is disabled."}
          </p>
          {market.as_of && <small className={styles.timestamp}>{ar ? "آخر تحديث" : "Last update"}: {new Date(market.as_of).toLocaleString()}</small>}
        </>
      )}
      {status === "ready" && !market && <p role="status">—</p>}
    </section>
  );
}
