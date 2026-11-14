"use client";

import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/utils";

export function ViewTile({
  label,
  value,
  sub,
  hint,
  selected,
  tone,
  onClick,
}: {
  label: ReactNode;
  value: ReactNode;
  sub?: ReactNode;
  hint?: ReactNode;
  selected?: boolean;
  tone?: "good" | "warn" | "bad" | "accent" | "neutral";
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={selected}
      className={cn(
        "flex w-full flex-col gap-1 rounded-2xl border bg-panel p-[18px] text-left transition-colors cursor-pointer",
        selected ? "border-accent shadow-[0_0_0_3px_#eef2ff]" : "border-edge hover:border-edge2",
      )}
    >
      <span className="flex items-center justify-between gap-2 text-[13px] font-semibold text-sub">
        <span>{label}</span>
        <span className="text-xs font-semibold text-accent-hi">{hint ?? (selected ? "Open" : "View →")}</span>
      </span>
      <span className="font-display text-[28px] font-bold leading-tight text-ink">{value}</span>
      {sub && (
        <span
          className={cn(
            "text-[13px]",
            tone === "good"
              ? "text-good"
              : tone === "warn"
                ? "text-warn"
                : tone === "bad"
                  ? "text-bad"
                  : tone === "accent"
                    ? "text-accent-hi"
                    : "text-faint",
          )}
        >
          {sub}
        </span>
      )}
    </button>
  );
}

export function ViewPanel({
  title,
  subtitle,
  actions,
  onClose,
  closeLabel = "Close",
  children,
}: {
  title: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  onClose: () => void;
  closeLabel?: string;
  children: ReactNode;
}) {
  return (
    <section className="rounded-2xl border border-edge bg-panel p-5">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="font-display text-lg font-bold text-ink">{title}</h2>
          {subtitle && <p className="mt-0.5 text-[13px] text-sub">{subtitle}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {actions}
          <button
            type="button"
            onClick={onClose}
            className="inline-flex min-h-9 items-center rounded-[10px] border border-edge2 bg-panel px-3.5 text-[13px] font-semibold text-ink hover:bg-panel2 cursor-pointer"
          >
            {closeLabel}
          </button>
        </div>
      </div>
      {children}
    </section>
  );
}

export function Section({
  title,
  aside,
  children,
  className,
}: {
  title: ReactNode;
  aside?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={cn("flex flex-col gap-3", className)}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-display text-lg font-bold text-ink">{title}</h2>
        {aside && <span className="text-[13px] text-faint">{aside}</span>}
      </div>
      {children}
    </section>
  );
}

export function PlainButton({
  variant = "secondary",
  className,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" }) {
  return (
    <button
      type="button"
      {...rest}
      className={cn(
        "inline-flex min-h-9 items-center justify-center gap-1.5 rounded-[10px] px-3.5 text-[13px] font-semibold transition-colors cursor-pointer disabled:cursor-default disabled:opacity-50",
        variant === "primary"
          ? "bg-accent text-white hover:bg-accent-hi"
          : variant === "secondary"
            ? "border border-edge2 bg-panel text-ink hover:bg-panel2"
            : "text-sub hover:bg-panel2",
        className,
      )}
    />
  );
}
