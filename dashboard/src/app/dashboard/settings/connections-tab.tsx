"use client";

import { useState, type ReactNode } from "react";
import { Loader2 } from "lucide-react";
import { ConfirmDelete, Spinner } from "@/components/ui";
import { BrandIcon } from "@/features/connected-apps/brand";
import {
  appState,
  connectApp,
  disconnectApp,
  useConnectedApps,
  type AppConnections,
} from "@/features/connected-apps/connections";
import { AnalyticsPropertyPicker } from "@/features/google-sync/analytics-property-picker";
import {
  disconnectGoogle,
  isWaitingForSignIn,
  openGoogleSignIn,
  useGoogleSources,
  type GoogleSourceStatus,
} from "@/features/google-sync/google-sync";
import { useCurrentSite } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import { usePlan } from "@/features/plan/plan";

export const CONNECTION_GROUP_DESKS = ["social", "cms", "email", "issues", "crm", "docs", "community"];

const GROUPS: { desk: string; title: string; blurb: string }[] = [
  {
    desk: "social",
    title: "Social",
    blurb: "Meelu posts only the text you approve on X and LinkedIn, and then reads the numbers for each post.",
  },
  {
    desk: "cms",
    title: "Website editor (CMS)",
    blurb: "Meelu saves pages as drafts in your CMS, and in Webflow it publishes a page live only when you ask.",
  },
  {
    desk: "email",
    title: "Email",
    blurb: "Meelu saves draft emails and newsletters, and it sends an email only after you approve it.",
  },
  {
    desk: "issues",
    title: "Issue trackers",
    blurb: "Meelu sends a fix to your developers as an issue, but only after you approve it.",
  },
  { desk: "crm", title: "CRM", blurb: "Meelu adds only the contacts you approve." },
  {
    desk: "docs",
    title: "Docs",
    blurb: "Meelu reads your pages and adds new pages, rows and comments, but it never edits what you wrote.",
  },
  {
    desk: "community",
    title: "Community",
    blurb: "Meelu posts on Reddit from your own account, and only what you approve.",
  },
];

type State = "connected" | "waiting" | "off" | "broken";

const STATE_CHIP: Record<State, { text: string; cls: string }> = {
  connected: { text: "Connected", cls: "bg-good/10 text-good" },
  waiting: { text: "Waiting for sign-in", cls: "bg-warn/10 text-warn" },
  off: { text: "Not connected", cls: "bg-panel2 text-sub" },
  broken: { text: "Needs a new sign-in", cls: "bg-bad/10 text-bad" },
};

function ConnCard({
  app,
  name,
  state,
  what,
  detail,
  actions,
  children,
}: {
  app: string;
  name: string;
  state: State;
  what: string;
  detail?: string | null;
  actions: ReactNode;
  children?: ReactNode;
}) {
  const chip = STATE_CHIP[state];
  return (
    <div className="flex flex-col gap-2 rounded-2xl border border-edge bg-panel p-[18px]">
      <div className="flex items-center gap-3">
        <BrandIcon app={app} name={name} size={36} />
        <span className="min-w-0 flex-1 truncate font-bold text-ink">{name}</span>
        <span className={cn("shrink-0 rounded-full px-2.5 text-xs font-semibold leading-5", chip.cls)}>
          {chip.text}
        </span>
      </div>
      {what && <div className="text-[13px] text-sub">{what}</div>}
      {detail && <div className="truncate font-mono text-xs text-faint">{detail}</div>}
      {children}
      <div className="mt-auto flex flex-wrap gap-2 pt-1">{actions}</div>
    </div>
  );
}

function ActionButton({
  onClick,
  busy,
  danger,
  children,
}: {
  onClick: () => void;
  busy?: boolean;
  danger?: boolean;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={busy}
      className={cn(
        "inline-flex min-h-9 cursor-pointer items-center gap-2 rounded-[10px] border border-edge2 bg-panel px-3.5 text-sm font-semibold hover:bg-panel2 disabled:opacity-60",
        danger ? "text-bad" : "text-ink",
      )}
    >
      {busy && <Loader2 size={13} className="animate-spin" />}
      {children}
    </button>
  );
}

function googleState(s: GoogleSourceStatus): State {
  if (s.connected) return "connected";
  if (isWaitingForSignIn(s)) return "waiting";
  if (s.status) return "broken";
  return "off";
}

function connectedAppState(app: AppConnections): State {
  const state = appState(app);
  if (state !== "off") return state;
  return app.connections.length > 0 ? "broken" : "off";
}

const GOOGLE_WHAT: Record<string, string> = {
  "search-console": "See what people search to find you, how often you show up and how many clicks you get.",
  analytics: "See your visitors, where they come from and how many sign up.",
};

type Removal =
  | { kind: "google"; source: GoogleSourceStatus }
  | { kind: "app"; app: AppConnections; connectionId: string };

