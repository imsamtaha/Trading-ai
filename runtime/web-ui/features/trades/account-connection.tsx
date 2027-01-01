"use client";

import { ProviderStatusPanel } from "@/features/execution/provider-status-panel";

type Language = "ar" | "en";

/** Compatibility component: account credential collection is intentionally unavailable. */
export function AccountConnection({ language = "ar" }: { onConnected?: () => void; language?: Language }) {
  return <ProviderStatusPanel language={language} />;
}
