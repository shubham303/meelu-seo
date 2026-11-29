"use client";

import { useState } from "react";
import Link from "next/link";
import { Check } from "lucide-react";
import { GoogleMark, errorText } from "@/components/auth-screen";
import { Logo } from "@/components/logo";
import { signInWithGoogle } from "@/lib/auth";
import { googleCallbacks, googleErrorText } from "@/lib/after-sign-in";

const STEPS = [
  { n: "01", title: "We check daily", text: "Our AI agents scan every page and your Google data." },
  { n: "02", title: "Our team fixes it", text: "Real SEO people decide what matters and do the work." },
  { n: "03", title: "You get a report", text: "What we did, what changed and what comes next." },
];

const INSIDE = [
  "Every report your SEO team shares",
  "A safe place to send us files and notes",
  "Nothing to set up, no tools to learn",
];

export function AgencySignIn({ google, googleError }: { google: boolean; googleError: string | null }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(googleErrorText(googleError));

  async function handleGoogle() {
    setError(null);
    setBusy(true);
    const { callback, error: back } = googleCallbacks(null, "/login");
    try {
      await signInWithGoogle(callback, back);
    } catch (err) {
      setError(errorText(err, "We could not open Google sign-in, so please try again."));
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-bg text-ink">
      <header className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-7">
        <div className="flex items-center gap-3">
          <Logo size={26} />
          <span className="rounded-full border border-edge bg-panel px-2.5 py-0.5 text-[13px] text-sub">SEO agency</span>
        </div>
        <a href="mailto:hello@meelu.tech" className="text-[15px] font-medium text-accent hover:text-accent-hi">
          Not a client yet? Talk to us
        </a>
      </header>
      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-wrap items-center gap-14 px-6 pt-8 pb-16">
        <section className="flex min-w-0 flex-[999_1_520px] flex-col gap-6">
          <p className="text-sm font-semibold tracking-[0.06em] text-accent-hi uppercase">An AI-powered SEO agency</p>
          <h1 className="max-w-[620px] font-display text-[44px] leading-[1.05] font-extrabold tracking-[-0.02em] sm:text-[54px]">
            We do your SEO.
            <br />
            You run your business.
          </h1>
          <p className="max-w-[580px] text-lg leading-relaxed text-sub">
            Our AI agents check your website, your Google Search data and your competitors every day. Our SEO team
            reviews what they find, fixes it, and sends you a report in plain English.
          </p>
          <ol className="mt-2 grid max-w-[640px] gap-4 sm:grid-cols-3">
            {STEPS.map((s) => (
              <li key={s.n} className="flex flex-col gap-2 rounded-2xl border border-edge bg-panel p-[18px]">
                <span className="font-display text-sm font-bold text-accent-hi">{s.n}</span>
                <span className="font-semibold">{s.title}</span>
                <span className="text-sm leading-snug text-sub">{s.text}</span>
              </li>
            ))}
          </ol>
        </section>
        <section className="flex w-full min-w-0 flex-[1_1_380px] flex-col gap-5 rounded-[20px] border border-edge bg-panel p-9 shadow-[0_1px_2px_rgba(15,23,42,0.04),0_12px_32px_-12px_rgba(15,23,42,0.12)] sm:max-w-[440px]">
          <div className="flex flex-col gap-2">
            <h2 className="font-display text-[26px] font-bold">Client sign in</h2>
            <p className="text-[15px] leading-normal text-sub">Sign in to read your reports and send us files.</p>
          </div>
          {google ? (
            <button
              type="button"
              onClick={() => void handleGoogle()}
              disabled={busy}
              className="inline-flex min-h-[52px] w-full cursor-pointer items-center justify-center gap-3 rounded-xl border border-edge2 bg-panel px-4 text-base font-semibold text-ink transition-colors hover:bg-bg disabled:opacity-60"
            >
              <GoogleMark />
              {busy ? "Opening Google…" : "Continue with Google"}
            </button>
          ) : (
            <p className="text-sm text-bad">Google sign-in is not set up on this server.</p>
          )}
          {error && <p className="text-sm text-bad">{error}</p>}
          <div className="flex flex-col gap-2.5 rounded-xl bg-panel2 p-4">
            <span className="text-sm font-semibold">Inside your portal</span>
            {INSIDE.map((line) => (
              <span key={line} className="flex items-center gap-2.5 text-sm text-sub">
                <Check size={16} className="text-accent" aria-hidden />
                {line}
              </span>
            ))}
          </div>
          <p className="text-sm leading-normal text-faint">
            New here? Signing in creates your account, and we will get in touch to set up your site.
          </p>
          <Link href="/login?email=1" className="text-[13px] text-faint hover:text-sub">
            Meelu team? Sign in with email
          </Link>
        </section>
      </main>
      <footer className="mx-auto w-full max-w-6xl px-6 pt-5 pb-7 text-[13px] text-faint">© {new Date().getFullYear()} Meelu</footer>
    </div>
  );
}
