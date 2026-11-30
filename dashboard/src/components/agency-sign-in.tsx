"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Check,
  FileText,
  Gauge,
  Link2,
  Loader2,
  MapPin,
  PenLine,
  Search,
  Wrench,
} from "lucide-react";
import { GoogleMark, errorText } from "@/components/auth-screen";
import { Logo } from "@/components/logo";
import { signInWithGoogle } from "@/lib/auth";
import { googleCallbacks, googleErrorText } from "@/lib/after-sign-in";

const CONTACT = "mailto:hello@meelu.tech?subject=Free%20SEO%20audit";

const FINDINGS = [
  { area: "Technical", text: "12 product pages blocked by a stray noindex", state: "Fixed" },
  { area: "Search", text: "“emergency dentist” slipped from #4 to #9", state: "Fixing" },
  { area: "Content", text: "Pricing page has no meta description", state: "Fixed" },
  { area: "Local", text: "Google profile hours differ from the website", state: "Found" },
];

const STATE_STYLE: Record<string, string> = {
  Fixed: "bg-emerald-400/15 text-emerald-300",
  Fixing: "bg-amber-400/15 text-amber-200",
  Found: "bg-white/10 text-slate-300",
};

const STEPS = [
  {
    n: "01",
    title: "Our agents check your site every day",
    text: "Every page, your Google Search Console and Analytics data, and the businesses you compete with.",
  },
  {
    n: "02",
    title: "Our SEO team fixes what matters",
    text: "People with judgement decide what is worth doing, and do it. No automated changes to your site.",
  },
  {
    n: "03",
    title: "You read one clear report",
    text: "What we found, what we fixed and what comes next, in plain English, in your portal.",
  },
];

const SERVICES = [
  { icon: Wrench, title: "Technical fixes", text: "Broken pages, redirects, indexing, speed and mobile issues." },
  { icon: Search, title: "Search tracking", text: "Which searches bring you visitors, and which ones are slipping." },
  { icon: PenLine, title: "Content", text: "New pages and rewrites aimed at the searches your customers make." },
  { icon: Link2, title: "Internal links", text: "Point Google and visitors at the pages that earn you money." },
  { icon: MapPin, title: "Local SEO", text: "Your Google Business Profile, reviews and local rankings." },
  { icon: Gauge, title: "Competitor watch", text: "What the businesses beside you in search are doing differently." },
];

function GoogleButton({ busy, onClick, dark = false }: { busy: boolean; onClick: () => void; dark?: boolean }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={busy}
      className={
        dark
          ? "inline-flex min-h-12 cursor-pointer items-center justify-center gap-3 rounded-xl bg-white px-5 text-[15px] font-semibold text-ink transition hover:bg-slate-100 disabled:opacity-60"
          : "inline-flex min-h-12 w-full cursor-pointer items-center justify-center gap-3 rounded-xl border border-edge2 bg-panel px-5 text-[15px] font-semibold text-ink transition hover:bg-bg disabled:opacity-60"
      }
    >
      {busy ? <Loader2 size={18} className="animate-spin" /> : <GoogleMark />}
      {busy ? "Opening Google…" : "Continue with Google"}
    </button>
  );
}

