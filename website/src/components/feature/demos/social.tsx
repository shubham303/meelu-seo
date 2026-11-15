"use client";

import Image from "next/image";
import { At, Count, Cursor, DemoStage, Glass, Typed, useOn } from "../demo-kit";

const post = "We cut our invoice time from 2 hours to 10 minutes. Here is the checklist we use: yourcompany.com/blog/invoice-checklist";

function PostButton() {
  const posted = useOn(5);
  return (
    <span
      className={`ft-tone inline-flex h-9 items-center rounded-[10px] px-4 text-[13px] font-semibold text-white ${posted ? "bg-[#059669]" : "bg-ink"}`}
    >
      {posted ? "✓ Posted" : "Post to X"}
    </span>
  );
}

const bars = [14, 18, 12, 16, 15, 70, 46, 30];

function Bars() {
  const on = useOn(8);
  return (
    <div className="flex h-[62px] items-end gap-1.5">
      {bars.map((h, i) => (
        <span
          key={i}
          data-on={on}
          className={`ft-bar flex-1 rounded-t-[4px] ${i >= 5 ? "bg-[#4f46e5]" : "bg-[#c7d2fe]"}`}
          style={{ height: `${h}px`, transitionDelay: on ? `${i * 70}ms` : "0ms" }}
        />
      ))}
    </div>
  );
}

export function SocialDemo() {
  return (
    <DemoStage
      label="Meelu drafts an X post with you, you approve and post it, and Meelu tracks its engagement and the site visits from X"
      steps={11}
      stepMs={1000}
      height="h-[470px] sm:h-[455px]"
      lines={[
        { from: 0, text: "Writing a post in your voice…" },
        { from: 5, text: "Posted the exact text you approved" },
        { from: 6, text: "Tracking views, likes and reposts…" },
        { from: 8, text: "Comparing with your Google Analytics visits…" },
      ]}
    >
      <div className="flex h-full flex-col gap-2.5">
        <Glass className="px-3.5 py-3">
          <div className="mb-2 flex items-center gap-1.5">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-ink px-2.5 py-1 text-[12px] font-semibold text-white">
              <Image src="/brand/x.svg" alt="" width={11} height={11} className="invert" />X
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-edge bg-white px-2.5 py-1 text-[12px] font-semibold text-sub">
              <Image src="/brand/linkedin.svg" alt="" width={11} height={11} />
              LinkedIn
            </span>
            <span className="ml-auto text-[11px] font-bold uppercase tracking-[.06em] text-accent">Draft with Meelu</span>
          </div>
          <p className="mb-2.5 min-h-[54px] text-[13.5px] leading-snug text-ink">
            <Typed s={0} ms={2600} text={post} />
          </p>
          <div className="relative flex items-center gap-2">
            <PostButton />
            <span className="text-[11px] text-faint">{post.length} / 280</span>
            <Cursor s={5} x={36} y={12} />
          </div>
        </Glass>

        <At s={6}>
          <Glass className="px-3.5 py-2.5">
            <div className="mb-1.5 flex items-center justify-between text-[11px] font-bold uppercase tracking-[.06em] text-faint">
              This post on X
              <span className="font-medium normal-case tracking-normal">updated 2 min ago</span>
            </div>
            <div className="grid grid-cols-4 gap-1.5 text-center">
              {[
                ["Views", 1240],
                ["Likes", 36],
                ["Reposts", 5],
                ["Replies", 7],
              ].map(([label, value]) => (
                <div key={label} className="rounded-lg bg-bg px-1 py-1.5">
                  <div className="text-[15px] font-extrabold">
                    <Count s={6} to={value as number} ms={1800} />
                  </div>
                  <div className="text-[10.5px] text-faint">{label}</div>
                </div>
              ))}
            </div>
          </Glass>
        </At>

        <At s={8}>
          <Glass className="flex items-end gap-3 px-3.5 py-2.5">
            <div className="flex-none">
              <div className="mb-1 flex items-center gap-1.5 text-[11px] font-bold text-faint">
                <Image src="/brand/googleanalytics.svg" alt="" width={12} height={12} />
                Visits from X
              </div>
              <div className="font-display text-[26px] font-extrabold leading-none text-accent">
                +<Count s={8} to={212} ms={1600} />%
              </div>
              <div className="mt-0.5 text-[10.5px] text-faint">the 3 days after the post</div>
            </div>
            <div className="min-w-0 flex-1">
              <Bars />
            </div>
          </Glass>
        </At>
      </div>
    </DemoStage>
  );
}
