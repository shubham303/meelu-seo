"use client";

import { useState } from "react";
import Link from "next/link";
import { useSiteDesks, type SiteDesk } from "@/components/agents";
import { CONNECTIONS_HREF, DESK_LABEL } from "@/components/desks";
import { Spinner, Switch } from "@/components/ui";
import { DESK_DOES, DESK_ORDER, everyText, lastRunText, needList } from "@/features/desks/desk-info";
import { api, useCurrentSite } from "@/lib/use-api";
import { PLAN_HREF, usePlan } from "@/features/plan/plan";
import { showPaywall } from "@/features/plan/paywall-signal";
import { cn } from "@/lib/utils";

function deskStatus(d: SiteDesk): { text: string; tone: "good" | "warn" | "off" } {
  if (!d.enabled) return { text: "Off", tone: "off" };
  if (d.agents.length === 0) return { text: "On · works in chat", tone: "good" };
  const blocked = d.agents.filter((a) => a.missing.length > 0);
  if (blocked.length === d.agents.length) {
    return { text: `Needs ${needList([...new Set(blocked.flatMap((a) => a.missing))])}`, tone: "warn" };
  }
  const n = d.agents.length - blocked.length;
  const on = `${n} ${n === 1 ? "agent" : "agents"} on`;
  const waiting = d.agents.filter((a) => a.missing.length === 0 && a.lastRun?.status === "waiting").length;
  if (waiting > 0) return { text: `${on} · ${waiting} waiting`, tone: "warn" };
  return { text: on, tone: "good" };
}

const TONE = {
  good: "bg-good/10 text-good",
  warn: "bg-warn/10 text-warn",
  off: "bg-panel2 text-sub",
};

export function DesksTab({ domain }: { domain: string | null }) {
  const site = useCurrentSite();
  const desks = useSiteDesks();
  const { hasDesk } = usePlan();
  const [saving, setSaving] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (!site) return <p className="text-sub">Add a website from the website menu first.</p>;
  if (!desks.data && !desks.error) return <Spinner />;

  const toggle = async (desk: string, enabled: boolean) => {
    if (!hasDesk(desk)) {
      showPaywall();
      return;
    }
    setSaving(desk);
    setError(null);
    try {
      await api(`/api/v1/site/desks/${desk}`, { method: "PUT", body: { enabled } });
      await desks.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not change the desk.");
    } finally {
      setSaving(null);
    }
  };

  const list = [...(desks.data ?? [])].sort(
    (a, b) => DESK_ORDER.indexOf(a.desk) - DESK_ORDER.indexOf(b.desk),
  );

  return (
    <section className="flex flex-col gap-3">
      <p className="text-sub">
        Turn on the desks you want{domain ? ` for ${domain}` : ""}. Each desk brings its own agents, which work
        on their own and report to Home, Suggestions and Insights. Nothing changes on your site until you say
        yes.
      </p>
      {(error || desks.error) && <p className="text-sm text-bad">{error ?? desks.error}</p>}
      {list.some((d) =>
        d.agents.some((a) => a.lastRun?.status === "waiting" && a.lastRun.skipReason === "no_credits"),
      ) && (
        <p className="rounded-xl border border-warn/30 bg-warn/10 px-4 py-3 text-sm text-ink">
          Your background agents are paused because you have no credits left. They start again as soon as you
          have credits, either when your plan adds more or when you buy some.{" "}
          <Link href={PLAN_HREF} className="font-semibold text-accent-hi hover:underline">
            See your credits
          </Link>
        </p>
      )}
      {list.map((d) => {
        const status = deskStatus(d);
        return (
          <div
            key={d.desk}
            className={cn("rounded-2xl border border-edge bg-panel px-5 py-[18px]", !d.enabled && "opacity-60")}
          >
            <div className="flex flex-wrap items-center gap-4">
              <div className="min-w-0 flex-[1_1_320px]">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-base font-bold text-ink">{DESK_LABEL[d.desk] ?? d.desk}</span>
                  <span className={cn("rounded-full px-2.5 text-xs font-semibold leading-5", TONE[status.tone])}>
                    {status.text}
                  </span>
                </div>
                <div className="text-[13px] text-sub">{DESK_DOES[d.desk]}</div>
              </div>
              <Switch
                on={d.enabled}
                disabled={saving === d.desk}
                label={`Turn the ${DESK_LABEL[d.desk] ?? d.desk} desk on or off`}
                onChange={(on) => void toggle(d.desk, on)}
              />
            </div>
            {d.agents.length > 0 && (
              <div className="mt-3 flex flex-col gap-1.5 border-t border-panel2 pt-3">
                {d.agents.map((a) => {
                  const blocked = a.missing.length > 0;
                  const held = blocked || a.lastRun?.status === "waiting";
                  const dot = !d.enabled ? "#cbd5e1" : held ? "#f59e0b" : "#10b981";
                  const last = !d.enabled
                    ? "off"
                    : blocked
                      ? `waiting for ${needList(a.missing)}`
                      : lastRunText(a.lastRun);
                  return (
                    <div key={a.key} className="flex flex-wrap justify-between gap-3 text-[13px]">
                      <span>
                        <span className="mr-2 inline-block h-2 w-2 rounded-full" style={{ background: dot }} />
                        <b className="text-ink">{a.name}</b> <span className="text-faint">· {a.job}</span>
                      </span>
                      <span className="text-faint">
                        {everyText(a.everyDays)} · {last}
                      </span>
                    </div>
                  );
                })}
                {d.enabled && d.agents.some((a) => a.missing.length > 0) && (
                  <Link href={CONNECTIONS_HREF} className="mt-1 self-start text-[13px] font-semibold text-accent-hi">
                    Connect what is missing
                  </Link>
                )}
              </div>
            )}
          </div>
        );
      })}
      <p className="mt-1 text-[13px] text-faint">
        Always on: Meelu keeps your site description up to date.
      </p>
    </section>
  );
}
