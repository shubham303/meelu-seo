"use client";

import { useState, useSyncExternalStore, type FormEvent } from "react";
import { Check } from "lucide-react";
import { bridge } from "@/components/agent/bridge";
import { CountrySelect, browserCountry } from "@/components/country-select";
import { DESK_LABEL, type DeskId } from "@/components/desks";
import { DEFAULT_DESKS, DESK_DOES, DESK_ORDER } from "@/features/desks/desk-info";
import { setCurrentSite } from "@/lib/current-site";
import { api } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { cn } from "@/lib/utils";

const NEXT_STEPS = [
  {
    title: "Meelu reads your site",
    text: "What you sell and who it is for. You can correct it later in Settings.",
  },
  { title: "Checks every page", text: "The way Google does, on a computer and on a phone." },
  {
    title: "Shows you what it found",
    text: "The first results come in within minutes to a few hours. Then it keeps checking on its own.",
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
  const [domain, setDomain] = useState(initialDomain);
  const detected = useSyncExternalStore(noSubscription, browserCountry, () => "");
  const [chosen, setCountry] = useState<string | null>(null);
  const country = chosen ?? detected;
  const [picked, setPicked] = useState<Set<DeskId>>(() => new Set(DEFAULT_DESKS));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggle = (desk: DeskId) =>
    setPicked((prev) => {
      const next = new Set(prev);
      if (next.has(desk)) next.delete(desk);
      else next.add(desk);
      return next;
    });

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
      await api("/api/v1/site/desks", {
        method: "PUT",
        body: { desks: DESK_ORDER.filter((d) => picked.has(d)) },
      });
      if (!site.summary) void bridge()?.describeSite(site.id);
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add that website.");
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
          <p className="text-base text-sub">Just the address. Meelu reads the site and works out the rest.</p>
        </div>

        <div className="flex flex-wrap gap-2.5 rounded-2xl border border-edge2 bg-panel p-2 shadow-[0_10px_30px_rgba(79,70,229,.08)]">
          <label htmlFor="site-url" className="sr-only">
            Website address
          </label>
          <input
            id="site-url"
            autoFocus
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            placeholder="yourcompany.com"
            className="min-h-12 min-w-0 flex-[1_1_260px] border-0 bg-transparent px-3 text-lg font-medium text-ink outline-none"
          />
          <button
            type="submit"
            disabled={busy}
            className="inline-flex min-h-12 cursor-pointer items-center justify-center rounded-xl bg-accent px-6 text-[15px] font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
          >
            {busy ? "Adding…" : "Continue"}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-sm text-sub">
          <span>Where your customers are</span>
          <div className="w-60">
            <CountrySelect value={country} onChange={setCountry} />
          </div>
        </div>

        {error && <p className="text-sm text-bad">{error}</p>}

        <div>
          <div className="mb-1 text-lg font-bold text-ink">What should Meelu work on?</div>
          <div className="mb-3 text-sub">Each desk you pick turns on its agents. Change it any time in Settings.</div>
          <div className="grid gap-2.5 [grid-template-columns:repeat(auto-fit,minmax(260px,1fr))]">
            {DESK_ORDER.map((desk) => {
              const on = picked.has(desk);
              return (
                <button
                  key={desk}
                  type="button"
                  onClick={() => toggle(desk)}
                  aria-pressed={on}
                  className={cn(
                    "flex min-h-11 cursor-pointer items-start gap-3 rounded-[14px] border p-3.5 text-left transition-colors",
                    on ? "border-accent bg-accent-soft" : "border-edge bg-panel hover:border-[#a5b4fc]",
                  )}
                >
                  <span
                    className={cn(
                      "mt-px flex h-5 w-5 shrink-0 items-center justify-center rounded-md border-2 text-white",
                      on ? "border-accent bg-accent" : "border-faint",
                    )}
                  >
                    {on && <Check size={13} strokeWidth={3} />}
                  </span>
                  <span className="flex-1">
                    <span className="block font-bold text-ink">{DESK_LABEL[desk]}</span>
                    <span className="text-[13px] text-sub">{DESK_DOES[desk]}</span>
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex flex-col gap-3.5 rounded-2xl border border-edge bg-panel p-5">
          <div className="font-bold text-ink">What happens next</div>
          {NEXT_STEPS.map((s, i) => (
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
        <p className="text-[13px] text-faint">You can add more websites later from the website menu.</p>
      </form>
    </main>
  );
}
