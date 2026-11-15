"use client";

import Link from "next/link";
import { Sparkles } from "lucide-react";
import { PLAN_HREF } from "@/features/plan/plan";
import { cn } from "@/lib/utils";

export function WriterUpgrade({ className }: { className?: string }) {
  return (
    <p className={cn("inline-flex flex-wrap items-center gap-1.5 text-sm text-sub", className)}>
      <Sparkles size={14} className="shrink-0 text-accent" aria-hidden />
      Meelu can write and edit pages for you on a paid plan.
      <Link href={PLAN_HREF} className="font-semibold text-accent-hi hover:underline">
        Upgrade
      </Link>
    </p>
  );
}