function DailyCheck() {
  return (
    <div className="relative w-full max-w-[520px]">
      <div className="absolute -inset-6 rounded-[32px] bg-indigo-500/20 blur-3xl" aria-hidden />
      <div className="relative rounded-2xl border border-white/10 bg-slate-900/80 p-5 shadow-2xl backdrop-blur">
        <div className="flex items-center justify-between gap-3 border-b border-white/10 pb-4">
          <div className="flex flex-col">
            <span className="text-xs font-medium tracking-wide text-slate-400 uppercase">Daily check</span>
            <span className="font-semibold text-white">brightsidedental.com</span>
          </div>
          <span className="flex items-center gap-2 rounded-full bg-emerald-400/10 px-3 py-1 text-xs font-medium text-emerald-300">
            <span className="size-1.5 animate-pulse rounded-full bg-emerald-400" />
            Checked today, 6:00
          </span>
        </div>
        <ul className="flex flex-col divide-y divide-white/5">
          {FINDINGS.map((f) => (
            <li key={f.text} className="flex items-center gap-3 py-3.5">
              <span className="w-[72px] shrink-0 text-xs font-medium text-indigo-300">{f.area}</span>
              <span className="min-w-0 flex-1 text-sm text-slate-200">{f.text}</span>
              <span className={`shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATE_STYLE[f.state]}`}>
                {f.state}
              </span>
            </li>
          ))}
        </ul>
      </div>
      <div className="relative mt-4 ml-auto flex w-[88%] items-center gap-4 rounded-2xl border border-white/10 bg-white p-4 shadow-xl sm:-mt-6 sm:mr-[-24px]">
        <span className="flex size-11 shrink-0 items-center justify-center rounded-lg bg-red-50 text-red-600">
          <FileText size={22} />
        </span>
        <div className="flex min-w-0 flex-1 flex-col">
          <span className="truncate font-semibold text-ink">November report</span>
          <span className="text-[13px] text-faint">Shared with you · PDF</span>
        </div>
        <span className="rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-semibold text-accent-hi">New</span>
      </div>
    </div>
  );
}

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

  const signIn = () => void handleGoogle();

  return (
    <div className="min-h-screen bg-bg text-ink">
      <div className="relative overflow-hidden bg-slate-950 text-white">
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage:
              "linear-gradient(to right, #fff 1px, transparent 1px), linear-gradient(to bottom, #fff 1px, transparent 1px)",
            backgroundSize: "56px 56px",
            maskImage: "radial-gradient(ellipse at 70% 30%, black 20%, transparent 70%)",
          }}
          aria-hidden
        />
        <div
          className="pointer-events-none absolute -top-40 right-[-10%] size-[640px] rounded-full bg-indigo-600/30 blur-[120px]"
          aria-hidden
        />
        <header className="relative mx-auto flex w-full max-w-6xl items-center justify-between gap-4 px-4 py-6 sm:px-6">
          <Logo size={26} tone="dark" />
          <div className="flex items-center gap-2 sm:gap-3">
            <a
              href={CONTACT}
              className="hidden min-h-10 items-center rounded-lg px-3 text-sm font-medium text-slate-300 transition hover:text-white sm:inline-flex"
            >
              Talk to us
            </a>
            <a
              href="#sign-in"
              className="inline-flex min-h-10 items-center rounded-lg border border-white/15 bg-white/5 px-4 text-sm font-semibold text-white transition hover:bg-white/10"
            >
              Client sign in
            </a>
          </div>
        </header>

        <section className="relative mx-auto flex w-full max-w-6xl flex-wrap items-center gap-x-16 gap-y-14 px-4 pt-10 pb-24 sm:px-6 sm:pt-16 sm:pb-28">
          <div className="flex min-w-0 flex-[1_1_440px] flex-col gap-7">
            <span className="inline-flex w-fit items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/10 px-3 py-1 text-[13px] font-medium text-indigo-200">
              <span className="size-1.5 rounded-full bg-indigo-400" />
              AI-powered SEO agency
            </span>
            <h1 className="font-display text-[42px] leading-[1.02] font-extrabold tracking-[-0.03em] sm:text-[64px]">
              We do your SEO.
              <br />
              <span className="bg-gradient-to-r from-indigo-300 via-violet-300 to-sky-300 bg-clip-text text-transparent">
                You run your business.
              </span>
            </h1>
            <p className="max-w-[520px] text-lg leading-relaxed text-slate-300">
              AI agents watch your website and Google data every day. Our SEO team fixes what they find and sends you
              a report you can actually read.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <a
                href={CONTACT}
                className="group inline-flex min-h-12 items-center gap-2 rounded-xl bg-indigo-500 px-6 text-[15px] font-semibold text-white shadow-lg shadow-indigo-500/30 transition hover:bg-indigo-400"
              >
                Get a free SEO audit
                <ArrowRight size={18} className="transition group-hover:translate-x-0.5" />
              </a>
              {google && <GoogleButton busy={busy} onClick={signIn} dark />}
            </div>
            {error && (
              <p role="alert" className="max-w-[520px] rounded-lg bg-red-500/15 px-3 py-2 text-sm text-red-200">
                {error}
              </p>
            )}
            <ul className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-400">
              {["No contracts to start", "No tools to learn", "Real people, every report"].map((t) => (
                <li key={t} className="flex items-center gap-2">
                  <Check size={15} className="text-indigo-300" />
                  {t}
                </li>
              ))}
            </ul>
          </div>
          <div className="flex min-w-0 flex-[1_1_400px] justify-center lg:justify-end">
            <DailyCheck />
          </div>
        </section>
      </div>

      <section className="mx-auto w-full max-w-6xl px-4 py-20 sm:px-6 sm:py-24">
        <div className="flex max-w-2xl flex-col gap-3">
          <span className="text-sm font-semibold tracking-wide text-accent uppercase">How it works</span>
          <h2 className="font-display text-3xl font-bold tracking-tight sm:text-4xl">
            Machines do the watching. People do the thinking.
          </h2>
        </div>
        <ol className="mt-12 grid gap-6 md:grid-cols-3">
          {STEPS.map((s) => (
            <li key={s.n} className="relative flex flex-col gap-3 border-t-2 border-ink pt-6">
              <span className="font-display text-sm font-bold text-accent">{s.n}</span>
              <h3 className="text-xl font-semibold">{s.title}</h3>
              <p className="leading-relaxed text-sub">{s.text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-y border-edge bg-panel">
        <div className="mx-auto w-full max-w-6xl px-4 py-20 sm:px-6 sm:py-24">
          <div className="flex max-w-2xl flex-col gap-3">
            <span className="text-sm font-semibold tracking-wide text-accent uppercase">What we look after</span>
            <h2 className="font-display text-3xl font-bold tracking-tight sm:text-4xl">Everything search, in one team</h2>
          </div>
          <div className="mt-12 grid gap-px overflow-hidden rounded-2xl border border-edge bg-edge sm:grid-cols-2 lg:grid-cols-3">
            {SERVICES.map(({ icon: Icon, title, text }) => (
              <div key={title} className="flex flex-col gap-3 bg-panel p-7">
                <span className="flex size-10 items-center justify-center rounded-lg bg-accent-soft text-accent">
                  <Icon size={20} />
                </span>
                <h3 className="text-lg font-semibold">{title}</h3>
                <p className="text-[15px] leading-relaxed text-sub">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="sign-in" className="mx-auto w-full max-w-6xl scroll-mt-6 px-4 py-20 sm:px-6 sm:py-24">
        <div className="flex flex-wrap items-stretch gap-6">
          <div className="flex min-w-0 flex-[1_1_420px] flex-col justify-between gap-8 rounded-3xl bg-slate-950 p-8 text-white sm:p-10">
            <div className="flex flex-col gap-4">
              <h2 className="font-display text-3xl font-bold tracking-tight sm:text-4xl">See where your site stands</h2>
              <p className="max-w-md text-lg leading-relaxed text-slate-300">
                Send us your website. We will run a full check and walk you through what we find, free.
              </p>
            </div>
            <a
              href={CONTACT}
              className="group inline-flex min-h-12 w-fit items-center gap-2 rounded-xl bg-indigo-500 px-6 font-semibold text-white transition hover:bg-indigo-400"
            >
              Get a free SEO audit
              <ArrowRight size={18} className="transition group-hover:translate-x-0.5" />
            </a>
          </div>
          <div className="flex min-w-0 flex-[1_1_340px] flex-col gap-5 rounded-3xl border border-edge bg-panel p-8 sm:p-10">
            <div className="flex flex-col gap-2">
              <h2 className="font-display text-2xl font-bold">Already a client?</h2>
              <p className="text-[15px] leading-relaxed text-sub">
                Sign in to read your reports and send your team files.
              </p>
            </div>
            {google ? (
              <GoogleButton busy={busy} onClick={signIn} />
            ) : (
              <p className="text-sm text-bad">Google sign-in is not set up on this server.</p>
            )}
            {error && <p className="text-sm text-bad">{error}</p>}
            <p className="mt-auto text-sm text-faint">
              New here? Signing in creates your portal, and we will get in touch to set up your site.
            </p>
          </div>
        </div>
      </section>

      <footer className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-4 border-t border-edge px-4 py-8 text-sm text-faint sm:px-6">
        <div className="flex items-center gap-3">
          <Logo size={18} wordmarkClassName="text-base" />
          <span>© {new Date().getFullYear()}</span>
        </div>
        <div className="flex items-center gap-5">
          <a href="mailto:hello@meelu.tech" className="hover:text-ink">
            hello@meelu.tech
          </a>
          <Link href="/login?email=1" className="hover:text-ink">
            Team sign in
          </Link>
        </div>
      </footer>
    </div>
  );
}
