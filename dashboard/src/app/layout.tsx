import type { Metadata } from "next";
import { Inter, Schibsted_Grotesk } from "next/font/google";
import { Clarity } from "@/components/clarity";
import "./globals.css";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

const schibsted = Schibsted_Grotesk({
  variable: "--font-schibsted",
  subsets: ["latin"],
  weight: ["600", "700", "800"],
});

export const metadata: Metadata = {
  title: {
    default: "Meelu — AI-powered SEO agency",
    template: "%s · Meelu",
  },
  description:
    "Meelu is an SEO agency powered by AI. Our agents check your site every day, our team fixes what they find, and you get a plain report.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${schibsted.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col">{children}</body>
      <Clarity projectId={process.env.NEXT_PUBLIC_CLARITY_PROJECT_ID} />
    </html>
  );
}
