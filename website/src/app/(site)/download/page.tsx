import type { Metadata } from "next";
import { DownloadButtons } from "@/components/download-buttons";
import { site } from "@/lib/site";
import { softwareApplicationJson } from "@/lib/software-schema";

const title = "Download the Meelu desktop app for macOS and Windows";
const description =
  "Download Meelu for macOS and Windows. It runs crawls and the AI agent on your own computer.";

export const metadata: Metadata = {
  title,
  description,
  alternates: { canonical: `${site.url}/download` },
  openGraph: { title, description, url: `${site.url}/download`, type: "website" },
};

export default function DownloadPage() {
  return (
    <div>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: softwareApplicationJson }} />
      <section className="relative overflow-hidden border-b border-edge">
        <div aria-hidden className="grain absolute inset-0" />
        <div
          aria-hidden
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(55% 45% at 50% 0%, var(--color-accent-soft), transparent 72%)",
          }}
        />
        <div className="relative mx-auto w-full max-w-4xl px-6 py-16 text-center sm:py-20">
          <p className="font-mono text-[11px] uppercase tracking-widest text-faint">
            Desktop app
          </p>
          <h1 className="mt-4 font-display text-4xl leading-[1.1] tracking-tight text-ink text-balance sm:text-5xl">
            Download Meelu
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base text-sub text-pretty sm:text-lg">
            The desktop app is where the agent works. It runs crawls and the
            agent on your own computer, and connects to your Meelu account.
          </p>
          <div className="mt-10">
            <DownloadButtons />
          </div>
        </div>
      </section>
    </div>
  );
}
