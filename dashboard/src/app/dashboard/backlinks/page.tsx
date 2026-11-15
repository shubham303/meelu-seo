"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Chip, Page, useAskMeelu } from "@/components/page";
import { PlainButton, Section, ViewPanel, ViewTile } from "@/components/view-tiles";
import { Spinner } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { compact } from "@/lib/numbers";
import { cn, formatRelative } from "@/lib/utils";
import { plainChips } from "@/features/prompt-chips/lib";
import type { BacklinkOpportunity, BacklinkSummary, BacklinkTarget, OwnBacklink } from "./types";

const ASK_ACTION = "ask-backlinks";
const STARTERS = plainChips([
  "Which of these sites should I ask first?",
  "Why do these sites link to my competitors?",
  "Find pages that mention me without a link",
]);
const OPP_STEP = 12;
const LINKS_STEP = 25;
const MAX_PAGE_SIZE = 100;

type View = "" | "all" | "comp";
type OppState = "working" | "hidden";

interface Competitor {
  id: string;
  domain: string;
  domainRank?: number;
}

function letterColor(domain: string): { bg: string; fg: string } {
  const palette = [
    { bg: "#fef3c7", fg: "#92400e" },
    { bg: "#ffedd5", fg: "#9a3412" },
    { bg: "#fee2e2", fg: "#991b1b" },
    { bg: "#e0e7ff", fg: "#3730a3" },
    { bg: "#dcfce7", fg: "#166534" },
    { bg: "#e2e8f0", fg: "#1e293b" },
  ];
  let n = 0;
  for (const ch of domain) n = (n + ch.charCodeAt(0)) % palette.length;
  return palette[n];
}

function pathOf(url: string): string {
  try {
    const u = new URL(url);
    return u.pathname + u.search || "/";
  } catch {
    return url;
  }
}

function emailMessage(o: BacklinkOpportunity): string {
  const facts = [
    `I want to ask ${o.domain} for a link to my site.`,
    o.linksTo.length > 0 ? `They link to ${o.linksTo.join(", ")} but not to me.` : "",
    o.exampleUrl ? `One of their linking pages: ${o.exampleUrl}${o.exampleAnchor ? ` (link text "${o.exampleAnchor}")` : ""}.` : "",
    o.note ? `My note about them: ${o.note}` : "",
  ].filter(Boolean);
  return [
    ...facts,
    "",
    "Read that site and work out why it links to others, which page on my site deserves the link, and who the right person to write to is (name and email or contact page, only if you can find it).",
    "Then write a short, honest email in my voice. If I have an email account connected, load the email desk and save it there as a draft once I approve it. Never send it.",
  ].join("\n");
}

