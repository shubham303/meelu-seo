"use client";

import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { Button, Card } from "@/components/ui";
import {
  buyCredits,
  dollars,
  longDay,
  offerOf,
  useCreditGrants,
  type CreditGrant,
  type Plan,
} from "@/features/plan/plan-api";
import { cn } from "@/lib/utils";

const MAX_PACKS = 10;

function count(n: number): string {
  return n.toLocaleString("en-US");
}

function shortDay(iso: string): string {
  return new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

function grantLabel(grant: CreditGrant, plan: Plan): string {
  const name = offerOf(plan, grant.plan)?.name ?? grant.plan ?? "";
  if (grant.kind === "monthly") return name ? `Monthly credits for ${name}` : "Monthly credits";
  if (grant.kind === "upgrade") return name ? `Upgrade to ${name}` : "Upgrade";
  if (grant.kind === "pack") return "Credits you bought";
  if (grant.kind === "trial") return "One-time free credits";
  return grant.note ? `Added by Meelu: ${grant.note}` : "Added by Meelu";
}

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="min-w-0 rounded-xl border border-edge bg-panel2 px-3.5 py-3">
      <div className="text-xs font-semibold text-faint">{label}</div>
      <div className="mt-1 font-display text-lg font-bold text-ink tabular-nums">{value}</div>
      {hint && <div className="mt-0.5 text-xs text-sub">{hint}</div>}
    </div>
  );
}

export function CreditsCard({ plan, onError }: { plan: Plan; onError: (message: string | null) => void }) {
  const { credits, creditPack } = plan;
  const monthly = credits.monthlyGrant > 0;
  const grants = useCreditGrants();
  const refreshGrants = grants.refresh;
  useEffect(() => {
    void refreshGrants();
  }, [credits.balance, refreshGrants]);
  const [packs, setPacks] = useState(1);
  const [buying, setBuying] = useState(false);
  const nextGrant = longDay(credits.nextGrantAt);
  const monthShare = credits.monthlyGrant > 0 ? Math.min(1, credits.usedThisMonth / credits.monthlyGrant) : 1;
  const months = credits.rolloverMonths;
  const carryWords = months === 1 ? "one month's worth" : months === 3 ? "three months' worth" : `${months} months' worth`;

  const buy = async () => {
    setBuying(true);
    onError(null);
    try {
      window.location.assign((await buyCredits(packs)).checkoutUrl);
    } catch (e) {
      onError(e instanceof Error ? e.message : "Meelu could not start the checkout. Try again.");
      setBuying(false);
    }
  };

  return (
    <Card className="flex flex-col gap-5 p-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <div className="text-xs font-semibold text-faint">Credits you have</div>
          <div
            className={cn(
              "mt-1 font-display text-4xl font-bold tabular-nums",
              credits.empty ? "text-bad" : "text-ink",
            )}
          >
            {count(credits.balance)}
          </div>
          <p className="mt-1 text-sm text-sub">
            {monthly
              ? `Your plan adds ${count(credits.monthlyGrant)} credits on ${nextGrant}.`
              : "These are your one-time free credits. Paid plans add credits every month."}
          </p>
        </div>
        {creditPack.available && (
          <div className="flex flex-wrap items-center gap-2">
            <label htmlFor="credit-packs" className="sr-only">
              How many credit packs
            </label>
            <select
              id="credit-packs"
              value={packs}
              disabled={buying}
              onChange={(e) => setPacks(Number(e.target.value))}
              className="min-h-9 rounded-lg border border-edge2 bg-panel px-2 text-sm text-ink"
            >
              {Array.from({ length: MAX_PACKS }, (_, i) => i + 1).map((n) => (
                <option key={n} value={n}>
                  {count(n * creditPack.credits)} credits
                </option>
              ))}
            </select>
            <Button disabled={buying} onClick={() => void buy()}>
              {buying && <Loader2 size={14} className="animate-spin" />}
              Buy {count(packs * creditPack.credits)} credits for {dollars(packs * creditPack.cents)}
            </Button>
          </div>
        )}
      </div>

      {credits.empty && (
        <p role="status" className="rounded-xl border border-bad/30 bg-bad/10 px-4 py-3 text-sm text-ink">
          You have no credits left, so chat, page drafts, lookups and background agents are paused.{" "}
          {!monthly
            ? "Move to a paid plan to get credits every month."
            : creditPack.available
              ? `Your plan adds more credits on ${nextGrant}, or you can buy more credits now.`
              : `Your plan adds more credits on ${nextGrant}, or you can upgrade to get more each month.`}
        </p>
      )}

      {monthly && (
        <>
          <div className="grid gap-3 [grid-template-columns:repeat(auto-fit,minmax(150px,1fr))]">
            <Stat
              label="Added this month"
              value={count(credits.grantedThisMonth)}
              hint={`Your plan gives ${count(credits.monthlyGrant)} a month`}
            />
            <Stat label="Used this month" value={count(credits.usedThisMonth)} />
            <Stat label="Plan credits" value={count(credits.planCredits)} hint={`Carry over up to ${count(credits.rolloverCap)}`} />
            <Stat label="Extra credits" value={count(credits.extraCredits)} hint="Bought or added by Meelu, and never expire" />
          </div>

          <div>
            <div className="mb-1.5 flex flex-wrap justify-between gap-2 text-sm">
              <span className="font-semibold text-ink">
                {count(credits.usedThisMonth)} credits used this month
              </span>
              <span className="text-faint">Next credits on {nextGrant}</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-panel2">
              <i
                className={cn(
                  "block h-full rounded-full transition-[width] duration-500",
                  credits.empty ? "bg-bad" : monthShare >= 0.8 ? "bg-warn" : "bg-accent",
                )}
                style={{ width: `${Math.round(monthShare * 100)}%` }}
              />
            </div>
          </div>
        </>
      )}

      <div className="flex flex-col gap-2 text-[13px] leading-relaxed text-sub">
        {monthly ? (
          <p>
            Your monthly price pays for the platform, which covers crawling your site, site checks, your Google data
            and the app itself, and it includes credits. Credits pay for the outside services Meelu uses for you: AI
            models, web search and SEO data. Nothing else costs credits.
          </p>
        ) : (
          <p>
            Credits pay for the outside services Meelu uses for you: AI models, web search and SEO data. Crawling your
            site, site checks and your Google data never use credits.
          </p>
        )}
        {monthly && (
          <p>
            Unused plan credits carry over, up to {carryWords}. Credits you buy never expire, and Meelu uses your plan
            credits first. You can buy more credits at any time.
          </p>
        )}
        <p>
          A background agent run uses about 1 to 5 credits, a chat question about 1 to 5, a page draft about 10, and
          one tracked AI-search question about 30 a month.
        </p>
      </div>

      {grants.data && grants.data.length > 0 && (
        <div>
          <div className="mb-2 text-xs font-semibold text-faint">Recent credits added</div>
          <ul className="flex flex-col divide-y divide-edge rounded-xl border border-edge">
            {grants.data.map((g) => (
              <li key={g.id} className="flex flex-wrap items-baseline justify-between gap-2 px-3.5 py-2.5 text-sm">
                <span className="min-w-0 text-ink">
                  <span className="text-faint">{shortDay(g.createdAt)}</span> · {grantLabel(g, plan)}
                  {g.cappedCredits > 0 && (
                    <span className="block text-xs text-sub">
                      {count(g.cappedCredits)} credits were not added because plan credits carry over only up to{" "}
                      {carryWords}.
                    </span>
                  )}
                </span>
                <span className="font-semibold text-good tabular-nums">+{count(g.credits)}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
}
