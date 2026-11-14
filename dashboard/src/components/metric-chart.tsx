"use client";

import { useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";

export interface ChartSeries {
  name: string;
  color: string;
  values: (number | null)[];
  dashed?: boolean;
}

export interface ChartMarker {
  index: number;
  color: string;
  label: string;
}

interface Period {
  days: number;
  label: string;
  phrase: string;
}

const PERIODS: Period[] = [
  { days: 28, label: "28 days", phrase: "last 28 days" },
  { days: 90, label: "3 months", phrase: "last 3 months" },
  { days: 180, label: "6 months", phrase: "last 6 months" },
  { days: 480, label: "16 months", phrase: "last 16 months" },
];

export const MAX_HISTORY_DAYS = 480;

export function periodOf(days: number): Period {
  return PERIODS.find((p) => p.days === days) ?? PERIODS[0];
}

export function PeriodPicker({ value, onChange }: { value: number; onChange: (days: number) => void }) {
  return (
    <div role="group" aria-label="Period" className="inline-flex rounded-[10px] bg-panel2 p-[3px]">
      {PERIODS.map((p) => (
        <button
          key={p.days}
          type="button"
          aria-pressed={value === p.days}
          onClick={() => onChange(p.days)}
          className={cn(
            "min-h-[34px] rounded-lg px-3 text-[13px] font-semibold transition-colors cursor-pointer",
            value === p.days ? "bg-panel text-ink shadow-[0_1px_2px_rgba(15,23,42,.1)]" : "text-sub hover:text-ink",
          )}
        >
          {p.label}
        </button>
      ))}
    </div>
  );
}

export function MetricTile({
  label,
  color,
  value,
  delta,
  good,
  active,
  onClick,
  href,
}: {
  label: string;
  color: string;
  value: string;
  delta: string | null;
  good: boolean | null;
  active?: boolean;
  onClick?: () => void;
  href?: string;
}) {
  const body = (
    <>
      <div className="flex items-center gap-1.5 text-xs text-faint">
        <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: color }} aria-hidden />
        {label}
      </div>
      <div className="font-display text-2xl font-bold text-ink">{value}</div>
      <div
        className={cn(
          "text-xs font-semibold",
          good === null ? "text-faint" : good ? "text-good" : "text-bad",
        )}
      >
        {delta ?? "nothing to compare yet"}
      </div>
    </>
  );
  const cls = cn(
    "flex flex-col gap-0.5 rounded-xl border bg-panel px-3.5 py-3 text-left transition-colors",
    active ? "border-accent shadow-[0_0_0_3px_#eef2ff]" : "border-edge hover:border-edge2",
  );
  if (href) {
    return (
      <a href={href} className={cls}>
        {body}
      </a>
    );
  }
  return (
    <button type="button" aria-pressed={active} onClick={onClick} className={cn(cls, "cursor-pointer")}>
      {body}
    </button>
  );
}

export function ChartLegend({ items }: { items: { label: ReactNode; color: string; dashed?: boolean }[] }) {
  return (
    <span className="flex flex-wrap gap-3.5">
      {items.map((it, i) => (
        <span key={i} className="flex items-center gap-1.5">
          <span
            className="w-4"
            style={{ borderTop: it.dashed ? `2px dashed ${it.color}` : `3px solid ${it.color}` }}
            aria-hidden
          />
          {it.label}
        </span>
      ))}
    </span>
  );
}

const W = 920;
const H = 260;
const PAD = { l: 48, r: 16, t: 12, b: 26 };

function niceTicks(max: number): { top: number; ticks: number[] } {
  const raw = max / 4;
  const mag = 10 ** Math.floor(Math.log10(raw || 1));
  const step = [1, 2, 2.5, 5, 10].map((s) => s * mag).find((s) => s >= raw) ?? mag * 10;
  const top = Math.ceil(max / step) * step || 1;
  const ticks: number[] = [];
  for (let v = 0; v <= top + 1e-9; v += step) ticks.push(v);
  return { top, ticks };
}

