"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { CreditCard, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui";
import { api } from "@/lib/use-api";
import { formatUsd } from "@/lib/utils";
import { bridge } from "@/components/agent/bridge";
import {
  billingBlock,
  resolveBillingBlock,
  setBillingBlock,
  subscribeToBillingBlock,
  type BillingBlock,
} from "@/lib/billing-block";

const POLL_MS = 10_000;

interface Balance {
  balanceUsd: number;
}

interface AccountBilling {
  status: "active" | "paused";
}

function usd(value: number | undefined): string | null {
  return value === undefined ? null : formatUsd(value);
}

async function resolved(block: BillingBlock): Promise<boolean> {
  if (block.code === "site_disabled") {
    const state = await api<AccountBilling>("/api/v1/credits/billing");
    return state.status === "active";
  }
  const balance = await api<Balance>("/api/v1/credits");
  return balance.balanceUsd >= (block.minimumUsd ?? 0.2);
}

export function BillingBanner() {
  const block = useSyncExternalStore(subscribeToBillingBlock, billingBlock, () => null);
  const [checking, setChecking] = useState(false);

  const check = useCallback(async () => {
    if (!block) return;
    setChecking(true);
    try {
      if (await resolved(block)) resolveBillingBlock();
    } catch {
    } finally {
      setChecking(false);
    }
  }, [block]);

  useEffect(
    () =>
      bridge()?.onBillingBlocked(({ message }) =>
        setBillingBlock({ code: "insufficient_credits", message }),
      ),
    [],
  );

  useEffect(() => {
    if (!block) return;
    const timer = setInterval(() => void check(), POLL_MS);
    return () => clearInterval(timer);
  }, [block, check]);

  if (!block) return null;

  const balance = usd(block.balanceUsd);

  return (
    <div
      role="status"
      className="border-b border-warn/30 bg-warn/10 px-8 py-3 text-sm text-ink"
    >
      <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center gap-x-4 gap-y-2">
        <CreditCard size={15} className="shrink-0 text-warn" />
        <div className="min-w-0 flex-1">
          <span className="font-medium">
            {block.code === "site_disabled"
              ? "Your websites are paused"
              : "Not enough credits"}
          </span>
          <span className="text-sub"> · {block.message}</span>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {balance && <span className="text-sub tabular-nums">Balance {balance}</span>}
          <Button size="sm" variant="ghost" onClick={() => void check()} disabled={checking}>
            <RefreshCw size={13} className={checking ? "animate-spin" : undefined} />
            Check again
          </Button>
          <Link href="/dashboard/settings/credits">
            <Button size="sm">Add credits</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
