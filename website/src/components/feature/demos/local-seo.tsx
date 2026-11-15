"use client";

import { At, Count, Cursor, DemoStage, Glass, Typed, useOn } from "../demo-kit";

type Row = { label: string; s: number; ok: string; warn?: string; fixedAt?: number };

const rows: Row[] = [
  { label: "Primary category", s: 1, ok: "Bakery" },
  { label: "Opening hours", s: 2, ok: "Match your website" },
  { label: "Phone number", s: 3, ok: "Fixed after your OK", warn: "Differs from your website", fixedAt: 5 },
  { label: "Services", s: 4, ok: "", warn: "2 on your site, not on Google" },
];

function CheckRow({ row }: { row: Row }) {
  const shown = useOn(row.s);
  const fixed = useOn(row.fixedAt ?? 99);
  const good = !row.warn || fixed;
  return (
    <div className="flex items-center gap-2.5 rounded-lg bg-bg px-2.5 py-2 text-[12.5px]">
      <span
        data-on={shown}
        className={`ft-at ft-pop ft-tone flex size-[18px] flex-none items-center justify-center rounded-full text-[10px] font-extrabold text-white ${good ? "bg-[#10b981]" : "bg-[#f59e0b]"}`}
      >
        {good ? "✓" : "!"}
      </span>
      <span className="flex-none font-semibold text-ink">{row.label}</span>
      <span
        data-on={shown}
        className={`ft-at ft-tone ml-auto truncate text-right text-[11.5px] ${good ? "text-good" : "font-semibold text-warn"}`}
      >
        {good ? row.ok : row.warn}
      </span>
    </div>
  );
}

function SaveButton() {
  const saved = useOn(5);
  return (
    <span
      className={`ft-tone inline-flex h-8 items-center rounded-[10px] px-3.5 text-[12.5px] font-semibold text-white ${saved ? "bg-[#059669]" : "bg-accent"}`}
    >
      {saved ? "✓ Saved to Google" : "Save phone to Google"}
    </span>
  );
}

function PostedChip() {
  const posted = useOn(8);
  return (
    <span
      className={`ft-tone ml-auto rounded-full px-2.5 py-0.5 text-[11px] font-bold ${posted ? "bg-[#ecfdf5] text-good" : "bg-[#fef3c7] text-warn"}`}
    >
      {posted ? "Reply posted" : "Needs reply"}
    </span>
  );
}

function ApproveButton() {
  const posted = useOn(8);
  return (
    <span
      className={`ft-tone inline-flex h-8 items-center rounded-[10px] px-3.5 text-[12.5px] font-semibold text-white ${posted ? "bg-[#059669]" : "bg-accent"}`}
    >
      {posted ? "✓ Posted on Google" : "Approve and post"}
    </span>
  );
}

const stats = [
  { label: "Calls", to: 46, change: "+18%" },
  { label: "Directions", to: 112, change: "+24%" },
  { label: "Site clicks", to: 87, change: "+11%" },
];

export function LocalSeoDemo() {
  return (
    <DemoStage
      label="Meelu checks a Google Business Profile against the website, fixes the phone number after approval, drafts a review reply, and shows calls and directions rising"
      steps={12}
      stepMs={950}
      height="h-[520px] sm:h-[490px]"
      lines={[
        { from: 0, text: "Checking your profile against your website…" },
        { from: 3, text: "The phone on Google differs from your website" },
        { from: 5, text: "Saved to Google after your OK" },
        { from: 6, text: "Drafting a reply to a new 5-star review…" },
        { from: 9, text: "Calls and directions, last 12 weeks" },
      ]}
    >
      <div className="flex h-full flex-col gap-2.5">
        <Glass className="flex items-center gap-3 px-3.5 py-2.5">
          <span className="flex size-9 flex-none items-center justify-center rounded-xl bg-[#ecfeff] text-[#0e7490]">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden>
              <path d="M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z" />
              <circle cx="12" cy="9" r="2.5" />
            </svg>
          </span>
          <div className="min-w-0 flex-1">
            <div className="truncate text-[15px] font-bold">Sunrise Bakery</div>
            <div className="text-[11px] text-faint">
              4.7 <span className="text-[#f59e0b]">★</span> · Google Business Profile
            </div>
          </div>
          <div className="text-right">
            <div className="font-display text-[22px] font-extrabold leading-none text-[#0e7490]">
              <Count s={5} from={78} to={92} ms={900} />%
            </div>
            <div className="text-[11px] text-faint">profile complete</div>
          </div>
        </Glass>

        <div className="relative min-h-0 flex-1">
          <At s={0} until={6} className="absolute inset-0">
            <Glass className="h-full px-3 py-3">
              <div className="mb-2 flex items-center justify-between px-0.5">
                <b className="text-[13px]">Profile check</b>
                <span className="text-[11px] text-faint">vs website and social</span>
              </div>
              <div className="flex flex-col gap-1.5">
                {rows.map((row) => (
                  <CheckRow key={row.label} row={row} />
                ))}
              </div>
              <At s={3} className="relative mt-2.5 flex items-center gap-2 px-0.5">
                <SaveButton />
                <span className="truncate text-[11px] text-faint">Google: 020 555 0142 · Site: 020 555 0199</span>
                <Cursor s={5} x={40} y={8} />
              </At>
            </Glass>
          </At>

          <At s={6} className="absolute inset-0">
            <Glass className="h-full px-3.5 py-3">
              <div className="mb-1.5 flex items-center gap-2">
                <span className="flex size-7 flex-none items-center justify-center rounded-full bg-[#fde68a] text-[11px] font-bold text-[#92400e]">
                  PS
                </span>
                <b className="text-[13px]">Priya S.</b>
                <span className="text-[13px] text-[#f59e0b]">★★★★★</span>
                <PostedChip />
              </div>
              <p className="mb-2.5 text-[13px] leading-snug text-[#334155]">Fresh bread and kind staff. The croissants sell out fast!</p>
              <div className="rounded-lg border-l-[3px] border-accent bg-bg px-3 py-2">
                <div className="mb-1 text-[10.5px] font-bold uppercase tracking-[.06em] text-accent">Meelu&rsquo;s draft reply</div>
                <p className="text-[12.5px] leading-snug text-ink">
                  <Typed s={7} ms={1500} text="Thank you, Priya! Come early and we will keep a croissant for you." />
                </p>
              </div>
              <div className="mt-2.5 flex gap-2">
                <ApproveButton />
                <span className="inline-flex h-8 items-center rounded-[10px] border border-edge2 bg-white px-3.5 text-[12.5px] font-semibold">
                  Edit
                </span>
              </div>
            </Glass>
          </At>
        </div>

        <At s={9}>
          <Glass className="px-3 py-2.5">
            <div className="grid grid-cols-3 gap-1.5 text-center">
              {stats.map((stat) => (
                <div key={stat.label} className="rounded-lg bg-bg px-1 py-1.5">
                  <div className="text-[17px] font-extrabold leading-tight">
                    <Count s={9} to={stat.to} ms={1500} />
                  </div>
                  <div className="text-[10.5px] text-faint">
                    {stat.label} <span className="font-semibold text-good">{stat.change}</span>
                  </div>
                </div>
              ))}
            </div>
          </Glass>
        </At>
      </div>
    </DemoStage>
  );
}
