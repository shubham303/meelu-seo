"use client";

import { useState, type ReactNode } from "react";
import { ComposioNote } from "@/features/connected-apps/composio-note";
import { Loader2 } from "lucide-react";
import { BrandIcon } from "@/features/connected-apps/brand";
import { appState, connectApp, useConnectedApps } from "@/features/connected-apps/connections";
import { AnalyticsPropertyPicker } from "@/features/google-sync/analytics-property-picker";
import {
  isWaitingForSignIn,
  openGoogleSignIn,
  useGoogleSources,
  type GoogleSource,
} from "@/features/google-sync/google-sync";
import { cn } from "@/lib/utils";
import { usePlan } from "@/features/plan/plan";

type ItemId = "gsc" | "ga" | "gbp";
type ItemState = "connected" | "waiting" | "off";

function Chip({ tone, children }: { tone: "good" | "warn" | "neutral"; children: ReactNode }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 text-xs font-semibold leading-5",
        tone === "good" && "bg-good/15 text-good",
        tone === "warn" && "bg-warn/10 text-warn",
        tone === "neutral" && "bg-panel2 text-sub",
      )}
    >
      {children}
    </span>
  );
}

function ConnectCard({
  icon,
  name,
  unlocks,
  note,
  state,
  skipped,
  busy,
  cta,
  onConnect,
  onSkip,
  onUndo,
  children,
}: {
  icon: string;
  name: string;
  unlocks: string;
  note: string;
  state: ItemState;
  skipped: boolean;
  busy: boolean;
  cta: string;
  onConnect?: () => void;
  onSkip: () => void;
  onUndo: () => void;
  children?: ReactNode;
}) {
  const done = state === "connected" || skipped;
  return (
    <div
      className={cn(
        "flex flex-wrap items-start gap-4 rounded-2xl border bg-panel p-5",
        state === "connected" ? "border-good/30 bg-good/5" : "border-edge",
      )}
    >
      <BrandIcon app={icon} name={name} />
      <div className="min-w-0 flex-[1_1_320px]">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-base font-bold text-ink">{name}</span>
          {state === "connected" && <Chip tone="good">Connected</Chip>}
          {state === "waiting" && <Chip tone="warn">Waiting for sign-in</Chip>}
          {skipped && state !== "connected" && <Chip tone="neutral">Skipped</Chip>}
        </div>
        <div className="mb-1.5 mt-0.5 text-sub">{unlocks}</div>
        <div className="text-[13px] text-faint">
          {state === "waiting"
            ? "Finish signing in on the new tab, and this card will update on its own."
            : note}
        </div>
        {children}
      </div>
      {!done && (
        <div className="flex items-center gap-2">
          {onConnect && (
            <button
              type="button"
              onClick={onConnect}
              disabled={busy}
              className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-[10px] bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-hi disabled:opacity-60"
            >
              {busy && <Loader2 size={14} className="animate-spin" />}
              {state === "waiting" ? "Open sign-in again" : cta}
            </button>
          )}
          <button
            type="button"
            onClick={onSkip}
            className="inline-flex min-h-10 cursor-pointer items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2"
          >
            Skip
          </button>
        </div>
      )}
      {skipped && state !== "connected" && (
        <button
          type="button"
          onClick={onUndo}
          className="inline-flex min-h-10 cursor-pointer items-center rounded-[10px] px-4 text-sm font-semibold text-sub hover:bg-panel2"
        >
          Change
        </button>
      )}
    </div>
  );
}

