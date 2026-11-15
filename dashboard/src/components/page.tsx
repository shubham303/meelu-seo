"use client";

import type { ReactNode } from "react";
import { Sparkles } from "lucide-react";
import { useAgentTasks } from "@/app/dashboard/agent-tasks";
import { LogoMark } from "@/components/logo";
import type { PromptChip } from "@/features/prompt-chips/lib";
import { cn } from "@/lib/utils";
import { usePlan } from "@/features/plan/plan";

interface AskMeeluOptions {
  askAction: string;
  askTitle?: string;
  askChips?: PromptChip[];
  askHint?: string;
  autoStart?: string;
  taskKey?: string;
}

export function useAskMeelu() {
  const { launchTask, findTask, openTask } = useAgentTasks();
  return ({ askAction, askTitle, askChips, askHint, autoStart, taskKey }: AskMeeluOptions) => {
    const existing = taskKey ? findTask(taskKey) : null;
    if (existing) {
      openTask(existing);
      return existing;
    }
    return launchTask({
      key: taskKey,
      title: askTitle ?? "Ask Meelu",
      endpoint: `/api/agent/${askAction}`,
      emptyHint: askHint ?? "Ask about this page, or say what you want done.",
      suggestions: askChips,
      draft: {},
      autoStart,
    });
  };
}

export function AskMeeluButton({
  label = "Ask Meelu",
  variant = "primary",
  className,
  ...options
}: AskMeeluOptions & { label?: string; variant?: "primary" | "secondary"; className?: string }) {
  const ask = useAskMeelu();
  const { canAsk } = usePlan();
  if (!canAsk(`/api/agent/${options.askAction}`)) return null;
  return (
    <button
      type="button"
      onClick={() => ask(options)}
      className={cn(
        "inline-flex min-h-10 items-center justify-center gap-2 rounded-[10px] px-4 text-sm font-semibold transition-colors cursor-pointer",
        variant === "primary"
          ? "bg-accent text-white hover:bg-accent-hi"
          : "border border-edge2 bg-panel text-ink hover:bg-panel2",
        className,
      )}
    >
      <Sparkles size={16} aria-hidden />
      {label}
    </button>
  );
}

export function Page({
  title,
  subtitle,
  actions,
  askAction,
  askChips,
  askTitle,
  askHint,
  wide,
  children,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  askAction?: string;
  askChips?: PromptChip[];
  askTitle?: string;
  askHint?: string;
  wide?: boolean;
  children: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-6" data-full-bleed={wide ? "" : undefined}>
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <h1 className="font-display text-[30px] font-bold leading-tight text-ink">{title}</h1>
          {subtitle && <p className="mt-1 max-w-3xl text-[15px] text-sub">{subtitle}</p>}
        </div>
        {(actions || askAction) && (
          <div className="flex flex-wrap items-center gap-2">
            {actions}
            {askAction && (
              <AskMeeluButton
                askAction={askAction}
                askChips={askChips}
                askTitle={askTitle ?? (typeof title === "string" ? `Ask Meelu — ${title}` : "Ask Meelu")}
                askHint={askHint}
              />
            )}
          </div>
        )}
      </header>
      {children}
    </div>
  );
}

export function Chip({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 text-xs font-semibold leading-5",
        className ?? "bg-panel2 text-[#334155]",
      )}
    >
      {children}
    </span>
  );
}

export function Evidence({ value, label }: { value: ReactNode; label: ReactNode }) {
  return (
    <div className="inline-flex min-w-[110px] flex-col rounded-[10px] border border-edge bg-bg px-3 py-2">
      <b className="text-base text-ink">{value}</b>
      <span className="text-xs text-faint">{label}</span>
    </div>
  );
}

export function FilterChip({
  active,
  onClick,
  color,
  children,
}: {
  active: boolean;
  onClick: () => void;
  color?: string;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={cn(
        "inline-flex min-h-9 items-center gap-2 rounded-full border px-3.5 text-[13px] font-medium transition-colors cursor-pointer",
        active
          ? "border-accent bg-accent-soft text-accent-hi"
          : "border-edge bg-panel text-[#334155] hover:bg-panel2",
      )}
    >
      {color && <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: color }} aria-hidden />}
      {children}
    </button>
  );
}

export function MeeluAvatar({ size = 32 }: { size?: number }) {
  return (
    <div className="flex shrink-0 items-center justify-center" style={{ width: size, height: size }} aria-hidden>
      <LogoMark size={Math.round(size * 0.66)} />
    </div>
  );
}
