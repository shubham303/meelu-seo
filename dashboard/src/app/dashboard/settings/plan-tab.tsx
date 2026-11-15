"use client";

import { useEffect, useState, type ReactNode } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Check, Loader2 } from "lucide-react";
import { Button, Card, Dialog, Spinner } from "@/components/ui";
import { DESK_LABEL, type DeskId } from "@/components/desks";
import { CONTACT_EMAIL, PLAN_HREF } from "@/features/plan/plan";
import {
  cancelPlan,
  changePlan,
  dollars,
  dropScheduledChange,
  longDay,
  offerOf,
  openPortal,
  previewChange,
  priceOf,
  resumePlan,
  startCheckout,
  usePlanDetails,
  type BillingPeriod,
  type ChangePreview,
  type Plan,
  type PlanOffer,
} from "@/features/plan/plan-api";
import { cn } from "@/lib/utils";
import { CreditsCard } from "./credits-card";

const CONFIRM_POLL_MS = 3000;
const CONFIRM_TRIES = 20;
const PACK_TRIES = 5;

const PERIOD_WORD: Record<BillingPeriod, string> = { monthly: "month", yearly: "year" };

const DESK_NAME: Record<string, string> = { ...DESK_LABEL, content: "Content" };

const SHOWN_DESKS: string[] = [
  "seo",
  "technical-seo",
  "content",
  "analytics",
  "internal-links",
  "backlinks",
  "geo",
  "local-seo",
  "social",
];

function message(e: unknown, fallback: string): string {
  return e instanceof Error ? e.message : fallback;
}

function count(n: number): string {
  return n.toLocaleString("en-US");
}

