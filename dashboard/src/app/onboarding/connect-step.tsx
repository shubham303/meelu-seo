"use client";

import { useEffect, useState, type ReactNode } from "react";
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
import { getOwnKeys, saveOwnKey } from "@/features/llm-models/models";
import { cn } from "@/lib/utils";

type ItemId = "gsc" | "ga" | "gbp" | "key";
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
            ? "Finish signing in in the tab that opened. This updates on its own."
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
  const google = useGoogleSources();
  const apps = useConnectedApps();
  const [skipped, setSkipped] = useState<Set<ItemId>>(() => new Set());
  const [busy, setBusy] = useState<ItemId | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [keySaved, setKeySaved] = useState(false);
  const [apiKey, setApiKey] = useState("");

  useEffect(() => {
    let live = true;
    void getOwnKeys()
      .then((v) => {
        if (live && v.anthropic?.saved) setKeySaved(true);
      })
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, []);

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
      setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
    } finally {
      setBusy(null);
    }
  }

  const gaState = googleState("analytics");
  const states: ItemState[] = [
    googleState("search-console"),
    gaState,
    appState(gbp),
    keySaved ? "connected" : "off",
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
            Each connection turns on more of what Meelu can do. Skip any of them — you can connect later
            from Settings. Meelu only reads; it never changes anything without asking.
          </p>
        </div>

        {error && <p className="text-sm text-bad">{error}</p>}

        <ConnectCard
          icon="search-console"
          name="Google Search Console"
          unlocks="Turns on: searches you almost rank for, pages to write, titles that get few clicks."
          note="What people search to find you, and where you show up."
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

        <ConnectCard
          icon="analytics"
          name="Google Analytics"
          unlocks="Turns on: what changed and why, visitors and signups per page."
          note={ga?.property ? `Property: ${ga.property}` : "Meelu will ask which property to use."}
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

        <ConnectCard
          icon="google_business_profile"
          name="Google Business Profile"
          unlocks="Turns on: review replies, profile checks, local searches."
          note="Only if people find you on Google Maps. Pick the location on the Local page afterwards."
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

        <ConnectCard
          icon="anthropic"
          name="Your Claude API key"
          unlocks="Optional. Your agents and chat run on your own Anthropic account."
          note="Stored encrypted. Without it, Meelu uses its own AI and charges your credits."
          state={keySaved ? "connected" : "off"}
          skipped={skipped.has("key")}
          busy={busy === "key" || !apiKey.trim()}
          cta="Save key"
          onConnect={() =>
            void run("key", async () => {
              await saveOwnKey("anthropic", { apiKey: apiKey.trim() });
              setApiKey("");
              setKeySaved(true);
            })
          }
          onSkip={() => skip("key")}
          onUndo={() => undo("key")}
        >
          {!keySaved && !skipped.has("key") && (
            <div className="mt-2.5 flex flex-wrap gap-2">
              <label htmlFor="own-key" className="sr-only">
                Claude API key
              </label>
              <input
                id="own-key"
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="sk-ant-…"
                className="min-h-10 flex-[1_1_240px] rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink outline-none focus:border-accent"
              />
            </div>
          )}
        </ConnectCard>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <span className="text-sub">
            {connected === 0
              ? "Meelu can still check your site, backlinks and AI search without any of these."
              : `${connected} connected. More agents will run on the first look.`}
          </span>
          <button
            type="button"
            onClick={onDone}
            className="inline-flex min-h-12 cursor-pointer items-center rounded-xl bg-accent px-6 text-[15px] font-semibold text-white hover:bg-accent-hi"
          >
            Continue
          </button>
        </div>
      </div>
    </main>
  );
}
