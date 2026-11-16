"use client";

import { useEffect, useState } from "react";
import { ComposioNote } from "@/features/connected-apps/composio-note";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { NEED_LABEL, type AgentNeed } from "@/components/agents";
import { CONNECTIONS_HREF } from "@/components/desks";
import { BrandIcon } from "@/features/connected-apps/brand";
import { usePlan } from "@/features/plan/plan";
import { showPaywall } from "@/features/plan/paywall-signal";
import { appState, connectApp, useConnectedApps } from "@/features/connected-apps/connections";
import { AnalyticsPropertyPicker } from "@/features/google-sync/analytics-property-picker";
import {
  isWaitingForSignIn,
  openGoogleSignIn,
  useGoogleSources,
  type GoogleSource,
} from "@/features/google-sync/google-sync";
import { cn } from "@/lib/utils";
import { nameList, type HomeAgent, type Stage } from "./lib";
import { useHiddenConnections } from "./store";

type SourceNeed = Extract<AgentNeed, "search_console" | "analytics" | "business_profile">;

const SOURCE_NEEDS: SourceNeed[] = ["search_console", "analytics", "business_profile"];

const GOOGLE_SOURCE: Record<Exclude<SourceNeed, "business_profile">, GoogleSource> = {
  search_console: "search-console",
  analytics: "analytics",
};

const BRAND: Record<SourceNeed, string> = {
  search_console: "search-console",
  analytics: "analytics",
  business_profile: "google_business_profile",
};

const READING_HISTORY: Partial<Record<SourceNeed, string>> = {
  search_console: "Meelu is reading your last 16 months of Search Console data now, and your first brief will use it.",
  analytics: "Meelu is reading your last 16 months of visits now, and your first brief will use it.",
};

const NEED_DESKS: Record<SourceNeed, string[]> = {
  search_console: ["seo", "analytics"],
  analytics: ["seo", "analytics"],
  business_profile: ["local-seo"],
};

type CardState = "off" | "waiting" | "pick-property" | "pick-location" | "ok";

interface Card {
  need: SourceNeed;
  name: string;
  state: CardState;
  waiting: HomeAgent[];
  running: HomeAgent[];
}

