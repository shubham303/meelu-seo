"use client";

import { At, Count, DemoStage, Draw, Glass, useOn } from "../demo-kit";

const before = "M0 92 L30 88 L60 94 L90 86 L120 90 L150 84 L180 89 L210 86 L240 90";
const after = "M240 90 L270 80 L300 72 L330 60 L360 56 L390 44 L420 40 L460 32";
const area = `${after} L460 120 L240 120 Z`;

function ChangeMarker() {
  const on = useOn(3);
  return (
    <g data-on={on} className="ft-at">
      <line x1="240" x2="240" y1="22" y2="120" stroke="#0f172a" strokeWidth="1.5" strokeDasharray="3 4" />
      <circle cx="240" cy="90" r="5" fill="#fff" stroke="#0f172a" strokeWidth="2" />
      <rect x="168" y="0" width="144" height="20" rx="6" fill="#0f172a" />
      <text x="240" y="14" textAnchor="middle" fontSize="11" fill="#fff" fontWeight="600">
        Title changed · Mar 4
      </text>
    </g>
  );
}

function AreaFill() {
  const on = useOn(5);
  return <path d={area} fill="url(#ft-an-area)" data-on={on} className="ft-at" />;
}

export function AnalyticsDemo({ restFinal = false }: { restFinal?: boolean }) {
  return (
    <DemoStage
      restFinal={restFinal}
      label="A chart of Google clicks with a page edit marked, clicks rising after it, and Meelu's insight explaining the change"
      steps={11}
      stepMs={1000}
      height="h-[500px] sm:h-[480px]"
      lines={[
        { from: 0, text: "Reading Search Console and Analytics history…" },
        { from: 3, text: "The crawl saw the page title change on Mar 4" },
        { from: 4, text: "Comparing clicks before and after the change…" },
        { from: 7, text: "New insight, high confidence" },
      ]}
    >
      <div className="flex h-full flex-col gap-2.5">
        <Glass className="px-3.5 pb-2 pt-3">
          <div className="mb-1 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <b className="block text-[14px]">Google clicks · /pricing</b>
              <span className="mt-1 inline-flex rounded-full bg-[#ecfdf5] px-2 py-0.5 text-[11px] font-semibold text-good">
                History kept past Google&rsquo;s 16 months
              </span>
            </div>
            <At s={5} motion="pop" className="flex-none text-right">
              <div className="font-display text-[28px] font-extrabold leading-none text-good">
                +<Count s={5} to={34} ms={1400} />%
              </div>
              <div className="mt-1 text-[11px] text-faint">4 weeks after</div>
            </At>
          </div>
          <svg viewBox="0 0 460 124" width="100%" className="block" aria-hidden>
            <defs>
              <linearGradient id="ft-an-area" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#10b981" stopOpacity=".28" />
                <stop offset="1" stopColor="#10b981" stopOpacity="0" />
              </linearGradient>
            </defs>
            {[40, 70, 100].map((y) => (
              <line key={y} x1="0" x2="460" y1={y} y2={y} stroke="#eef2f7" strokeWidth="1" />
            ))}
            <Draw s={1} d={before} stroke="#6366f1" ms={1300} />
            <ChangeMarker />
            <AreaFill />
            <Draw s={4} d={after} stroke="#059669" width={3.5} ms={1800} />
          </svg>
          <div className="flex justify-between text-[10.5px] text-faint">
            <span>Jan</span>
            <span>Feb</span>
            <span>Mar</span>
            <span>Apr</span>
          </div>
        </Glass>

        <At s={7}>
          <Glass className="px-3.5 py-3">
            <div className="mb-1.5 flex flex-wrap gap-1.5">
              <span className="rounded-full bg-accent-soft px-2.5 py-0.5 text-[12px] font-semibold text-accent-hi">Insight</span>
              <span className="rounded-full bg-[#ecfdf5] px-2.5 py-0.5 text-[12px] font-semibold text-good">High confidence</span>
            </div>
            <b className="block text-[14.5px] leading-snug">Clicks on /pricing rose 34% after its title changed.</b>
            <p className="mt-1 text-[12.5px] leading-snug text-sub">
              The new title names the plan people search for, while your other pages stayed flat over the same weeks.
            </p>
            <At s={9} className="mt-2.5 flex gap-2">
              <span className="inline-flex h-8 items-center rounded-[10px] bg-accent px-3 text-[12.5px] font-semibold text-white">
                Discuss with Meelu
              </span>
              <span className="inline-flex h-8 items-center rounded-[10px] border border-edge2 bg-white px-3 text-[12.5px] font-semibold">
                Useful
              </span>
            </At>
          </Glass>
        </At>
      </div>
    </DemoStage>
  );
}