export function ConnectionsTab() {
  const site = useCurrentSite();
  const google = useGoogleSources();
  const apps = useConnectedApps();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [removing, setRemoving] = useState<Removal | null>(null);
  const [changingProperty, setChangingProperty] = useState(false);
  const { hasDesk } = usePlan();

  if (!site) return <p className="text-sub">Add a website first, from the website menu.</p>;

  async function run(key: string, work: () => Promise<unknown>) {
    setBusy(key);
    setError(null);
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
    } finally {
      setBusy(null);
    }
  }

  const appList = apps.data ?? [];
  const gbp = hasDesk("local-seo") ? appList.find((a) => a.desk === "local-seo") : undefined;
  const withGoogleData = hasDesk("seo") || hasDesk("analytics");
  const googleSources = withGoogleData ? (google.sources ?? []) : [];
  const showGoogle = withGoogleData || hasDesk("local-seo");

  const appCard = (app: AppConnections, what: string) => {
    const state = connectedAppState(app);
    const live = app.connections.find((c) => c.status === "ACTIVE") ?? app.connections[0];
    const key = `${app.desk}/${app.app}`;
    return (
      <ConnCard
        key={key}
        app={app.app}
        name={app.name}
        state={state}
        what={what}
        detail={live?.label}
        actions={
          <>
            {state !== "connected" && (
              <ActionButton
                busy={busy === key}
                onClick={() =>
                  void run(key, async () => {
                    await connectApp(app.desk, app.app);
                    await apps.refresh();
                  })
                }
              >
                {state === "waiting" ? "Open sign-in again" : state === "broken" ? "Sign in again" : "Connect"}
              </ActionButton>
            )}
            {live && (
              <ActionButton danger onClick={() => setRemoving({ kind: "app", app, connectionId: live.connectionId })}>
                {state === "connected" ? "Disconnect" : "Cancel"}
              </ActionButton>
            )}
          </>
        }
      />
    );
  };

  return (
    <div className="flex flex-col gap-7">
      <p className="text-sub">
        Each website connects its own accounts, and Composio handles the sign-in and keeps you logged in. Meelu
        reads your Google data every day and asks you before it changes anything.
      </p>
      {(error || google.error || apps.error) && (
        <p className="text-sm text-bad">{error ?? google.error ?? apps.error}</p>
      )}

      {showGoogle && (
        <section>
          <h2 className="mb-3 font-display text-lg font-bold text-ink">Google</h2>
          {!google.sources || !apps.data ? (
            <Spinner className="py-8" />
          ) : (
            <div className="grid gap-3 [grid-template-columns:repeat(auto-fill,minmax(300px,1fr))]">
              {googleSources.map((s) => {
                const state = googleState(s);
                const picking = s.source === "analytics" && state === "connected" && (!s.property || changingProperty);
                return (
                  <ConnCard
                    key={s.source}
                    app={s.source}
                    name={s.name}
                    state={state}
                    what={GOOGLE_WHAT[s.source]}
                    detail={s.property ? `Property: ${s.property}` : s.label}
                    actions={
                      <>
                        {state !== "connected" && (
                          <ActionButton
                            busy={busy === s.source}
                            onClick={() =>
                              void run(s.source, async () => {
                                await openGoogleSignIn(s.source);
                                await google.refresh();
                              })
                            }
                          >
                            {state === "waiting" ? "Open sign-in again" : state === "broken" ? "Sign in again" : "Connect"}
                          </ActionButton>
                        )}
                        {s.source === "analytics" && state === "connected" && s.property && !changingProperty && (
                          <ActionButton onClick={() => setChangingProperty(true)}>Change property</ActionButton>
                        )}
                        {s.status && (
                          <ActionButton danger onClick={() => setRemoving({ kind: "google", source: s })}>
                            {state === "connected" ? "Disconnect" : "Cancel"}
                          </ActionButton>
                        )}
                      </>
                    }
                  >
                    {picking && (
                      <AnalyticsPropertyPicker
                        current={s.property}
                        onCancel={s.property ? () => setChangingProperty(false) : undefined}
                        onPicked={async () => {
                          setChangingProperty(false);
                          await google.refresh();
                        }}
                      />
                    )}
                  </ConnCard>
                );
              })}
              {gbp &&
                appCard(
                  gbp,
                  "This turns on the Local desk, which checks your reviews, your profile and local searches. You pick the location on the Local page.",
                )}
            </div>
          )}
        </section>
      )}

      {GROUPS.filter((g) => hasDesk(g.desk)).map((g) => {
        const members = appList.filter((a) => a.desk === g.desk);
        if (members.length === 0) return null;
        return (
          <section key={g.desk}>
            <h2 className="font-display text-lg font-bold text-ink">{g.title}</h2>
            <p className="mb-3 text-[13px] text-faint">{g.blurb}</p>
            <div className="grid gap-3 [grid-template-columns:repeat(auto-fill,minmax(300px,1fr))]">
              {members.map((a) => appCard(a, ""))}
            </div>
          </section>
        );
      })}

      <ConfirmDelete
        open={removing !== null}
        onClose={() => setRemoving(null)}
        what={
          removing?.kind === "google"
            ? `the ${removing.source.name} connection`
            : removing
              ? `the ${removing.app.name} connection`
              : "connection"
        }
        onConfirm={async () => {
          if (!removing) return;
          try {
            if (removing.kind === "google") {
              await disconnectGoogle(removing.source.source);
              await google.refresh();
            } else {
              await disconnectApp(removing.connectionId);
              await apps.refresh();
            }
          } catch (e) {
            setError(e instanceof Error ? e.message : "Could not disconnect.");
          }
        }}
      />
    </div>
  );
}
