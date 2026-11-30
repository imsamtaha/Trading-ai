import type { Metadata } from "next";
import { publicEntryRobots } from "@/lib/public-site";
import { SubscriptionFlow } from "@/features/billing/subscription-flow";

export const metadata: Metadata = { robots: publicEntryRobots };

export default function SubscribePage() { return <main className="atlas-page"><SubscriptionFlow /></main>; }
