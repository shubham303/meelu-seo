"use client";

import { At, Count, Cursor, DemoStage, Draw, Glass, useOn } from "../demo-kit";

const before = "M0 88 L40 84 L80 91 L120 82 L160 87 L200 80 L250 83";
const after = "M250 83 L290 75 L330 63 L370 56 L410 49 L460 46";

function FixButton() {
  const done = useOn(5);
  return (
    <span
      className={`ft-tone inline-flex h-9 items-center rounded-[10px] px-4 text-[13px] font-semibold text-white ${done ? "bg-[#059669]" : "bg-accent"}`}
    >
      {done ? "✓ Working on it" : "Fix now"}
    </span>
  );
}

function Position() {
  const moved = useOn(7);
  return (
    <div className="text-right">
      <div className={`ft-tone font-display text-[30px] font-extrabold leading-none ${moved ? "text-good" : "text-warn"}`}>
        #<Count s={7} from={11} to={6} ms={2400} />
      </div>
      <div className="mt-1 text-[11px] text-faint">average position</div>
    </div>
  );
}

function Marker() {
  const on = useOn(6);
  return (
    <g data-on={on} className="ft-at">
      <line x1="250" x2="250" y1="12" y2="108" stroke="#0f172a" strokeWidth="1.5" strokeDasharray="3 4" />
      <rect x="186" y="0" width="128" height="20" rx="6" fill="#0f172a" />
      <text x="250" y="14" textAnchor="middle" fontSize="11" fill="#fff" fontWeight="600">
        New title went live
      </text>
    </g>
  );
}

export function SeoDemo() {
  return (
    <DemoStage
      label="Meelu finds a search close to Google's first page, suggests a title change, and the page moves from position 11 to 6"
      steps={11}
      stepMs={1000}
      height="h-[500px] sm:h-[480px]"
      lines={[
        { from: 0, text: "Reading 16 months of Search Console data…" },
        { from: 1, text: "Found a search just below page 1" },
        { from: 5, text: "You approved, so Meelu helps you rewrite the title" },
        { from: 7, text: "Watching the position every day…" },
      ]}
    >
      <div className="flex h-full flex-col gap-2.5">
        <Glass className="px-3.5 pb-2 pt-3">
          <div className="mb-1 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="mb-1 flex items-center gap-1.5 rounded-full border border-edge bg-white px-2.5 py-1 text-[12px]">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#64748b" strokeWidth="2.4" aria-hidden>
                  <circle cx="11" cy="11" r="7" />
                  <path d="M21 21l-4.3-4.3" />
                </svg>
                <span className="truncate">invoice app for freelancers</span>
              </div>
              <div className="text-[11px] text-faint">Search Console · /invoice-templates</div>
            </div>
            <Position />
          </div>
          <svg viewBox="0 0 460 112" width="100%" className="block" aria-hidden>
            <line x1="0" x2="460" y1="74" y2="74" stroke="#a5b4fc" strokeWidth="1.5" strokeDasharray="5 5" />
            <text x="4" y="69" fontSize="11" fill="#4f46e5" fontWeight="700">
              Page 1 starts here
            </text>
            <Draw s={0} d={before} stroke="#94a3b8" ms={900} />
            <Marker />
            <Draw s={7} d={after} stroke="#059669" width={3.5} ms={2400} />
          </svg>
        </Glass>

        <At s={1} className="relative">
          <Glass className="relative px-3.5 py-3">
            <div className="mb-2 flex flex-wrap gap-1.5">
              <span className="rounded-full bg-[#fffbeb] px-2.5 py-0.5 text-[12px] font-semibold text-warn">Almost on page 1</span>
              <span className="rounded-full bg-[#fef2f2] px-2.5 py-0.5 text-[12px] font-semibold text-bad">High impact</span>
            </div>
            <b className="block text-[15px] leading-snug">Say &ldquo;for freelancers&rdquo; in the title of /invoice-templates</b>
            <p className="mb-2.5 mt-1 text-[12.5px] leading-snug text-sub">
              The page ranks 11th, but its title never mentions the freelancers who search for this.
            </p>
            <div className="mb-3 flex flex-wrap gap-1.5 text-[12px]">
              <At s={2} motion="pop">
                <span className="inline-flex rounded-full border border-edge bg-bg px-2.5 py-0.5">
                  <b className="mr-1">#11</b> position
                </span>
              </At>
              <At s={2} motion="pop" style={{ transitionDelay: "150ms" }}>
                <span className="inline-flex rounded-full border border-edge bg-bg px-2.5 py-0.5">
                  <b className="mr-1">1,900</b> times shown
                </span>
              </At>
              <At s={3} motion="pop">
                <span className="inline-flex rounded-full border border-edge bg-bg px-2.5 py-0.5">
                  <b className="mr-1">0.4%</b> click rate
                </span>
              </At>
            </div>
            <div className="relative flex gap-2">
              <FixButton />
              <span className="inline-flex h-9 items-center rounded-[10px] border border-edge2 bg-white px-4 text-[13px] font-semibold">
                Discard
              </span>
              <Cursor s={5} x={34} y={12} />
            </div>
          </Glass>
        </At>
      </div>
    </DemoStage>
  );
}
