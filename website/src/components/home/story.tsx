"use client";

import { useEffect, useState } from "react";
import type { CSSProperties } from "react";
import { LogoMark } from "@/components/logo";

const STEP_MS = 5500;

const steps = [
  {
    label: "Reads your site",
    title: "Meelu reads every page of your site",
    text: "It reads them the way Google does, on a computer and on a phone, and flags whatever holds each page back.",
    line: "Reading 214 pages of yourcompany.com…",
  },
  {
    label: "Checks Google",
    title: "It checks what people search on Google",
    text: "It reads your Search Console data and spots the searches where you are close to page 1.",
    line: "Checking 16 months of Google searches…",
  },
  {
    label: "You decide",
    title: "It suggests one clear next step",
    text: "It explains the reason and shows the numbers, and you pick Fix now or Discard. Nothing on your site changes without your OK.",
    line: "One suggestion ready — waiting for you",
  },
  {
    label: "You climb",
    title: "You move up on Google",
    text: "Once you put the page live, your Search Console data shows the result and Meelu tells you what changed.",
    line: "Watching your rankings every day…",
  },
];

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

export function Story() {
  const [step, setStep] = useState(0);
  const [userPaused, setUserPaused] = useState(false);
  const reduced = usePrefersReducedMotion();
  const paused = userPaused || reduced;

  useEffect(() => {
    if (paused) return;
    const timer = setTimeout(() => setStep((s) => (s + 1) % steps.length), STEP_MS);
    return () => clearTimeout(timer);
  }, [step, paused]);

  const current = steps[step];

  return (
    <div className="w-full max-w-[520px]">
      <div className="mb-3 flex gap-1.5" role="group" aria-label="How Meelu works">
        {steps.map((s, i) => (
          <button
            key={s.label}
            type="button"
            aria-current={i === step ? "step" : undefined}
            onClick={() => {
              setStep(i);
              setUserPaused(true);
            }}
            className="group min-h-10 flex-1 cursor-pointer text-left"
          >
            <div className="h-1 overflow-hidden rounded-sm bg-[#e0e7ff]">
              <div
                key={`${i}-${step}-${paused}`}
                className={`h-full bg-accent ${i < step || (i === step && paused) ? "w-full" : i === step ? "st-filling" : "w-0"}`}
              />
            </div>
            <div
              className={`mt-1.5 text-xs font-semibold group-hover:text-ink ${i === step ? "text-ink" : "text-[#94a3b8]"}`}
            >
              {i + 1}. {s.label}
            </div>
          </button>
        ))}
      </div>

      <div key={step} className="st-scene mb-3 flex min-h-16 items-start gap-3" aria-live={paused ? "polite" : "off"}>
        <div className="flex size-[34px] flex-none items-center justify-center rounded-[10px] bg-accent font-display text-base font-extrabold text-white">
          {step + 1}
        </div>
        <div className="flex-1">
          <div className="font-display text-lg font-bold text-ink">{current.title}</div>
          <div className="text-sm text-sub">{current.text}</div>
        </div>
        <button
          type="button"
          onClick={() => setUserPaused(!userPaused)}
          disabled={reduced}
          aria-label={paused ? "Play" : "Pause"}
          title={paused ? "Play" : "Pause"}
          className="flex size-9 flex-none cursor-pointer items-center justify-center rounded-[10px] border border-edge2 bg-white text-[#334155] hover:bg-panel2 disabled:cursor-default disabled:opacity-50"
        >
          {paused ? (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
              <path d="M7 5l12 7-12 7z" />
            </svg>
          ) : (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
              <rect x="6" y="5" width="4" height="14" rx="1" />
              <rect x="14" y="5" width="4" height="14" rx="1" />
            </svg>
          )}
        </button>
      </div>

      <div
        className={`st-stage relative h-[385px] overflow-hidden rounded-[22px] border border-[#e0e7ff] shadow-[0_40px_90px_rgba(19,17,46,0.16)]`}
        style={{ background: "linear-gradient(160deg, #ffffff 0%, #f5f7ff 60%, #eef2ff 100%)" }}
        aria-hidden
      >
        <div className="st-blob" style={{ width: 220, height: 220, background: "#c7d2fe", top: -60, right: -40 }} />
        <div
          className="st-blob"
          style={{ width: 180, height: 180, background: "#fde68a", bottom: -70, left: -40, animationDelay: "-6s" }}
        />
        <div key={step} className="st-scene absolute inset-[18px_18px_64px]">
          {step === 0 && <ReadScene />}
          {step === 1 && <SearchScene />}
          {step === 2 && <SuggestScene />}
          {step === 3 && <ClimbScene />}
        </div>
        <div className="absolute inset-x-3.5 bottom-3 flex h-10 items-center gap-2.5 rounded-xl bg-[rgba(19,17,46,0.92)] px-3 text-[13px] text-[#e0e7ff]">
          <div className="flex size-6 flex-none items-center justify-center">
            <LogoMark size={16} tone="dark" />
          </div>
          <span className="st-pulse size-2 flex-none rounded-full bg-[#34d399]" />
          <span key={step} className="st-line truncate">
            {current.line}
          </span>
        </div>
      </div>
    </div>
  );
}