function includedText(offer: PlanOffer): string {
  const shown = SHOWN_DESKS.filter((d) => offer.desks.includes(d));
  if (shown.length === SHOWN_DESKS.length) return "Every desk, from SEO and Content to Local SEO and Social";
  const names = shown.map((d) => DESK_NAME[d as DeskId] ?? d);
  if (names.length <= 1) return names.join("");
  return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

function Notice({ tone, children }: { tone: "warn" | "bad" | "info"; children: ReactNode }) {
  return (
    <div
      role="status"
      className={cn(
        "flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3 text-sm text-ink",
        tone === "warn" && "border-warn/30 bg-warn/10",
        tone === "bad" && "border-bad/30 bg-bad/10",
        tone === "info" && "border-accent/30 bg-accent-soft",
      )}
    >
      {children}
    </div>
  );
}

function Mail({ email, children }: { email: string; children?: ReactNode }) {
  return (
    <a href={`mailto:${email}`} className="font-semibold text-accent-hi hover:underline">
      {children ?? email}
    </a>
  );
}

type Confirm = { kind: "change"; preview: ChangePreview } | { kind: "cancel" };

export function PlanTab() {
  const plan = usePlanDetails();
  const router = useRouter();
  const params = useSearchParams();
  const checkoutStatus = params.get("status");
  const returning =
    params.has("subscription_id") && (checkoutStatus === null || ["active", "succeeded"].includes(checkoutStatus));
  const paid = plan.data ? plan.data.current.plan !== "free" : false;
  const packReturn =
    params.has("payment_id") &&
    !params.has("subscription_id") &&
    (checkoutStatus === null || checkoutStatus === "succeeded");
  const [tries, setTries] = useState(0);
  const [packTries, setPackTries] = useState(0);
  const [period, setPeriod] = useState<BillingPeriod | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<Confirm | null>(null);

  const refreshPlan = plan.refresh;
  const waiting = returning && !paid && tries < CONFIRM_TRIES;

  useEffect(() => {
    if (!waiting) return;
    const timer = setTimeout(() => {
      setTries((n) => n + 1);
      void refreshPlan();
    }, CONFIRM_POLL_MS);
    return () => clearTimeout(timer);
  }, [waiting, tries, refreshPlan]);

  const packWaiting = packReturn && packTries < PACK_TRIES;

  useEffect(() => {
    if (!packReturn) return;
    if (!packWaiting) {
      router.replace(PLAN_HREF, { scroll: false });
      return;
    }
    const timer = setTimeout(() => {
      setPackTries((n) => n + 1);
      void refreshPlan();
    }, CONFIRM_POLL_MS);
    return () => clearTimeout(timer);
  }, [packReturn, packWaiting, packTries, refreshPlan, router]);

  useEffect(() => {
    if (!returning || !paid) return;
    router.replace(PLAN_HREF, { scroll: false });
    router.refresh();
  }, [returning, paid, router]);

  if (plan.error && !plan.data) return <p className="text-sm text-bad">{plan.error}</p>;
  if (!plan.data) return <Spinner className="py-8" />;

  const data: Plan = plan.data;
  const { current } = data;
  const email = data.contactEmail || CONTACT_EMAIL;
  const shownPeriod: BillingPeriod = period ?? current.period ?? "monthly";
  const currentOffer = offerOf(data, current.plan);
  const scheduledOffer = offerOf(data, current.scheduledPlan);
  const endDay = longDay(current.currentPeriodEnd);
  const failed = current.status === "on_hold" || current.status === "past_due";
  const plans = [...data.plans].sort((a, b) => a.rank - b.rank);

  const run = async (key: string, work: () => Promise<unknown>, fallback: string) => {
    setBusy(key);
    setError(null);
    try {
      await work();
      await refreshPlan();
      router.refresh();
      return true;
    } catch (e) {
      setError(message(e, fallback));
      return false;
    } finally {
      setBusy(null);
    }
  };

  const go = async (key: string, work: () => Promise<string>, fallback: string) => {
    setBusy(key);
    setError(null);
    try {
      window.location.assign(await work());
    } catch (e) {
      setError(message(e, fallback));
      setBusy(null);
    }
  };

  const choose = async (offer: PlanOffer) => {
    if (!paid || !plan.data?.current.billed) {
      await go(
        `pick:${offer.key}`,
        async () => (await startCheckout(offer.key, shownPeriod)).checkoutUrl,
        "Meelu could not start the checkout. Try again.",
      );
      return;
    }
    setBusy(`pick:${offer.key}`);
    setError(null);
    try {
      setConfirm({ kind: "change", preview: await previewChange(offer.key, shownPeriod) });
    } catch (e) {
      setError(message(e, "Meelu could not work out the price. Try again."));
    } finally {
      setBusy(null);
    }
  };

  const billingButton = data.portalAvailable && (
    <Button
      variant="outline"
      disabled={busy !== null}
      onClick={() =>
        void go("portal", async () => (await openPortal()).url, "Meelu could not open the billing page. Try again.")
      }
    >
      {busy === "portal" && <Loader2 size={14} className="animate-spin" />}
      Manage billing
    </Button>
  );

  return (
    <div className="flex flex-col gap-4">
      {waiting && (
        <Notice tone="info">
          <Loader2 size={15} className="shrink-0 animate-spin text-accent" />
          <span>Meelu is confirming your payment, and this page updates when it is done.</span>
        </Notice>
      )}
      {packWaiting && (
        <Notice tone="info">
          <Loader2 size={15} className="shrink-0 animate-spin text-accent" />
          <span>Meelu is adding the credits you bought, and your balance updates in a few seconds.</span>
        </Notice>
      )}
      {failed && (
        <Notice tone="bad">
          <span className="min-w-0 flex-1">
            Your last payment failed, so please update your payment method to keep your plan.
          </span>
          {billingButton}
        </Notice>
      )}
      {current.cancelAtPeriodEnd && (
        <Notice tone="warn">
          <span className="min-w-0 flex-1">Your plan ends on {endDay}, and then you move to Free.</span>
          <Button
            disabled={busy !== null}
            onClick={() => void run("resume", resumePlan, "Meelu could not resume your plan. Try again.")}
          >
            {busy === "resume" && <Loader2 size={14} className="animate-spin" />}
            Resume my plan
          </Button>
        </Notice>
      )}
      {current.scheduledPlan && !current.cancelAtPeriodEnd && (
        <Notice tone="info">
          <span className="min-w-0 flex-1">
            Your plan changes to {scheduledOffer?.name ?? current.scheduledPlan}
            {current.scheduledPeriod ? `, billed ${current.scheduledPeriod},` : ""} on {endDay}.
          </span>
          <Button
            variant="outline"
            disabled={busy !== null}
            onClick={() =>
              void run("keep", dropScheduledChange, "Meelu could not keep your current plan. Try again.")
            }
          >
            {busy === "keep" && <Loader2 size={14} className="animate-spin" />}
            Keep my current plan
          </Button>
        </Notice>
      )}

      <Card className="flex flex-col gap-5 p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="text-xs font-semibold text-faint">Your plan</div>
            <div className="mt-1 font-display text-2xl font-bold text-ink">
              {currentOffer?.name ?? current.plan}
              {current.period && (
                <span className="ml-2 text-sm font-medium text-sub">billed {current.period}</span>
              )}
            </div>
            {paid && !current.cancelAtPeriodEnd && (
              <p className="mt-1 text-sm text-sub">
                {current.renewalCents !== null
                  ? `It renews on ${endDay} for ${dollars(current.renewalCents)}.`
                  : `It renews on ${endDay}.`}
              </p>
            )}
          </div>
          {!failed && <div className="flex flex-wrap gap-2">{billingButton}</div>}
        </div>

      </Card>

      {paid ? (
        <CreditsCard plan={data} onError={setError} />
      ) : (
        <p className="text-sm text-sub">
          Paid plans include credits every month, which pay for the AI writing, chat and SEO data Meelu uses for you.
        </p>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-display text-lg font-bold text-ink">Plans</h2>
        <PeriodToggle period={shownPeriod} onChange={setPeriod} />
      </div>
      {!paid && !data.checkoutAvailable && (
        <p className="text-sm text-sub">
          Checkout is not open right now, so write to <Mail email={email} /> if you want to subscribe.
        </p>
      )}
      {error && <p className="text-sm text-bad">{error}</p>}
      <div className="grid gap-3 [grid-template-columns:repeat(auto-fit,minmax(220px,1fr))]">
        {plans.map((offer) => (
          <PlanCard
            key={offer.key}
            offer={offer}
            period={shownPeriod}
            action={
              <PlanAction
                offer={offer}
                period={shownPeriod}
                plan={data}
                busy={busy}
                onChoose={() => void choose(offer)}
                onFree={() => setConfirm({ kind: "cancel" })}
              />
            }
          />
        ))}
      </div>
      <p className="text-[13px] text-faint">
        You have {data.siteCount} of {data.maxSites} {data.maxSites === 1 ? "website" : "websites"} on this plan.
      </p>

      {paid && !current.cancelAtPeriodEnd && (
        <div className="border-t border-edge pt-4">
          <Button variant="ghost" className="text-bad hover:text-bad" onClick={() => setConfirm({ kind: "cancel" })}>
            Cancel plan
          </Button>
        </div>
      )}

      <Dialog
        open={confirm !== null}
        onClose={() => setConfirm(null)}
        title={
          confirm?.kind === "change"
            ? `Move to ${offerOf(data, confirm.preview.plan)?.name ?? confirm.preview.plan}?`
            : "Cancel your plan?"
        }
        actions={
          <>
            <Button variant="ghost" onClick={() => setConfirm(null)} disabled={busy !== null}>
              Keep my plan
            </Button>
            <Button
              variant={confirm?.kind === "cancel" ? "danger" : "primary"}
              disabled={busy !== null}
              onClick={async () => {
                if (!confirm) return;
                const done =
                  confirm.kind === "change"
                    ? await run(
                        "change",
                        () => changePlan(confirm.preview.plan, confirm.preview.period),
                        "Meelu could not change your plan. Try again.",
                      )
                    : await run("cancel", cancelPlan, "Meelu could not cancel your plan. Try again.");
                if (done) setConfirm(null);
              }}
            >
              {busy !== null && <Loader2 size={14} className="animate-spin" />}
              {confirm?.kind === "cancel"
                ? "Cancel plan"
                : confirm?.preview.timing === "now"
                  ? `Pay ${dollars(confirm.preview.chargeTodayCents)}`
                  : "Change at renewal"}
            </Button>
          </>
        }
      >
        {confirm?.kind === "change"
          ? confirm.preview.timing === "now"
            ? `You pay ${dollars(confirm.preview.chargeTodayCents)} today and your new limits start now. After that, it renews at ${dollars(confirm.preview.renewalCents)} per ${PERIOD_WORD[confirm.preview.period]}.`
            : `Your plan changes to ${offerOf(data, confirm.preview.plan)?.name ?? confirm.preview.plan} on ${longDay(confirm.preview.effectiveAt)}, and nothing is charged today.`
          : `Your plan stays on until ${endDay}, and then you move to Free.`}
        {error && <p className="mt-2 text-bad">{error}</p>}
      </Dialog>
    </div>
  );
}

function PeriodToggle({ period, onChange }: { period: BillingPeriod; onChange: (p: BillingPeriod) => void }) {
  return (
    <div role="radiogroup" aria-label="Billing period" className="inline-flex rounded-[10px] border border-edge2 bg-panel2 p-1">
      {(["monthly", "yearly"] as const).map((p) => (
        <button
          key={p}
          type="button"
          role="radio"
          aria-checked={period === p}
          onClick={() => onChange(p)}
          className={cn(
            "min-h-9 cursor-pointer rounded-lg px-4 text-sm font-semibold transition-colors",
            period === p ? "bg-panel text-ink shadow-sm" : "text-sub hover:text-ink",
          )}
        >
          {p === "monthly" ? "Monthly" : "Yearly"}
        </button>
      ))}
    </div>
  );
}

function PlanCard({ offer, period, action }: { offer: PlanOffer; period: BillingPeriod; action: ReactNode }) {
  const saving = offer.monthlyCents * 12 - offer.yearlyCents;
  const withCredits = offer.monthlyCredits > 0;
  const facts = [
    `${count(offer.maxSites)} ${offer.maxSites === 1 ? "website" : "websites"}`,
    `${count(offer.pagesPerSite)} pages per website`,
    ...(withCredits
      ? [
          `${count(offer.monthlyCredits)} credits a month`,
          `Unused credits carry over, up to ${count(offer.rolloverCredits)}`,
          includedText(offer),
        ]
      : ["A Technical SEO audit of your site", "Write your pages by hand"]),
  ];
  return (
    <div className="flex flex-col gap-3 rounded-2xl border border-edge bg-panel p-4">
      <div>
        <div className="font-bold text-ink">{offer.name}</div>
        <div className="mt-1 font-display text-2xl font-bold text-ink tabular-nums">
          {dollars(priceOf(offer, period))}{" "}
          <span className="text-sm font-medium text-sub">per {PERIOD_WORD[period]}</span>
        </div>
        {period === "yearly" && saving > 0 && (
          <div className="text-xs font-semibold text-good">You save {dollars(saving)} a year</div>
        )}
      </div>
      <ul className="flex flex-col gap-1.5 text-[13px] text-sub">
        {facts.map((f) => (
          <li key={f} className="flex items-start gap-2">
            <Check size={13} className="mt-0.5 shrink-0 text-good" />
            {f}
          </li>
        ))}
      </ul>
      <div className="mt-auto pt-1">{action}</div>
    </div>
  );
}

function PlanAction({
  offer,
  period,
  plan,
  busy,
  onChoose,
  onFree,
}: {
  offer: PlanOffer;
  period: BillingPeriod;
  plan: Plan;
  busy: string | null;
  onChoose: () => void;
  onFree: () => void;
}) {
  const { current } = plan;
  const paid = current.plan !== "free";
  const here = current.plan === offer.key && (offer.key === "free" || current.period === period);
  const scheduled =
    (current.scheduledPlan === offer.key && current.scheduledPeriod === period) ||
    (offer.key === "free" && current.cancelAtPeriodEnd);
  const full = "w-full";

  if (here) {
    return (
      <Button variant="outline" disabled className={full}>
        Current plan
      </Button>
    );
  }
  if (scheduled) {
    return (
      <Button variant="outline" disabled className={full}>
        Starts on {longDay(current.currentPeriodEnd)}
      </Button>
    );
  }
  if (offer.key === "free") {
    return (
      <Button variant="ghost" disabled={busy !== null || current.cancelAtPeriodEnd} onClick={onFree} className={full}>
        Downgrade
      </Button>
    );
  }
  const currentRank = plan.plans.find((p) => p.key === current.plan)?.rank ?? 0;
  const upgrade =
    !paid ||
    offer.rank > currentRank ||
    (offer.rank === currentRank && current.period === "monthly" && period === "yearly");
  return (
    <Button
      variant={upgrade ? "primary" : "outline"}
      disabled={busy !== null || (!paid && !plan.checkoutAvailable) || current.cancelAtPeriodEnd}
      onClick={onChoose}
      className={full}
    >
      {busy === `pick:${offer.key}` && <Loader2 size={14} className="animate-spin" />}
      {upgrade ? "Upgrade" : "Downgrade"}
    </Button>
  );
}
