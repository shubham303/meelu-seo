"use client";

import { At, Count, DemoStage, Glass, useOn, useStep } from "../demo-kit";

type State = "ok" | "warn" | "bad";

const pages: [string, State][] = [
  ["/", "ok"],
  ["/pricing", "bad"],
  ["/features", "ok"],
  ["/blog/invoice-checklist", "warn"],
  ["/integrations", "ok"],
  ["/docs/getting-started", "bad"],
];

const tone: Record<State, { bg: string; mark: string }> = {
  ok: { bg: "#10b981", mark: "✓" },
  warn: { bg: "#f59e0b", mark: "!" },
  bad: { bg: "#ef4444", mark: "!" },
};

const issues = [
  { s: 8, title: "Text appears only after JavaScript", where: "2 pages · on phone", tone: "text-bad bg-[#fef2f2]", label: "Serious" },
  { s: 9, title: "robots.txt blocks AI crawlers", where: "whole site", tone: "text-bad bg-[#fef2f2]", label: "Serious" },
  { s: 10, title: "Page missing from the sitemap", where: "5 pages", tone: "text-warn bg-[#fffbeb]", label: "Worth fixing" },
];

function Device() {
  const { step } = useStep();
  const phone = step >= 4;
  return (
    <div className="flex gap-1 rounded-full bg-panel2 p-0.5 text-[11px] font-semibold">
      <span className={`ft-tone rounded-full px-2 py-0.5 ${phone ? "text-faint" : "bg-white text-ink shadow-sm"}`}>Desktop</span>
      <span className={`ft-tone rounded-full px-2 py-0.5 ${phone ? "bg-white text-ink shadow-sm" : "text-faint"}`}>Phone</span>
    </div>
  );
}

function PageRow({ path, state, s }: { path: string; state: State; s: number }) {
  const on = useOn(s);
  return (
    <div className="flex items-center gap-2 rounded-lg bg-bg px-2.5 py-[7px] text-[12.5px] text-[#334155]">
      <span
        data-on={on}
        className="ft-at ft-pop flex size-[18px] flex-none items-center justify-center rounded-full text-[10px] font-extrabold text-white"
        style={{ background: tone[state].bg }}
      >
        {tone[state].mark}
      </span>
      <span className="truncate">{path}</span>
      {state === "bad" ? (
        <span data-on={on} className="ft-at ml-auto flex-none text-[11px] font-semibold text-bad">
          text missing before JS
        </span>
      ) : null}
    </div>
  );
}

export function TechnicalDemo({ restFinal = false }: { restFinal?: boolean }) {
  return (
    <DemoStage
      restFinal={restFinal}
      label="Meelu crawls a site as Googlebot on desktop and phone, flags pages, and groups the problems by how serious they are"
      steps={12}
      stepMs={900}
      height="h-[500px] sm:h-[480px]"
      lines={[
        { from: 0, text: "Reading yourcompany.com as Googlebot…" },
        { from: 4, text: "Loading key pages on a phone…" },
        { from: 7, text: "Grouping problems by how serious they are" },
        { from: 10, text: "Each problem comes with how to fix it" },
      ]}
    >
      <div className="flex h-full flex-col gap-2.5">
        <Glass className="flex items-center gap-3 px-3.5 py-2.5">
          <div className="min-w-0 flex-1">
            <div className="text-[11px] font-bold uppercase tracking-[.06em] text-faint">Pages read</div>
            <div className="font-display text-[26px] font-extrabold leading-none">
              <Count s={0} to={214} ms={5200} />
            </div>
          </div>
          <div className="flex flex-col items-end gap-1">
            <span className="text-[11px] text-faint">Googlebot on</span>
            <Device />
          </div>
        </Glass>

        <div className="relative min-h-0 flex-1">
          <At s={0} until={7} className="absolute inset-0">
            <Glass className="relative h-full overflow-hidden p-2.5">
              <div className="flex flex-col gap-1.5">
                {pages.map(([path, state], i) => (
                  <PageRow key={path} path={path} state={state} s={i + 1} />
                ))}
              </div>
              <div className="ft-beam" />
            </Glass>
          </At>

          <At s={7} className="absolute inset-0">
            <Glass className="h-full px-3.5 py-3">
              <div className="mb-2.5 grid grid-cols-3 gap-1.5 text-center">
                {[
                  ["Serious", 2, "text-bad"],
                  ["Worth fixing", 5, "text-warn"],
                  ["Minor", 9, "text-faint"],
                ].map(([label, value, color]) => (
                  <div key={label as string} className="rounded-lg bg-bg py-1.5">
                    <div className={`text-[19px] font-extrabold leading-tight ${color}`}>
                      <Count s={7} to={value as number} ms={700} />
                    </div>
                    <div className="text-[10.5px] text-faint">{label}</div>
                  </div>
                ))}
              </div>
              <div className="flex flex-col gap-1.5">
                {issues.map((issue) => (
                  <At key={issue.title} s={issue.s} motion="slide">
                    <div className="flex items-center gap-2 rounded-lg border border-edge bg-white px-2.5 py-2">
                      <div className="min-w-0 flex-1">
                        <div className="truncate text-[12.5px] font-semibold">{issue.title}</div>
                        <div className="text-[11px] text-faint">{issue.where}</div>
                      </div>
                      <span className={`flex-none rounded-full px-2 py-0.5 text-[10.5px] font-bold ${issue.tone}`}>{issue.label}</span>
                    </div>
                  </At>
                ))}
              </div>
            </Glass>
          </At>
        </div>
      </div>
    </DemoStage>
  );
}
