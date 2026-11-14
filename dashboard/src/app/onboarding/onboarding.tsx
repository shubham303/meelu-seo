"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Check } from "lucide-react";
import { siteParam } from "@/lib/after-sign-in";
import { useApi, useCurrentSite } from "@/lib/use-api";
import type { SiteProfile } from "@/lib/types";
import { cn } from "@/lib/utils";
import { SiteStep } from "./site-step";
import { ConnectStep } from "./connect-step";
import { FirstRunStep } from "./first-run-step";

export type OnboardingStep = "site" | "connect" | "first";

function StepMark({ n, label, state }: { n: number; label: string; state: "on" | "done" | "todo" }) {
  return (
    <span
      className={cn(
        "flex items-center gap-2 text-[13px] font-semibold",
        state === "on" ? "text-ink" : state === "done" ? "text-good" : "text-faint",
      )}
    >
      <b
        className={cn(
          "flex h-6 w-6 items-center justify-center rounded-full text-xs",
          state === "on" ? "bg-accent text-white" : state === "done" ? "bg-good/15 text-good" : "bg-edge text-faint",
        )}
      >
        {state === "done" ? <Check size={13} /> : n}
      </b>
      {label}
    </span>
  );
}

export function Onboarding({ step, site }: { step: OnboardingStep; site: string | null }) {
  const router = useRouter();
  const siteId = useCurrentSite();
  const { data: current } = useApi<SiteProfile>(siteId && step !== "site" ? "/api/v1/site" : null);

  const order: OnboardingStep[] = ["site", "connect", "first"];
  const at = order.indexOf(step);
  const state = (s: OnboardingStep) => (s === step ? "on" : order.indexOf(s) < at ? "done" : "todo");
  const go = (next: OnboardingStep) => router.push(`/onboarding?step=${next}`);

  return (
    <div className="flex min-h-screen flex-col bg-bg">
      <header className="flex flex-wrap items-center justify-between gap-4 px-6 py-5 sm:px-8">
        <div className="flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-accent font-display text-[15px] font-extrabold text-white">
            m
          </div>
          <span className="font-display text-xl font-extrabold text-ink">meelu</span>
        </div>
        <nav className="flex flex-wrap gap-5" aria-label="Steps">
          <StepMark n={1} label={step !== "site" && current ? current.domain : "Your website"} state={state("site")} />
          <StepMark n={2} label="Connect" state={state("connect")} />
          <StepMark n={3} label="First look" state={state("first")} />
        </nav>
      </header>
      {step === "site" && <SiteStep initialDomain={siteParam(site) ?? ""} onDone={() => go("connect")} />}
      {step === "connect" && siteId && <ConnectStep onDone={() => go("first")} />}
      {step === "first" && siteId && <FirstRunStep site={current} />}
      {step !== "site" && !siteId && (
        <main className="flex flex-1 items-center justify-center p-6">
          <p className="text-sub">
            Add your website first.{" "}
            <Link href="/onboarding" className="text-accent hover:text-accent-hi">
              Go to step 1
            </Link>
          </p>
        </main>
      )}
    </div>
  );
}
