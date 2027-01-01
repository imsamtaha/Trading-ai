import type { Metadata, Viewport } from "next";
import "./globals.css";
import { OfflineReady } from "./offline-ready";
import { VisitTracker } from "./visit-tracker";
import { siteOrigin } from "@/lib/public-site";

const title = "ATLAS INTELLIGENT";
const description = "ATLAS INTELLIGENT by JUST AI — market intelligence, Council research and paper-first risk controls at justai-atlas.online.";
const ogImage = "/atlas-the-ultimate.webp";

export const metadata: Metadata = {
  metadataBase: new URL(siteOrigin),
  alternates: { canonical: siteOrigin },
  title: { default: title, template: "%s · ATLAS INTELLIGENT" },
  description,
  icons: {
    icon: "/atlas-jaguar-shield.svg",
    shortcut: "/atlas-jaguar-shield.svg",
    apple: "/apple-touch-icon.png",
  },
  openGraph: {
    title,
    description,
    url: siteOrigin,
    siteName: "ATLAS INTELLIGENT",
    images: [{ url: ogImage, width: 2172, height: 724, alt: "ATLAS Jaguar Shield" }],
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title,
    description,
    images: [ogImage],
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#f8fafd",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body><OfflineReady /><VisitTracker />{children}</body>
    </html>
  );
}
