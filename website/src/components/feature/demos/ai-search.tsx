"use client";

import Image from "next/image";
import { At, Count, DemoStage, Glass, Typed, useOn } from "../demo-kit";

const tools = [
  { name: "ChatGPT", icon: "/brand/openai.svg" },
  { name: "Claude", icon: "/brand/claude.svg" },
  { name: "AI Overview", icon: null },
];

function Sparkle({ size = 14 }: { size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="#6d28d9" aria-hidden>
      <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" />
    </svg>
  );
}

function Skeleton() {
  const typing = useOn(3);
  return (
    <div className="relative min-h-[54px]">
      <div data-on={!typing} className="ft-at absolute inset-0 flex flex-col gap-2 pt-1">
        <span className="ft-shimmer h-2.5 w-[92%] rounded" />
        <span className="ft-shimmer h-2.5 w-[80%] rounded" />
        <span className="ft-shimmer h-2.5 w-[60%] rounded" />
      </div>
      <p className="text-[13px] leading-snug text-[#334155]">
        <Typed
          s={3}
          ms={1800}
          text="Look for a search where two or more of your pages show up, then pick one main page for it and link the others to it."
        />
      </p>
    </div>
  );
}

function Source({ s, n, domain, you = false }: { s: number; n: number; domain: string; you?: boolean }) {
  const on = useOn(s);
  return (
    <div
      data-on={on}
      className={`ft-at ft-slide ft-tone flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[12.5px] ${
        you ? "ft-glow border border-[#c4b5fd] bg-[#f5f3ff] font-semibold text-[#4c1d95]" : "bg-bg text-[#334155]"
      }`}
    >
      <span className="flex size-[18px] flex-none items-center justify-center rounded-md bg-white text-[10px] font-bold text-faint">{n}</span>
      <span className="truncate">{domain}</span>
      {you ? <span className="ml-auto flex-none rounded-full bg-[#6d28d9] px-2 py-0.5 text-[10.5px] font-bold text-white">Your page</span> : null}
    </div>
  );
}

const marks = [
  { tool: "ChatGPT", label: "Links to you", tone: "bg-[#ecfdf5] text-good" },
  { tool: "Claude", label: "Names you", tone: "bg-accent-soft text-accent-hi" },
  { tool: "AI Overview", label: "Not yet", tone: "bg-panel2 text-faint" },
];

export function AiSearchDemo() {
  return (
    <DemoStage
      label="Meelu asks ChatGPT, Claude and Google's AI Overview a question and finds your page cited as a source"
      steps={11}
      stepMs={1000}
      height="h-[570px] sm:h-[530px]"
      lines={[
        { from: 0, text: "Asking ChatGPT, Claude and Google's AI Overview…" },
        { from: 3, text: "Reading the answer and its sources…" },
        { from: 6, text: "Your page is cited as a source" },
        { from: 8, text: "2 of 3 AI answers mention you" },
      ]}
    >
      <div className="flex h-full flex-col gap-2.5">
        <Glass className="px-3.5 py-3">
          <div className="mb-2 flex items-center justify-between text-[11px] font-bold uppercase tracking-[.06em] text-faint">
            Tracked question
            <span className="flex gap-1">
              {tools.map((tool, i) => (
                <At key={tool.name} s={1} motion="pop" style={{ transitionDelay: `${i * 120}ms` }}>
                  <span className="flex size-6 items-center justify-center rounded-md border border-edge bg-white">
                    {tool.icon ? <Image src={tool.icon} alt="" width={14} height={14} /> : <Sparkle size={13} />}
                  </span>
                </At>
              ))}
            </span>
          </div>
          <div className="rounded-[14px_14px_14px_4px] bg-[#f5f3ff] px-3 py-2 text-[14px] font-semibold text-[#2e1065]">
            How do I find keyword cannibalization?
          </div>
        </Glass>

        <At s={2}>
          <Glass className="px-3.5 py-3">
            <div className="mb-2 flex items-center gap-1.5 text-[12px] font-bold">
              <Image src="/brand/openai.svg" alt="" width={14} height={14} />
              ChatGPT answer
            </div>
            <Skeleton />
            <div className="mb-1.5 mt-3 text-[11px] font-bold uppercase tracking-[.06em] text-faint">Sources</div>
            <div className="flex flex-col gap-1.5">
              <Source s={5} n={1} domain="seo-handbook.example" />
              <Source s={6} n={2} domain="yourcompany.com/blog/cannibalization" you />
              <Source s={7} n={3} domain="search-forum.example" />
            </div>
          </Glass>
        </At>

        <At s={8} className="mt-auto">
          <Glass className="flex items-center gap-3 px-3.5 py-2.5">
            <div className="flex-none text-center">
              <div className="font-display text-[24px] font-extrabold leading-none text-[#6d28d9]">
                <Count s={8} from={0} to={2} ms={600} />
                <span className="text-[15px] text-faint">/3</span>
              </div>
              <div className="text-[10.5px] text-faint">mention you</div>
            </div>
            <div className="flex min-w-0 flex-1 flex-wrap gap-1">
              {marks.map((mark, i) => (
                <At key={mark.tool} s={9} motion="pop" style={{ transitionDelay: `${i * 140}ms` }}>
                  <span className={`inline-flex whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-semibold ${mark.tone}`}>
                    {mark.tool}: {mark.label}
                  </span>
                </At>
              ))}
            </div>
          </Glass>
        </At>
      </div>
    </DemoStage>
  );
}
