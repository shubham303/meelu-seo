"use client";

import { createContext, useContext, useEffect, useRef, useState } from "react";
import type { CSSProperties } from "react";
import { LogoMark } from "@/components/logo";
import "./feature.css";

type Timeline = { step: number; last: number; still: boolean };

const TimelineContext = createContext<Timeline>({ step: 0, last: 0, still: false });

export function useStep() {
  return useContext(TimelineContext);
}

function usePrefersReducedMotion() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReduced(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  return reduced;
}

function useInView<T extends Element>(initial: boolean) {
  const ref = useRef<T>(null);
  const [inView, setInView] = useState(initial);
  const [seen, setSeen] = useState(initial);
  useEffect(() => {
    const node = ref.current;
    if (!node) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        setInView(entry.isIntersecting);
        if (entry.isIntersecting) setSeen(true);
      },
      { threshold: 0.15 },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  return [ref, inView, seen] as const;
}

export function DemoStage({
  label,
  steps,
  stepMs = 1000,
  hold = 3,
  height = "h-[480px]",
  lines,
  restFinal = false,
  children,
}: {
  restFinal?: boolean;
  label: string;
  steps: number;
  stepMs?: number;
  hold?: number;
  height?: string;
  lines: { from: number; text: string }[];
  children: React.ReactNode;
}) {
  const last = steps - 1;
  const [tick, setTick] = useState(0);
  const [userPaused, setUserPaused] = useState(false);
  const reduced = usePrefersReducedMotion();
  const [ref, inView, started] = useInView<HTMLDivElement>(!restFinal);
  const still = reduced;
  const paused = userPaused || reduced || !inView || !started;

  useEffect(() => {
    if (paused) return;
    const timer = setTimeout(() => setTick((t) => (t + 1) % (steps + hold)), stepMs);
    return () => clearTimeout(timer);
  }, [tick, paused, steps, hold, stepMs]);

  const step = still || !started ? last : Math.min(tick, last);
  const resetting = !still && started && tick === 0;
  const line = [...lines].reverse().find((l) => step >= l.from) ?? lines[0];

  return (
    <TimelineContext.Provider value={{ step, last, still }}>
      <div ref={ref} className="w-full max-w-[540px]">
        <div
          className={`ft-stage relative ${height} overflow-hidden rounded-[22px] border border-[#e0e7ff] shadow-[0_40px_90px_rgba(19,17,46,0.16)] ${resetting ? "ft-reset" : ""} ${userPaused ? "ft-paused" : ""}`}
          style={{ background: "linear-gradient(160deg, #ffffff 0%, #f5f7ff 60%, #eef2ff 100%)" }}
        >
          <div className="ft-blob" style={{ width: 220, height: 220, background: "#c7d2fe", top: -60, right: -40 }} />
          <div className="ft-blob" style={{ width: 180, height: 180, background: "#fde68a", bottom: -70, left: -40, animationDelay: "-6s" }} />
          <div role="img" aria-label={label} className="absolute inset-[14px_14px_62px] sm:inset-[18px_18px_64px]">
            {children}
          </div>
          <div className="absolute inset-x-3 bottom-3 flex h-10 items-center gap-2.5 rounded-xl bg-[rgba(19,17,46,0.92)] pl-3 pr-1.5 text-[13px] text-[#e0e7ff]">
            <div className="flex size-6 flex-none items-center justify-center">
              <LogoMark size={16} tone="dark" />
            </div>
            <span className="ft-pulse size-2 flex-none rounded-full bg-[#34d399]" />
            <span key={line.text} className="ft-line min-w-0 flex-1 truncate" aria-hidden>
              {line.text}
            </span>
            <button
              type="button"
              onClick={() => setUserPaused(!userPaused)}
              disabled={reduced}
              aria-label={userPaused || reduced ? "Play animation" : "Pause animation"}
              title={userPaused || reduced ? "Play" : "Pause"}
              className="flex size-8 flex-none cursor-pointer items-center justify-center rounded-lg text-[#c7d2fe] hover:bg-white/10 disabled:cursor-default disabled:opacity-40"
            >
              {userPaused || reduced ? (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
                  <path d="M7 5l12 7-12 7z" />
                </svg>
              ) : (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
                  <rect x="6" y="5" width="4" height="14" rx="1" />
                  <rect x="14" y="5" width="4" height="14" rx="1" />
                </svg>
              )}
            </button>
          </div>
        </div>
        <p className="mt-3 text-center text-xs text-faint">Illustration with example data.</p>
      </div>
    </TimelineContext.Provider>
  );
}

type Motion = "rise" | "pop" | "slide" | "fade";

export function At({
  s,
  until,
  motion = "rise",
  className = "",
  style,
  children,
}: {
  s: number;
  until?: number;
  motion?: Motion;
  className?: string;
  style?: CSSProperties;
  children?: React.ReactNode;
}) {
  const { step } = useStep();
  const on = step >= s && (until === undefined || step < until);
  return (
    <div data-on={on} className={`ft-at ft-${motion} ${className}`} style={style}>
      {children}
    </div>
  );
}

export function useOn(s: number) {
  const { step } = useStep();
  return step >= s;
}

export function Count({
  s,
  from = 0,
  to,
  ms = 1200,
  prefix = "",
  suffix = "",
}: {
  s: number;
  from?: number;
  to: number;
  ms?: number;
  prefix?: string;
  suffix?: string;
}) {
  const { step, still } = useStep();
  const on = step >= s;
  const [value, setValue] = useState(from);

  useEffect(() => {
    if (!on || still) return;
    let frame = 0;
    const start = performance.now();
    const run = (now: number) => {
      const p = Math.min(1, (now - start) / ms);
      const eased = 1 - Math.pow(1 - p, 3);
      setValue(Math.round(from + (to - from) * eased));
      if (p < 1) frame = requestAnimationFrame(run);
    };
    frame = requestAnimationFrame(run);
    return () => cancelAnimationFrame(frame);
  }, [on, still, from, to, ms]);

  const shown = still ? to : on ? value : from;
  return (
    <span className="tabular-nums">
      {prefix}
      {shown.toLocaleString("en-US")}
      {suffix}
    </span>
  );
}

export function Typed({ s, text, ms = 1600, className = "" }: { s: number; text: string; ms?: number; className?: string }) {
  const { step, still } = useStep();
  const on = step >= s;
  const [n, setN] = useState(0);

  useEffect(() => {
    if (!on || still) return;
    let frame = 0;
    const start = performance.now();
    const run = (now: number) => {
      const p = Math.min(1, (now - start) / ms);
      setN(Math.round(text.length * p));
      if (p < 1) frame = requestAnimationFrame(run);
    };
    frame = requestAnimationFrame(run);
    return () => cancelAnimationFrame(frame);
  }, [on, still, text, ms]);

  const shown = still ? text.length : on ? n : 0;
  const typing = on && !still && shown < text.length;
  return (
    <span className={className}>
      {text.slice(0, shown)}
      {typing ? <span className="ft-caret" /> : null}
      <span className="invisible">{text.slice(shown)}</span>
    </span>
  );
}

export function Draw({
  s,
  d,
  stroke,
  width = 3,
  ms = 1400,
  dashed = false,
}: {
  s: number;
  d: string;
  stroke: string;
  width?: number;
  ms?: number;
  dashed?: boolean;
}) {
  const on = useOn(s);
  return (
    <path
      d={d}
      fill="none"
      stroke={stroke}
      strokeWidth={width}
      strokeLinecap="round"
      strokeLinejoin="round"
      pathLength={1}
      className="ft-draw"
      data-on={on}
      style={{ transitionDuration: `${ms}ms`, strokeDasharray: dashed ? undefined : 1 }}
    />
  );
}

export function Cursor({ s, x, y, from = { x: 140, y: 90 } }: { s: number; x: number; y: number; from?: { x: number; y: number } }) {
  const { step, still } = useStep();
  if (still) return null;
  const phase = step < s - 1 ? "away" : step === s - 1 ? "move" : step === s ? "press" : "gone";
  const transform =
    phase === "away"
      ? `translate(${x + from.x}px, ${y + from.y}px)`
      : phase === "press"
        ? `translate(${x}px, ${y}px) scale(0.86)`
        : `translate(${x}px, ${y}px)`;
  return (
    <span
      className="ft-cursor"
      style={{ transform, opacity: phase === "away" || phase === "gone" ? 0 : 1 }}
    >
      <svg width="30" height="30" viewBox="0 0 24 24" fill="#fff" stroke="#0f172a" strokeWidth="1.4">
        <path d="M9 11V5.5a1.5 1.5 0 0 1 3 0V10m0-.5V4.5a1.5 1.5 0 0 1 3 0V10m0-.5v-3a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-1.2a6 6 0 0 1-4.6-2.2L3.6 15.3a1.5 1.5 0 0 1 2.3-1.9L9 16V11z" />
      </svg>
    </span>
  );
}

export function Glass({ className = "", children, style }: { className?: string; children: React.ReactNode; style?: CSSProperties }) {
  return (
    <div className={`ft-glass ${className}`} style={style}>
      {children}
    </div>
  );
}