export function ConnectStep({ onDone }: { onDone: () => void }) {
  const { hasDesk } = usePlan();
  const withGoogle = hasDesk("seo") || hasDesk("analytics");
  const withProfile = hasDesk("local-seo");
  const google = useGoogleSources();
  const apps = useConnectedApps();
  const [skipped, setSkipped] = useState<Set<ItemId>>(() => new Set());
  const [busy, setBusy] = useState<ItemId | null>(null);
  const [error, setError] = useState<string | null>(null);

  const gsc = google.find("search-console");
  const ga = google.find("analytics");
  const gbp = (apps.data ?? []).find((a) => a.desk === "local-seo") ?? null;

  const googleState = (source: GoogleSource): ItemState => {
    const s = google.find(source);
    if (s?.connected) return "connected";
    if (isWaitingForSignIn(s)) return "waiting";
    return "off";
  };

  const skip = (id: ItemId) => setSkipped((prev) => new Set(prev).add(id));
  const undo = (id: ItemId) =>
    setSkipped((prev) => {
      const next = new Set(prev);
      next.delete(id);
      return next;
    });

  async function run(id: ItemId, work: () => Promise<void>) {
    setBusy(id);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong, so please try again.");
    } finally {
      setBusy(null);
    }
  }

  const gaState = googleState("analytics");
  const states: ItemState[] = [
    ...(withGoogle ? [googleState("search-console"), gaState] : []),
    ...(withProfile ? [appState(gbp)] : []),
  ];
  const connected = states.filter((s) => s === "connected").length;

  return (
    <main className="flex flex-1 justify-center px-4 pb-12 pt-6 sm:px-6">
      <div className="flex w-full max-w-[760px] flex-col gap-4">
        <div className="mb-2">
          <h1 className="mb-2 font-display text-[30px] font-bold leading-tight text-ink sm:text-[34px]">
            Give Meelu more to work with
          </h1>
          <p className="text-base text-sub">
            Each connection lets Meelu do more. You can skip any of them and connect it later in Settings.
            Meelu only reads your data and never changes anything without asking you.
          </p>
        </div>

        <ComposioNote />

        {error && <p className="text-sm text-bad">{error}</p>}

        {withGoogle && (
          <ConnectCard
            icon="search-console"
            name="Google Search Console"
            unlocks="Meelu can then find searches you almost win, pages worth writing, and titles that get few clicks."
            note="It shows what people search for to find you and where you appear in the results."
            state={googleState("search-console")}
            skipped={skipped.has("gsc")}
            busy={busy === "gsc" || !gsc}
            cta="Connect"
            onConnect={() =>
              void run("gsc", async () => {
                await openGoogleSignIn("search-console");
                await google.refresh();
              })
            }
            onSkip={() => skip("gsc")}
            onUndo={() => undo("gsc")}
          />
        )}

        {withGoogle && (
          <ConnectCard
            icon="analytics"
            name="Google Analytics"
            unlocks="Meelu can then explain what changed and why, and see the visitors and signups on each page."
            note={ga?.property ? `Property: ${ga.property}` : "Meelu asks you which property to use."}
            state={gaState}
            skipped={skipped.has("ga")}
            busy={busy === "ga" || !ga}
            cta="Connect"
            onConnect={() =>
              void run("ga", async () => {
                await openGoogleSignIn("analytics");
                await google.refresh();
              })
            }
            onSkip={() => skip("ga")}
            onUndo={() => undo("ga")}
          >
            {gaState === "connected" && !ga?.property && (
              <div className="mt-3">
                <AnalyticsPropertyPicker current={null} onPicked={() => google.refresh()} />
              </div>
            )}
          </ConnectCard>
        )}

        {withProfile && (
          <ConnectCard
            icon="google_business_profile"
            name="Google Business Profile"
            unlocks="Meelu can then reply to reviews, check your profile and track local searches."
            note="Connect it only if people find you on Google Maps, then pick your location on the Local page."
            state={appState(gbp)}
            skipped={skipped.has("gbp")}
            busy={busy === "gbp" || !gbp}
            cta="Connect"
            onConnect={
              gbp
                ? () =>
                    void run("gbp", async () => {
                      await connectApp(gbp.desk, gbp.app);
                      await apps.refresh();
                    })
                : undefined
            }
            onSkip={() => skip("gbp")}
            onUndo={() => undo("gbp")}
          />
        )}

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <span className="text-sub">
            {connected === 0
              ? "Without these, Meelu still checks your site and starts the agents that need nothing more."
              : "Connected apps give your agents more to work with from their first run."}
          </span>
          <button
            type="button"
            onClick={onDone}
            className="inline-flex min-h-12 cursor-pointer items-center rounded-xl bg-accent px-6 text-[15px] font-semibold text-white hover:bg-accent-hi"
          >
            Go to my home page
          </button>
        </div>
      </div>
    </main>
  );
}
