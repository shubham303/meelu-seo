import type { Metadata } from "next";
import { Geist, Geist_Mono, Inter, Newsreader, Schibsted_Grotesk } from "next/font/google";
import Script from "next/script";
import { Clarity } from "@/components/clarity";
import { GoogleAnalytics } from "@/components/google-analytics";
import { site } from "@/lib/site";
import { shareImage } from "@/lib/open-graph";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

const schibsted = Schibsted_Grotesk({
  variable: "--font-schibsted",
  subsets: ["latin"],
});

const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
  axes: ["opsz"],
});

export const rootMetadata: Metadata = {
  metadataBase: new URL(site.url),
  title: {
    default: `${site.name} — ${site.tagline}`,
    template: `%s · ${site.name}`,
  },
  description: site.description,
  openGraph: {
    siteName: site.name,
    type: "website",
    images: [shareImage],
  },
  twitter: {
    card: "summary_large_image",
    site: "@shubham_19hshs",
  },
  alternates: {
    types: {
      "application/rss+xml": "/rss.xml",
    },
  },
};

const gaId = process.env.NEXT_PUBLIC_GA_ID;

export function RootDocument({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} ${inter.variable} ${schibsted.variable} ${newsreader.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <body className="min-h-full flex flex-col">{children}</body>
      {gaId && <GoogleAnalytics gaId={gaId} />}
      <Clarity projectId={process.env.NEXT_PUBLIC_CLARITY_PROJECT_ID} />
      <Script
        src="https://cdn.affonso.io/js/pixel.min.js"
        data-affonso="cmvuqr01n002q1304ucycvzir"
        data-cookie_duration="30"
        strategy="afterInteractive"
      />
    </html>
  );
}