export default function BacklinksPage() {
  const ask = useAskMeelu();
  const [view, setView] = useState<View>("");
  const [oppSize, setOppSize] = useState(OPP_STEP);
  const [oppStates, setOppStates] = useState<Record<string, OppState>>({});
  const [error, setError] = useState<string | null>(null);

  const summary = useApi<BacklinkSummary>("/api/v1/site/backlinks/summary");
  const targets = useApi<BacklinkTarget[]>("/api/v1/site/backlinks/targets");
  const competitors = useApi<Competitor[]>("/api/v1/site/seo/competitors");
  const opportunities = usePagedApi<BacklinkOpportunity>(
    `/api/v1/site/backlinks/opportunities?page=1&page_size=${oppSize}`,
  );

  const ownDomain = summary.data?.domain;
  const checked = (targets.data ?? []).filter((t) => t.domain !== ownDomain);
  const top = [...checked].sort((a, b) => b.backlinks - a.backlinks)[0];
  const own = (targets.data ?? []).find((t) => t.domain === ownDomain);
  const oppTotal = opportunities.data?.pagination.total ?? 0;
  const opps = opportunities.data?.data ?? [];

  const reload = () => {
    void summary.refresh();
    void targets.refresh();
    void competitors.refresh();
    void opportunities.refresh();
  };

  const pick = (next: View) => setView((v) => (v === next ? "" : next));

  const draftEmail = (o: BacklinkOpportunity) => {
    setOppStates((s) => ({ ...s, [o.domain]: "working" }));
    ask({
      askAction: ASK_ACTION,
      askTitle: `Ask ${o.domain} for a link`,
      askHint: "Meelu reads the site, finds who to write to and drafts the email, and you decide whether to send it.",
      autoStart: emailMessage(o),
      taskKey: `backlink-email:${o.domain}`,
    });
  };

  const notRelevant = async (o: BacklinkOpportunity) => {
    setError(null);
    try {
      await api("/api/v1/site/backlinks/opportunities/dismiss", { method: "POST", body: { domains: [o.domain] } });
      setOppStates((s) => ({ ...s, [o.domain]: "hidden" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    }
  };

  const linkingSites = summary.data?.linkingSites ?? 0;
  const dofollowShare =
    summary.data && summary.data.linkingSites
      ? Math.round((summary.data.dofollowSites / summary.data.linkingSites) * 100)
      : null;

  return (
    <PageEnter>
      <Page
        title="Backlinks"
        subtitle="See the websites that link to you and the ones that could, because links from trusted sites help you rank on Google."
        askAction={ASK_ACTION}
        askTitle="Ask Meelu — Backlinks"
        askChips={STARTERS}
        askHint="Ask which sites to ask for a link, why they link to your competitors, or how your links compare."
      >
        <div className="grid gap-3 md:grid-cols-3">
          <ViewTile
            label="Sites linking to you"
            value={summary.data ? compact(linkingSites) : "—"}
            sub={
              summary.data?.fetchedAt
                ? `${dofollowShare ?? 0}% count for Google · checked ${formatRelative(summary.data.fetchedAt)}`
                : "Meelu checks this when you first look up a competitor"
            }
            tone="good"
            selected={view === "all"}
            onClick={() => pick("all")}
          />
          <ViewTile
            label={top ? `${top.domain} has` : "You vs your competitors"}
            value={top ? compact(top.backlinks) : String(checked.length)}
            sub={
              top
                ? own
                  ? top.backlinks > own.backlinks
                    ? `${compact(top.backlinks - own.backlinks)} more links than you`
                    : "Fewer links than you"
                  : "links found"
                : "No competitor looked up yet"
            }
            tone="warn"
            selected={view === "comp"}
            onClick={() => pick("comp")}
          />
          <ViewTile
            label="Sites that could link to you"
            value={opportunities.data ? compact(oppTotal) : "—"}
            sub="Best first · Meelu drafts the email and you send it"
            tone="accent"
            hint="See below ↓"
            onClick={() => {
              setView("");
              document.getElementById("opps")?.scrollIntoView({ behavior: "smooth" });
            }}
          />
        </div>

        {view === "all" && <LinkingSites summary={summary.data} onClose={() => setView("")} />}
        {view === "comp" && (
          <Competitors
            ownDomain={ownDomain}
            targets={targets.data ?? []}
            competitors={competitors.data ?? []}
            onChanged={reload}
            onClose={() => setView("")}
          />
        )}

        <Section title="Sites that could link to you" aside="Best first, and Meelu drafts the email for you to send">
          <div id="opps" className="scroll-mt-6" />
          {(error ?? opportunities.error) && <p className="text-sm text-bad">{error ?? opportunities.error}</p>}
          {opportunities.loading && !opportunities.data ? (
            <Spinner />
          ) : !opportunities.data ? null : opps.length === 0 ? (
            <div className="rounded-2xl border border-edge bg-panel p-6 text-sub">
              {checked.length === 0 ? (
                <>
                  There is nothing here yet. Look up who links to a competitor under{" "}
                  <button type="button" onClick={() => setView("comp")} className="font-semibold text-accent-hi cursor-pointer">
                    You vs your competitors
                  </button>
                  , or add a site you have in mind below.
                </>
              ) : (
                "No sites are left, because each one already links to you or you marked it as not relevant."
              )}
            </div>
          ) : (
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
              {opps.map((o) => (
                <OpportunityCard
                  key={o.domain}
                  o={o}
                  state={oppStates[o.domain]}
                  onDraft={() => draftEmail(o)}
                  onNo={() => void notRelevant(o)}
                />
              ))}
            </div>
          )}
          {opportunities.data?.pagination.has_next && oppSize < MAX_PAGE_SIZE && (
            <div>
              <PlainButton onClick={() => setOppSize((n) => Math.min(MAX_PAGE_SIZE, n + OPP_STEP))}>Show more</PlainButton>
            </div>
          )}
          <AddSite onAdded={() => void opportunities.refresh()} />
        </Section>
      </Page>
    </PageEnter>
  );
}

function OpportunityCard({
  o,
  state,
  onDraft,
  onNo,
}: {
  o: BacklinkOpportunity;
  state?: OppState;
  onDraft: () => void;
  onNo: () => void;
}) {
  const color = letterColor(o.domain);
  const kind = o.added
    ? "Added by you"
    : o.linksTo.length > 1
      ? `Links to ${o.linksTo.length} competitors`
      : "Links to a competitor";
  const why =
    o.note ??
    (o.linksTo.length > 0
      ? `Links to ${o.linksTo.slice(0, 3).join(", ")}${o.linksTo.length > 3 ? ` and ${o.linksTo.length - 3} more` : ""}, not to you.`
      : "You added this site as one that could link to you.");
  return (
    <div className={cn("flex flex-col gap-3 rounded-2xl border border-edge bg-panel p-[18px]", state === "hidden" && "opacity-60")}>
      <div className="flex items-center gap-3">
        <div
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] font-display font-bold"
          style={{ background: color.bg, color: color.fg }}
          aria-hidden
        >
          {o.domain.charAt(0).toUpperCase()}
        </div>
        <div className="min-w-0 flex-1">
          <a
            href={`https://${o.domain}`}
            target="_blank"
            rel="noreferrer"
            className="inline-flex max-w-full items-center gap-1 truncate font-semibold text-ink hover:text-accent"
          >
            <span className="truncate">{o.domain}</span>
            <ExternalLink size={11} className="shrink-0 text-faint" />
          </a>
          <div className="text-xs text-faint">{o.domainRank != null ? `Trust ${o.domainRank} / 100` : "Trust not known"}</div>
        </div>
        <Chip className={o.added ? "bg-accent-soft text-accent-hi" : "bg-[#fffbeb] text-warn"}>{kind}</Chip>
      </div>
      <p className="text-[14px] text-sub">{why}</p>
      {o.exampleUrl && !o.added && (
        <a
          href={o.exampleUrl}
          target="_blank"
          rel="noreferrer"
          className="truncate text-xs text-faint hover:text-accent"
          title={o.exampleUrl}
        >
          Their page: {o.exampleUrl.replace(/^https?:\/\//, "")}
        </a>
      )}
      <div className="mt-auto">
        {state === "working" ? (
          <div className="flex items-center gap-2 text-[13px] font-semibold text-accent-hi">
            <span className="h-2 w-2 animate-pulse rounded-full bg-accent" aria-hidden />
            Meelu is working on it, so check the chat.
          </div>
        ) : state === "hidden" ? (
          <div className="text-[13px] text-faint">This site is hidden and Meelu will not show it again.</div>
        ) : (
          <div className="flex flex-wrap gap-2">
            <PlainButton variant="primary" onClick={onDraft}>
              Draft the email
            </PlainButton>
            <PlainButton variant="ghost" onClick={onNo}>
              Not relevant
            </PlainButton>
          </div>
        )}
      </div>
    </div>
  );
}

function LinkingSites({ summary, onClose }: { summary: BacklinkSummary | null; onClose: () => void }) {
  const [size, setSize] = useState(LINKS_STEP);
  const [query, setQuery] = useState("");
  const paged = usePagedApi<OwnBacklink>(`/api/v1/site/backlinks/own?page=1&page_size=${size}`);
  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (paged.data?.data ?? []).filter((b) => !q || b.backlinkingDomain.toLowerCase().includes(q));
  }, [paged.data, query]);
  const total = paged.data?.pagination.total ?? 0;

  return (
    <ViewPanel
      title="Sites linking to you"
      subtitle={
        summary?.fetchedAt
          ? `${compact(summary.linkingSites)} websites, ${compact(total)} links in total, strongest first. Meelu leaves out spammy and paid links.`
          : "Meelu looks up your links when you first look up a competitor."
      }
      onClose={onClose}
    >
      <label className="sr-only" htmlFor="find-linking-site">
        Find a linking site
      </label>
      <input
        id="find-linking-site"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Find a site"
        className="mb-3 h-9 w-full max-w-xs rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
      />
      {paged.error && <p className="mb-2 text-sm text-bad">{paged.error}</p>}
      {paged.loading && !paged.data ? (
        <Spinner />
      ) : !paged.data ? null : rows.length === 0 ? (
        <p className="py-4 text-sm text-sub">{query ? "No site matches." : "No links found yet."}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] border-collapse text-[13.5px]">
            <thead>
              <tr className="text-left text-xs text-faint">
                <th className="border-b border-edge py-2 pr-3 font-semibold">Site</th>
                <th className="border-b border-edge px-3 py-2 text-right font-semibold">Trust</th>
                <th className="border-b border-edge px-3 py-2 font-semibold">Links to your page</th>
                <th className="border-b border-edge px-3 py-2 font-semibold">Link text</th>
                <th className="border-b border-edge px-3 py-2 font-semibold">Counts for Google</th>
                <th className="border-b border-edge py-2 pl-3 text-right font-semibold">First seen</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((b) => (
                <tr key={b.id} className="border-b border-edge last:border-0">
                  <td className="max-w-[220px] py-2.5 pr-3">
                    <a
                      href={b.backlinkingUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="block truncate font-semibold text-ink hover:text-accent"
                      title={b.backlinkingUrl}
                    >
                      {b.backlinkingDomain}
                    </a>
                  </td>
                  <td className="px-3 py-2.5 text-right tabular-nums text-sub">{b.domainRank ?? "—"}</td>
                  <td className="max-w-[220px] truncate px-3 py-2.5 text-sub">{pathOf(b.backlinkUrl)}</td>
                  <td className="max-w-[200px] truncate px-3 py-2.5 text-ink">{b.anchor ? `"${b.anchor}"` : "—"}</td>
                  <td className="px-3 py-2.5">
                    <Chip className={b.dofollow ? "bg-[#ecfdf5] text-good" : "bg-panel2 text-sub"}>
                      {b.dofollow ? "Yes" : "No"}
                    </Chip>
                  </td>
                  <td className="py-2.5 pl-3 text-right text-sub">
                    {b.firstSeen
                      ? new Date(b.firstSeen).toLocaleDateString(undefined, { month: "short", year: "numeric" })
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="mt-3 flex items-center justify-between text-[13px] text-faint">
        <span>
          Showing {rows.length} of {compact(total)}
        </span>
        {paged.data?.pagination.has_next && size < MAX_PAGE_SIZE && (
          <PlainButton onClick={() => setSize((n) => Math.min(MAX_PAGE_SIZE, n + LINKS_STEP))}>Show more</PlainButton>
        )}
      </div>
    </ViewPanel>
  );
}

function Competitors({
  ownDomain,
  targets,
  competitors,
  onChanged,
  onClose,
}: {
  ownDomain?: string;
  targets: BacklinkTarget[];
  competitors: Competitor[];
  onChanged: () => void;
  onClose: () => void;
}) {
  const fetched = new Map(targets.map((t) => [t.domain, t]));
  const domains = [
    ...competitors.map((c) => c.domain),
    ...targets.map((t) => t.domain).filter((d) => d !== ownDomain && !competitors.some((c) => c.domain === d)),
  ];
  const fetchedDomains = domains.filter((d) => fetched.has(d));
  const [selected, setSelected] = useState<string | null>(null);
  const current = selected ?? fetchedDomains[0] ?? null;
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const max = Math.max(1, ...targets.map((t) => t.backlinks));
  const own = ownDomain ? fetched.get(ownDomain) : undefined;

  const lookUp = async (domain: string) => {
    setBusy(domain);
    setError(null);
    try {
      await api("/api/v1/site/backlinks/fetch", { method: "POST", body: { domains: [domain] } });
      setSelected(domain);
      setDraft("");
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(null);
    }
  };

  const bars = [
    ...(ownDomain ? [{ domain: ownDomain, label: "You", n: own?.backlinks ?? null, you: true }] : []),
    ...domains.map((d) => ({ domain: d, label: d, n: fetched.get(d)?.backlinks ?? null, you: false })),
  ];

  return (
    <ViewPanel
      title="You vs your competitors"
      subtitle="This shows the links found for each site. Pick a competitor to see the sites that link to them but not to you."
      onClose={onClose}
    >
      {error && <p className="mb-3 text-sm text-bad">{error}</p>}
      {domains.length === 0 ? (
        <p className="mb-3 text-sm text-sub">
          You have no competitors yet. Add them on the{" "}
          <Link href="/dashboard/competitors" className="font-semibold text-accent-hi">
            Competitors
          </Link>{" "}
          page, or look up any site below.
        </p>
      ) : (
        <div className="mb-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {bars.map((b) => {
            const on = !b.you && b.domain === current;
            return (
              <div
                key={b.domain}
                className={cn(
                  "flex flex-col gap-1.5 rounded-xl border p-3",
                  on ? "border-accent bg-accent-soft" : "border-edge bg-bg",
                )}
              >
                <button
                  type="button"
                  disabled={b.you || b.n === null}
                  onClick={() => setSelected(b.domain)}
                  className="truncate text-left text-[13px] font-semibold text-ink disabled:cursor-default cursor-pointer"
                  title={b.domain}
                >
                  {b.label}
                </button>
                {b.n !== null ? (
                  <>
                    <div className="font-display text-xl font-bold text-ink">{compact(b.n)}</div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-edge">
                      <div
                        className="h-full rounded-full"
                        style={{ width: `${Math.round((b.n / max) * 100)}%`, background: b.you ? "#4f46e5" : "#94a3b8" }}
                      />
                    </div>
                  </>
                ) : (
                  <PlainButton disabled={busy !== null} onClick={() => void lookUp(b.domain)}>
                    {busy === b.domain ? "Looking up…" : "Look up links"}
                  </PlainButton>
                )}
              </div>
            );
          })}
        </div>
      )}

      <form
        className="mb-4 flex flex-wrap items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (draft.trim()) void lookUp(draft.trim());
        }}
      >
        <label className="sr-only" htmlFor="look-up-domain">
          Look up any site
        </label>
        <input
          id="look-up-domain"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Look up any site, e.g. rival.com"
          className="h-9 w-64 rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
        />
        <PlainButton type="submit" disabled={!draft.trim() || busy !== null}>
          {busy && busy === draft.trim() ? "Looking up…" : "Look up"}
        </PlainButton>
        {busy && <span className="text-[13px] text-faint">This can take a minute.</span>}
      </form>

      {current && <GapTable domain={current} />}
    </ViewPanel>
  );
}

function GapTable({ domain }: { domain: string }) {
  const paged = usePagedApi<BacklinkOpportunity>(
    `/api/v1/site/backlinks/opportunities?page=1&page_size=25&links_to=${encodeURIComponent(domain)}`,
  );
  const rows = paged.data?.data ?? [];
  return (
    <div>
      <div className="mb-2 text-[13px] font-semibold text-ink">
        These sites link to {domain} but not to you · {compact(paged.data?.pagination.total ?? 0)} sites
      </div>
      {paged.error && <p className="mb-2 text-sm text-bad">{paged.error}</p>}
      {paged.loading && !paged.data ? (
        <Spinner />
      ) : !paged.data ? null : rows.length === 0 ? (
        <p className="text-sm text-sub">No sites left for {domain}.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] border-collapse text-[13.5px]">
            <thead>
              <tr className="text-left text-xs text-faint">
                <th className="border-b border-edge py-2 pr-3 font-semibold">Site</th>
                <th className="border-b border-edge px-3 py-2 text-right font-semibold">Trust</th>
                <th className="border-b border-edge px-3 py-2 font-semibold">Their page</th>
                <th className="border-b border-edge py-2 pl-3 font-semibold">Also links to</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((o) => {
                const also = o.linksTo.filter((d) => d !== domain);
                return (
                  <tr key={o.domain} className="border-b border-edge last:border-0">
                    <td className="py-2.5 pr-3 font-semibold text-ink">{o.domain}</td>
                    <td className="px-3 py-2.5 text-right tabular-nums text-sub">{o.domainRank ?? "—"}</td>
                    <td className="max-w-[260px] px-3 py-2.5">
                      <a
                        href={o.exampleUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="block truncate text-sub hover:text-accent"
                        title={o.exampleUrl}
                      >
                        {o.exampleUrl.replace(/^https?:\/\//, "")}
                      </a>
                    </td>
                    <td className="py-2.5 pl-3 text-sub">{also.length ? also.join(", ") : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function AddSite({ onAdded }: { onAdded: () => void }) {
  const [domain, setDomain] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const add = async () => {
    setBusy(true);
    setError(null);
    try {
      await api("/api/v1/site/backlinks/prospects", {
        method: "POST",
        body: { domain: domain.trim(), note: note.trim() || null },
      });
      setDomain("");
      setNote("");
      onAdded();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form
      className="flex flex-wrap items-center gap-2 rounded-2xl border border-dashed border-edge2 p-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (domain.trim()) void add();
      }}
    >
      <span className="mr-1 text-[13px] font-semibold text-sub">Know a site that could link to you?</span>
      <label className="sr-only" htmlFor="prospect-domain">
        Site
      </label>
      <input
        id="prospect-domain"
        value={domain}
        onChange={(e) => setDomain(e.target.value)}
        placeholder="site.com"
        className="h-9 w-44 rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
      />
      <label className="sr-only" htmlFor="prospect-note">
        Why it fits
      </label>
      <input
        id="prospect-note"
        value={note}
        onChange={(e) => setNote(e.target.value)}
        placeholder="Why it fits (optional)"
        className="h-9 w-64 rounded-[10px] border border-edge2 bg-panel px-3 text-sm text-ink placeholder:text-faint focus:border-accent focus:outline-none"
      />
      <PlainButton type="submit" disabled={!domain.trim() || busy}>
        {busy ? "Adding…" : "Add it"}
      </PlainButton>
      {error && <span className="text-[13px] text-bad">{error}</span>}
    </form>
  );
}
