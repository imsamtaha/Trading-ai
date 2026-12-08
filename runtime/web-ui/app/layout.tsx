import type { Metadata, Viewport } from "next";
import "./globals.css";
import { OfflineReady } from "./offline-ready";
import { VisitTracker } from "./visit-tracker";

import { siteOrigin } from "@/lib/public-site";
const title = "ATLAS THE ULTIMATE";
const description = "ATLAS AI trading intelligence and risk-control workspace — paper-first, Council-verified market analysis.";
const ogImage = "/atlas-the-ultimate.webp";

export const metadata: Metadata = {
  metadataBase: new URL(siteOrigin),
  title: { default: title, template: "%s · ATLAS" },
  description,
  icons: {
    icon: "/atlas-logo.webp",
    shortcut: "/atlas-logo.webp",
    apple: "/apple-touch-icon.png",
  },
  openGraph: {
    title,
    description,
    url: siteOrigin,
    siteName: "ATLAS",
    images: [{ url: ogImage, width: 2172, height: 724, alt: "ATLAS Tiger Shield" }],
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title,
    description,
    images: [ogImage],
  },
  robots: { index: false, follow: false },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#07090d",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body><OfflineReady /><VisitTracker />{children}</body>
    </html>
  );
}