function Pin({ top, left, color, label, delay }: { top: number; left: string; color: string; label: string; delay: string }) {
  return (
    <div className="st-pin" style={{ top, left, animationDelay: delay }}>
      <span className="st-ping" style={{ background: color, "--ping": color } as CSSProperties} />
      <span className="st-tag">{label}</span>
    </div>
  );
}

function ReadScene() {
  const rows: [string, "ok" | "bad" | "warn", string][] = [
    ["/", "ok", ".3s"],
    ["/pricing", "bad", ".9s"],
    ["/features", "ok", "1.5s"],
    ["/blog/support", "warn", "2.1s"],
    ["/integrations", "ok", "2.7s"],
    ["/legal/privacy", "warn", "3.3s"],
  ];
  const tone = { ok: "#10b981", bad: "#ef4444", warn: "#f59e0b" };
  return (
    <div className="flex h-full gap-3">
      <div className="st-glass relative flex-[1.5] overflow-hidden">
        <div className="flex items-center gap-[5px] border-b border-edge px-2.5 py-2">
          <span className="size-2 rounded-full bg-[#fca5a5]" />
          <span className="size-2 rounded-full bg-[#fcd34d]" />
          <span className="size-2 rounded-full bg-[#86efac]" />
          <span className="ml-2 rounded-[5px] bg-panel2 px-2 text-[11px] text-faint">yourcompany.com</span>
        </div>
        <div className="relative px-3.5 py-3">
          <div className="mb-3.5 flex items-center justify-between">
            <div className="h-2.5 w-[54px] rounded-[5px] bg-accent" />
            <div className="flex gap-2">
              <i className="st-bar w-[26px]" />
              <i className="st-bar w-[30px]" />
              <i className="st-bar w-[22px]" />
            </div>
          </div>
          <div className="st-bar mb-2 h-4 w-[70%] bg-edge2" />
          <div className="st-bar mb-2.5 h-4 w-1/2 bg-edge2" />
          <div className="st-bar mb-[5px] w-[85%]" />
          <div className="st-bar mb-3 w-[72%]" />
          <div className="mb-3.5 h-5 w-[70px] rounded-[7px] bg-accent" />
          <div className="grid grid-cols-3 gap-2">
            <div className="st-tile" />
            <div className="st-tile" />
            <div className="st-tile" />
          </div>
          <Pin top={30} left="55%" color="#ef4444" label="Hidden from Google" delay="1.2s" />
          <Pin top={128} left="20%" color="#f59e0b" label="Slow on phones" delay="2.1s" />
          <Pin top={76} left="50%" color="#f59e0b" label="No description" delay="3s" />
        </div>
        <div className="st-beam" />
      </div>
      <div className="st-glass flex flex-1 flex-col gap-1.5 overflow-hidden p-3">
        <div className="text-[11px] font-bold uppercase tracking-[.06em] text-faint">Pages read</div>
        <div className="font-display text-[34px] font-extrabold leading-none text-ink">
          <span className="st-count" />
        </div>
        {rows.map(([path, state, delay]) => (
          <div key={path} className="st-li" style={{ animationDelay: delay }}>
            <span style={{ background: tone[state] }}>{state === "ok" ? "✓" : "!"}</span>
            {path}
          </div>
        ))}
      </div>
    </div>
  );
}

function SearchScene() {
  const rows: [string, string, string][] = [
    ["shared inbox", "#6", "1.2s"],
    ["gmail ticketing system", "#7", "1.8s"],
    ["customer support templates", "#4", "2.1s"],
  ];
  return (
    <div className="flex h-full flex-col gap-2.5">
      <div className="st-glass px-3.5 py-3">
        <div className="mb-1 flex items-baseline justify-between">
          <b className="text-sm">Google searches for your site</b>
          <span className="text-[11px] text-faint">16 months</span>
        </div>
        <svg viewBox="0 0 440 90" width="100%" height="90">
          <defs>
            <linearGradient id="story-area" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#6366f1" stopOpacity=".35" />
              <stop offset="1" stopColor="#6366f1" stopOpacity="0" />
            </linearGradient>
          </defs>
          <g className="st-reveal">
            <path
              d="M0 78 L37 72 L73 74 L110 64 L147 66 L183 55 L220 58 L257 46 L293 49 L330 38 L367 40 L403 30 L440 24 L440 90 L0 90 Z"
              fill="url(#story-area)"
            />
            <path
              d="M0 78 L37 72 L73 74 L110 64 L147 66 L183 55 L220 58 L257 46 L293 49 L330 38 L367 40 L403 30 L440 24"
              fill="none"
              stroke="#4f46e5"
              strokeWidth="3"
            />
          </g>
        </svg>
      </div>
      <div className="st-glass relative flex-1 px-2 py-1.5">
        <div className="st-qrow" style={{ animationDelay: rows[0][2] }}>
          <span>{rows[0][0]}</span>
          <b>{rows[0][1]}</b>
        </div>
        <div className="st-qrow st-hot">
          <span>
            help desk for small teams <i className="st-near">Close to page 1</i>
          </span>
          <b className="text-warn">#14</b>
        </div>
        {rows.slice(1).map(([q, pos, delay]) => (
          <div key={q} className="st-qrow" style={{ animationDelay: delay }}>
            <span>{q}</span>
            <b>{pos}</b>
          </div>
        ))}
        <div className="st-lens" />
      </div>
    </div>
  );
}

