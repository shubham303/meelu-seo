"use client";

import { useState, useSyncExternalStore, type FormEvent } from "react";
import { bridge } from "@/components/agent/bridge";
import { CountrySelect, browserCountry } from "@/components/country-select";
import { setCurrentSite } from "@/lib/current-site";
import { api } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { usePlan } from "@/features/plan/plan";
import { limitMessage } from "@/features/plan/plan-api";
import { SiteLimitDialog } from "@/features/plan/limits";

const FREE_STEPS = [
  { title: "Meelu reads your pages", text: "It reads your pages the way Google does, on a computer and on a phone." },
  {
    title: "Meelu finds technical problems",
    text: "It looks for problems that keep pages out of Google, and the first results arrive in a few minutes.",
  },
  {
    title: "You pick a plan when you want more",
    text: "Then Meelu reads your whole site, and its agents look for ways to grow it.",
  },
];

const FULL_STEPS = [
  {
    title: "Meelu reads your site",
    text: "It learns what you sell and who your customers are, and you can correct this later in Settings.",
  },
  { title: "Meelu checks every page", text: "It reads them the way Google does, on a computer and on a phone." },
  {
    title: "Your agents start right away",
    text: "Your home page shows each agent as it works, and the first results arrive within a few minutes to a few hours.",
  },
];

function noSubscription() {
  return () => {};
}

function bare(host: string): string {
  return host.toLowerCase().replace(/^https?:\/\//, "").split("/")[0].replace(/^www\./, "");
}

function nameFromDomain(domain: string): string {
  const label = bare(domain).split(".")[0] ?? domain;
  return label.charAt(0).toUpperCase() + label.slice(1);
}

async function findOrCreateSite(domain: string, country: string): Promise<SiteProfile> {
  const existing = await api<SiteProfile[]>("/api/v1/sites?page_size=100");
  const match = existing.find((s) => bare(s.domain) === bare(domain));
  if (match) return match;
  return api<SiteProfile>("/api/v1/sites", {
    method: "POST",
    body: { domain: domain.trim(), name: nameFromDomain(domain), markets: [country] },
  });
}

export function SiteStep({ initialDomain, onDone }: { initialDomain: string; onDone: () => void }) {
  const { free } = usePlan();
  const [limited, setLimited] = useState<string | null>(null);
  const [domain, setDomain] = useState(initialDomain);
  const detected = useSyncExternalStore(noSubscription, browserCountry, () => "");
  const [chosen, setCountry] = useState<string | null>(null);
  const country = chosen ?? detected;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!domain.trim()) {
      setError("Type your website's address.");
      return;
    }
    if (!country) {
      setError("Pick the country where your customers are.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const site = await findOrCreateSite(domain, country);
      setCurrentSite(site.id);
      if (!free && !site.summary) void bridge()?.describeSite(site.id);
      onDone();
    } catch (err) {
      const limit = limitMessage(err, "site_limit");
      if (limit) setLimited(limit);
      else setError(err instanceof Error ? err.message : "Meelu could not add that website.");
      setBusy(false);
    }
  }

  return (
    <main className="flex flex-1 justify-center px-4 py-6 sm:px-6">
      <form onSubmit={submit} className="flex w-full max-w-[620px] flex-col gap-6">
        <div>
          <h1 className="mb-2 font-display text-[30px] font-bold leading-tight text-ink sm:text-[36px]">
            Which website should Meelu look after?
          </h1>
          <p className="text-base text-sub">Just type the address, and Meelu will read the site and learn the rest.</p>
        </div>

        <div className="rounded-2xl border border-edge2 bg-panel p-2 shadow-[0_10px_30px_rgba(79,70,229,.08)]">
          <label htmlFor="site-url" className="sr-only">
            Website address
          </label>
          <input
            id="site-url"
            autoFocus
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            placeholder="yourcompany.com"
            className="min-h-12 w-full border-0 bg-transparent px-3 text-lg font-medium text-ink outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3 text-sm text-sub">
          <span>Where your customers are</span>
          <div className="w-60">
            <CountrySelect value={country} onChange={setCountry} />
          </div>
        </div>

        <div className="flex flex-col gap-3.5 rounded-2xl border border-edge bg-panel p-5">
          <div className="font-bold text-ink">What happens next</div>
          {(free ? FREE_STEPS : FULL_STEPS).map((s, i) => (
            <div key={s.title} className="flex gap-3">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-accent-soft font-bold text-accent-hi">
                {i + 1}
              </span>
              <div>
                <div className="font-semibold text-ink">{s.title}</div>
                <div className="text-[13px] text-sub">{s.text}</div>
              </div>
            </div>
          ))}
        </div>
        {error && <p className="text-sm text-bad">{error}</p>}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-[13px] text-faint">You can add more websites later from the website menu.</p>
          <button
            type="submit"
            disabled={busy}
            className="inline-flex min-h-12 cursor-pointer items-center justify-center rounded-xl bg-accent px-8 text-[15px] font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
          >
            {busy ? "Adding…" : "Add website"}
          </button>
        </div>
      </form>
      <SiteLimitDialog open={limited !== null} message={limited} onClose={() => setLimited(null)} />
    </main>
  );
}
