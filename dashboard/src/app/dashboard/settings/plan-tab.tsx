"use client";

import Link from "next/link";
import { Coins } from "lucide-react";
import { Card, Spinner } from "@/components/ui";
import { useCredits } from "@/lib/use-credits";

export function PlanTab() {
  const { data, error } = useCredits();
  if (error) return <p className="text-sm text-bad">{error}</p>;
  if (!data) return <Spinner className="py-8" />;
  return (
    <Card className="flex flex-col gap-4 p-6">
      <div className="flex items-center gap-3">
        <span className="rounded-xl bg-accent-soft p-2.5">
          <Coins size={18} className="text-accent" />
        </span>
        <div>
          <div className="text-xs font-semibold text-faint">Credit balance</div>
          <div className="font-display text-2xl font-bold text-ink">
            {data.billingEnabled ? `$${data.balanceUsd.toFixed(2)}` : "Not charged on this server"}
          </div>
        </div>
      </div>
      <p className="max-w-2xl text-sub">
        Your websites, AI use and search data are paid from this balance at cost. Data Meelu already has
        is free. When you use your own AI key, that AI use is not charged here.
      </p>
      <Link
        href="/dashboard/settings/credits"
        className="inline-flex min-h-10 items-center self-start rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi"
      >
        Add credits and see payments
      </Link>
    </Card>
  );
}