function SuggestScene() {
  return (
    <div className="flex h-full items-center justify-center">
      <div className="st-glass st-sugg relative w-full max-w-[420px] p-[18px]">
        <div className="mb-2 flex gap-1.5">
          <span className="rounded-full bg-accent-soft px-3 py-0.5 text-[13px] font-semibold text-accent-hi">New page</span>
          <span className="rounded-full bg-[#fef2f2] px-3 py-0.5 text-[13px] font-semibold text-bad">High impact</span>
        </div>
        <b className="block text-[17px] leading-snug">Write &ldquo;The best help desk for small teams&rdquo;</b>
        <div className="mb-2.5 mt-1.5 text-[13px] text-sub">Your features page ranks 14th but isn&rsquo;t about this search.</div>
        <div className="mb-3.5 flex flex-wrap gap-1.5">
          <span className="st-ev" style={{ animationDelay: ".5s" }}>
            <b>2,400</b> searches/mo
          </span>
          <span className="st-ev" style={{ animationDelay: ".8s" }}>
            <b>#14</b> today
          </span>
          <span className="st-ev" style={{ animationDelay: "1.1s" }}>
            <b>Low</b> competition
          </span>
        </div>
        <div className="relative flex gap-2">
          <span className="st-fix inline-flex min-h-10 items-center rounded-xl px-5 text-sm font-semibold text-white">Fix now</span>
          <span className="inline-flex min-h-10 items-center rounded-xl border border-edge2 bg-white px-5 text-sm font-semibold">
            Discard
          </span>
          <span className="st-hand">
            <svg width="36" height="36" viewBox="0 0 24 24" fill="#fff" stroke="#0f172a" strokeWidth="1.4">
              <path d="M9 11V5.5a1.5 1.5 0 0 1 3 0V10m0-.5V4.5a1.5 1.5 0 0 1 3 0V10m0-.5v-3a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-1.2a6 6 0 0 1-4.6-2.2L3.6 15.3a1.5 1.5 0 0 1 2.3-1.9L9 16V11z" />
            </svg>
          </span>
        </div>
        <div className="st-okbadge">✓ Working on it</div>
      </div>
    </div>
  );
}

function ClimbScene() {
  const others = ["helpwise.io", "front.com", "hiver.com", "zendesk.com"];
  return (
    <div className="flex h-full gap-3">
      <div className="st-glass relative flex-[1.6] p-3">
        <div className="mb-2.5 flex items-center gap-2 rounded-full border border-edge bg-white px-3 py-1.5">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2">
            <circle cx="11" cy="11" r="7" />
            <path d="M21 21l-4.3-4.3" />
          </svg>
          <span className="text-[13px]">help desk for small teams</span>
        </div>
        <div className="relative h-[230px]">
          {others.map((domain, i) => (
            <div key={domain} className={`st-serp ${i === 3 ? "st-sink" : ""}`} style={{ top: i * 46 }}>
              <i className="st-rk">{i + 1}</i>
              {domain}
            </div>
          ))}
          <div className="st-serp st-you">
            <i className="st-rk st-you-rk" />
            yourcompany.com
            <span className="ml-auto rounded-full bg-accent px-3 py-0.5 text-[13px] font-semibold text-white">You</span>
          </div>
        </div>
      </div>
      <div className="flex flex-1 flex-col gap-2.5">
        <div className="st-glass st-stat" style={{ animationDelay: "1.4s" }}>
          <div className="text-[11px] text-faint">Position</div>
          <div className="font-display text-[30px] font-extrabold text-good">
            #<span className="st-pos" />
          </div>
          <div className="text-[11px] text-faint">was #14</div>
        </div>
        <div className="st-glass st-stat" style={{ animationDelay: "1.8s" }}>
          <div className="text-[11px] text-faint">Google clicks</div>
          <div className="font-display text-[30px] font-extrabold text-good">
            +<span className="st-clk" />%
          </div>
          <div className="text-[11px] text-faint">in 4 weeks</div>
        </div>
      </div>
    </div>
  );
}