function dayLabel(day: string): string {
  return new Date(`${day}T00:00:00Z`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

export function LineChart({
  labels,
  series,
  format,
  invert = false,
  markers = [],
}: {
  labels: string[];
  series: ChartSeries[];
  format: (v: number) => string;
  invert?: boolean;
  markers?: ChartMarker[];
}) {
  const [hover, setHover] = useState<number | null>(null);

  const n = labels.length;
  const max = Math.max(1e-9, ...series.flatMap((s) => s.values.filter((v): v is number => v != null)));
  const { top, ticks } = niceTicks(max * 1.05);
  const iw = W - PAD.l - PAD.r;
  const ih = H - PAD.t - PAD.b;
  const x = (i: number) => PAD.l + (n > 1 ? (i / (n - 1)) * iw : iw / 2);
  const y = (v: number) => {
    const f = v / top;
    return invert ? PAD.t + f * ih : PAD.t + (1 - f) * ih;
  };

  const paths = series.map((s) => {
    let d = "";
    let pen = false;
    s.values.forEach((v, i) => {
      if (v == null) {
        pen = false;
        return;
      }
      d += `${pen ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`;
      pen = true;
    });
    return d;
  });

  const lastIdx = (s: ChartSeries) => {
    for (let i = s.values.length - 1; i >= 0; i--) if (s.values[i] != null) return i;
    return -1;
  };

  const solid = series.filter((s) => !s.dashed);
  const fillIndex = solid.length === 1 ? series.indexOf(solid[0]) : -1;

  const onMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * W;
    if (px < PAD.l - 6 || px > W - PAD.r + 6) return setHover(null);
    setHover(Math.max(0, Math.min(n - 1, Math.round(((px - PAD.l) / iw) * (n - 1)))));
  };

  const tickEvery = Math.max(1, Math.round(n / 6));
  const flipTooltip = hover !== null && x(hover) > W * 0.62;
  const hoverMarkers = hover === null ? [] : markers.filter((m) => m.index === hover);

  return (
    <div className="relative">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="w-full"
        role="img"
        aria-label="Daily chart"
        onPointerMove={onMove}
        onPointerLeave={() => setHover(null)}
      >
        {ticks.map((tv) => (
          <g key={tv}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(tv)} y2={y(tv)} className="stroke-edge" strokeWidth={1} />
            <text x={PAD.l - 8} y={y(tv) + 4} textAnchor="end" className="fill-faint text-[11px]">
              {format(tv)}
            </text>
          </g>
        ))}
        <line x1={PAD.l} x2={W - PAD.r} y1={H - PAD.b} y2={H - PAD.b} className="stroke-edge2" strokeWidth={1} />
        {labels.map((day, i) =>
          i % tickEvery === 0 ? (
            <text key={day} x={x(i)} y={H - 8} textAnchor="middle" className="fill-faint text-[11px]">
              {dayLabel(day)}
            </text>
          ) : null,
        )}
        {markers.map((m) => (
          <line
            key={`${m.index}-${m.label}`}
            x1={x(m.index)}
            x2={x(m.index)}
            y1={PAD.t}
            y2={H - PAD.b}
            stroke={m.color}
            strokeWidth={1.5}
            strokeDasharray="4 4"
          >
            <title>{m.label}</title>
          </line>
        ))}
        {fillIndex >= 0 && paths[fillIndex] && (
          <path
            d={`${paths[fillIndex]}L${x(lastIdx(series[fillIndex])).toFixed(1)} ${invert ? PAD.t : H - PAD.b}L${x(0).toFixed(1)} ${invert ? PAD.t : H - PAD.b}Z`}
            fill={series[fillIndex].color}
            opacity={0.08}
          />
        )}
        {series.map((s, k) => (
          <path
            key={s.name}
            d={paths[k]}
            fill="none"
            stroke={s.color}
            strokeWidth={s.dashed ? 1.5 : 2}
            strokeDasharray={s.dashed ? "5 5" : undefined}
            strokeLinejoin="round"
            strokeLinecap="round"
          />
        ))}
        {hover !== null && (
          <g>
            <line x1={x(hover)} x2={x(hover)} y1={PAD.t} y2={H - PAD.b} className="stroke-edge2" strokeWidth={1} />
            {series.map((s) => {
              const v = s.values[hover];
              if (v === null || v === undefined) return null;
              return (
                <circle key={s.name} cx={x(hover)} cy={y(v)} r={4} fill={s.color} className="stroke-panel" strokeWidth={2} />
              );
            })}
          </g>
        )}
      </svg>
      {hover !== null && labels[hover] && (
        <div
          className="pointer-events-none absolute top-6 z-10 min-w-[160px] max-w-[300px] rounded-lg border border-edge bg-panel p-2.5 shadow-lg"
          style={{
            left: `${((x(hover) / W) * 100).toFixed(2)}%`,
            transform: flipTooltip ? "translateX(calc(-100% - 14px))" : "translateX(14px)",
          }}
        >
          <p className="mb-1 text-[11px] text-faint">{dayLabel(labels[hover])}</p>
          {series.map((s) => {
            const v = s.values[hover];
            return (
              <div key={s.name} className="mt-0.5 flex items-center gap-2 text-xs">
                <span
                  className="w-3.5 shrink-0"
                  style={{ borderTop: s.dashed ? `2px dashed ${s.color}` : `3px solid ${s.color}` }}
                />
                <span className="font-semibold tabular-nums text-ink">
                  {v === null || v === undefined ? "—" : format(v)}
                </span>
                <span className="truncate text-sub">{s.name}</span>
              </div>
            );
          })}
          {hoverMarkers.map((m) => (
            <p key={m.label} className="mt-1.5 border-t border-edge pt-1.5 text-xs text-sub">
              {m.label}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}