export function ConnectionsBlock({
  siteId,
  stage,
  agents,
  onChanged,
}: {
  siteId: string;
  stage: Stage;
  agents: HomeAgent[];
  onChanged: () => void;
}) {
  const google = useGoogleSources();
  const apps = useConnectedApps();
  const { hasDesk } = usePlan();
  const [hidden, setHidden] = useHiddenConnections(siteId);
  const [busy, setBusy] = useState<SourceNeed | null>(null);
  const [error, setError] = useState<string | null>(null);

  const gbp = (apps.data ?? []).find((a) => a.desk === "local-seo") ?? null;
  const signature = [
    ...(google.sources ?? []).map((s) => `${s.source}:${s.connected}:${s.property ?? ""}`),
    appState(gbp),
  ].join("|");

  useEffect(() => {
    if (signature) onChanged();
  }, [signature, onChanged]);

  const stateOf = (need: SourceNeed): CardState => {
    if (need === "business_profile") {
      const state = appState(gbp);
      if (state === "connected") return "pick-location";
      return state === "waiting" ? "waiting" : "off";
    }
    const source = google.find(GOOGLE_SOURCE[need]);
    if (!source) return "off";
    if (source.connected) return need === "analytics" && !source.property ? "pick-property" : "ok";
    return isWaitingForSignIn(source) ? "waiting" : "off";
  };

  const cards: Card[] = SOURCE_NEEDS.map((need) => {
    const waiting = agents.filter((a) => a.missing.includes(need));
    return {
      need,
      name: NEED_LABEL[need],
      state: stateOf(need),
      waiting,
      running: agents.filter((a) => !a.needs.includes(need)),
    };
  }).filter((c) => c.waiting.length > 0);

  const visible = cards.filter((c) => !hidden.includes(c.need));
  const hiddenCards = cards.filter((c) => hidden.includes(c.need));

  if (cards.length === 0) return null;

  const hiddenLine = hiddenCards.length > 0 && (
    <div className="text-[13px] text-faint">
      Hidden: {hiddenCards.map((c) => c.name).join(", ")}. You can connect them any time in{" "}
      <Link href={CONNECTIONS_HREF} className="font-semibold text-accent-hi">
        Settings
      </Link>
      .{" "}
      <button
        type="button"
        onClick={() => setHidden(hidden.filter((h) => !hiddenCards.some((c) => c.need === h)))}
        className="cursor-pointer font-semibold text-accent-hi hover:text-[#312e81]"
      >
        Show again
      </button>
    </div>
  );

  if (visible.length === 0) return hiddenLine || null;

  const connect = async (card: Card) => {
    if (card.need === "business_profile" && !NEED_DESKS[card.need].some(hasDesk)) {
      showPaywall();
      return;
    }
    setBusy(card.need);
    setError(null);
    try {
      if (card.need === "business_profile") {
        if (!gbp) throw new Error("Google Business Profile is not available for this website.");
        await connectApp(gbp.desk, gbp.app);
        await apps.refresh();
      } else {
        await openGoogleSignIn(GOOGLE_SOURCE[card.need]);
        await google.refresh();
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Meelu could not start the sign-in. Try again.");
    } finally {
      setBusy(null);
    }
  };

  const open = visible.filter((c) => c.state !== "ok").length;
  const hot = stage === "just";
  const title =
    hot && open > 0
      ? "Connect Google now so your first brief includes its data"
      : open === 0
        ? "All set, your agents have what they need"
        : open === 1
          ? "Connect one more app to let more agents work"
          : `Connect ${open} more apps to let more agents work`;

  return (
    <section
      aria-label="Connections your agents need"
      className={cn(
        "flex flex-col gap-3.5 rounded-[18px]",
        hot
          ? "border-2 border-[#818cf8] bg-[#f5f7ff] p-6 shadow-[0_12px_32px_rgba(79,70,229,.10)]"
          : "border border-[#fcd34d] bg-panel px-[22px] py-5 shadow-[0_8px_24px_rgba(180,83,9,.06)]",
      )}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2.5">
        <h2 className="font-display text-lg font-bold text-ink">{title}</h2>
        <span className="text-[13px] text-faint">
          {hot
            ? "Your agents are taking their first look now, and each connection gives them more data. Meelu only reads from these apps."
            : "Meelu only reads from these apps and never changes anything there without asking you."}
        </span>
      </div>
      {(error || google.error || apps.error) && (
        <p className="text-sm text-bad">{error ?? google.error ?? apps.error}</p>
      )}
      <div className="grid gap-3 [grid-template-columns:repeat(auto-fit,minmax(250px,1fr))]">
        {visible.map((c) => (
          <ConnectionCard
            key={c.need}
            card={c}
            early={stage !== "settled"}
            hot={hot}
            busy={busy === c.need}
            onConnect={() => void connect(c)}
            onHide={() => setHidden([...hidden, c.need])}
            onPicked={async () => {
              await google.refresh();
              onChanged();
            }}
          />
        ))}
      </div>
      <ComposioNote />
      {hiddenLine}
    </section>
  );
}

function ConnectionCard({
  card,
  early,
  hot,
  busy,
  onConnect,
  onHide,
  onPicked,
}: {
  card: Card;
  early: boolean;
  hot: boolean;
  busy: boolean;
  onConnect: () => void;
  onHide: () => void;
  onPicked: () => Promise<void>;
}) {
  const waitingNames = card.waiting.map((a) => a.name);
  const runningNames = card.running.map((a) => a.name);
  const ok = card.state === "ok";
  const statusText: Record<CardState, string> = {
    off: "Not connected",
    waiting: "Waiting for sign-in",
    "pick-property": "Connected · Pick a property",
    "pick-location": "Connected · Pick a location",
    ok: "Connected",
  };

  return (
    <article
      className={cn(
        "flex flex-col gap-2.5 rounded-[14px] border p-4",
        ok ? "border-[#a7f3d0] bg-[#f0fdf4]" : hot ? "border-edge bg-panel" : "border-edge bg-[#fffdf7]",
      )}
    >
      <div className="flex items-center gap-3">
        <BrandIcon app={BRAND[card.need]} name={card.name} size={40} />
        <div className="min-w-0 flex-1">
          <div className="font-bold text-ink">{card.name}</div>
          <div className="text-xs text-faint">{statusText[card.state]}</div>
        </div>
      </div>
      {ok ? (
        <p className="text-sm text-[#065f46]">
          {early && READING_HISTORY[card.need]
            ? `Connected. ${READING_HISTORY[card.need]}`
            : `Connected. ${nameList(waitingNames, 1)} ${waitingNames.length === 1 ? "starts" : "start"} on the next run.`}
        </p>
      ) : (
        <>
          <p className="text-sm text-[#334155]">
            {nameList(waitingNames)} {waitingNames.length === 1 ? "waits" : "wait"} for it.
            {runningNames.length > 0 &&
              ` ${nameList(runningNames, 2)} ${runningNames.length === 1 ? "keeps" : "keep"} running without it.`}
          </p>
          {card.state === "pick-property" ? (
            <AnalyticsPropertyPicker current={null} onPicked={onPicked} />
          ) : (
            <div className="flex flex-wrap items-center gap-1.5">
              {card.state === "pick-location" ? (
                <Link
                  href="/dashboard/local"
                  className="inline-flex min-h-10 items-center rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi"
                >
                  Pick your location
                </Link>
              ) : (
                <button
                  type="button"
                  onClick={onConnect}
                  disabled={busy}
                  className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
                >
                  {busy && <Loader2 size={14} className="animate-spin" aria-hidden />}
                  {card.state === "waiting" ? "Open sign-in again" : "Connect"}
                </button>
              )}
              <button
                type="button"
                onClick={onHide}
                className="inline-flex min-h-10 cursor-pointer items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2"
              >
                I don&apos;t use this
              </button>
            </div>
          )}
        </>
      )}
    </article>
  );
}
