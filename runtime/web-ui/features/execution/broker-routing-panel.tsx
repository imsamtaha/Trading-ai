"use client";

import { ProviderStatusPanel } from "./provider-status-panel";

type Language = "ar" | "en";

/** Compatibility export: execution mode selectors are replaced by a read-only provider view. */
export function BrokerRoutingPanel({ language = "en" }: { language?: Language }) {
  return <ProviderStatusPanel language={language} />;
}
