"use client";

import { useState } from "react";
import { ArrowRight, Check } from "lucide-react";
import { signUpUrl } from "@/components/get-started";
import {
  type BillingPeriod,
  formatCount,
  formatUsd,
  planPriceCents,
  plans,
  rolloverCredits,
  websitesLabel,
} from "@/lib/plans";

const periods: { key: BillingPeriod; label: string }[] = [
  { key: "monthly", label: "Monthly" },
  { key: "yearly", label: "Yearly" },
];

export function PlanCards() {
  const [period, setPeriod] = useState<BillingPeriod>("monthly");

  return (
    <div>
      <div className="flex justify-center">
        <div
          role="radiogroup"
          aria-label="Billing period"
          className="inline-flex rounded-lg border border-edge bg-panel p-1 text-sm"
        >
          {periods.map((p) => (
            <button
              key={p.key}
              type="button"
              role="radio"
              aria-checked={period === p.key}
              onClick={() => setPeriod(p.key)}
              className={`rounded-md px-4 py-1.5 font-medium transition-colors ${
                period === p.key ? "bg-accent text-white" : "text-sub hover:text-ink"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {plans.map((plan) => {
          const free = plan.monthlyCents === 0;
          const saving = plan.monthlyCents * 12 - plan.yearlyCents;
          const limits = free
            ? [websitesLabel(plan.maxWebsites), `Up to ${formatCount(plan.pagesPerWebsite)} pages`]
            : [
                websitesLabel(plan.maxWebsites),
                `${formatCount(plan.pagesPerWebsite)} pages per website`,
                `${formatCount(plan.monthlyCredits)} credits a month`,
                `Unused credits carry over, up to ${formatCount(rolloverCredits(plan))}`,
              ];
          return (
            <div key={plan.key} className="flex flex-col rounded-2xl border border-edge bg-panel p-6">
              <h3 className="font-display text-xl tracking-tight text-ink">{plan.name}</h3>
              <p className="mt-2 min-h-10 text-sm text-sub text-pretty">{plan.summary}</p>
              <p className="mt-5 text-ink">
                <span className="font-display text-3xl font-semibold tracking-tight">
                  {formatUsd(planPriceCents(plan, period))}
                </span>{" "}
                <span className="text-sm text-sub">{period === "yearly" ? "a year" : "a month"}</span>
              </p>
              <p className="mt-1 min-h-5 text-xs text-faint">
                {free
                  ? "No card needed"
                  : period === "yearly" && saving > 0
                    ? `You save ${formatUsd(saving)} a year`
                    : ""}
              </p>
              <a
                href={signUpUrl}
                className={`mt-5 inline-flex h-11 items-center justify-center gap-2 rounded-lg px-4 text-sm font-medium transition-colors ${
                  free
                    ? "border border-edge text-ink hover:border-accent hover:text-accent"
                    : "bg-accent text-white hover:bg-accent-hi"
                }`}
              >
                {free ? "Get started" : `Start ${plan.name}`}
                <ArrowRight size={16} />
              </a>
              <ul className="mt-6 space-y-2 text-sm text-sub">
                {[...limits, ...plan.includes].map((item) => (
                  <li key={item} className="flex gap-2">
                    <Check size={16} className="mt-0.5 shrink-0 text-accent" />
                    <span className="text-pretty">{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </div>
  );
}
