"use client";

import Link from "next/link";
import { useState } from "react";
import { ExternalLink, RefreshCw, Trash2, X } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, Button, Card, Input, PageHeader, Select, Spinner, Tabs } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/backlinks";
import { AskButton } from "../ask-button";
import { BACKLINKS_ASK, PromptCards } from "./prompt-cards";
import type { Competitor } from "../seo/types";
import type { BacklinkOpportunity, BacklinkSummary, BacklinkTarget, OwnBacklink } from "./types";

const PAGE_SIZE = 25;

type Tab = "opportunities" | "domains" | "yours";

interface Paging {
  page: number;
  total_pages: number;
  has_prev: boolean;
  has_next: boolean;
}

export default function BacklinksPage() {
  const [tab, setTab] = useState<Tab>("opportunities");
  const [oppPage, setOppPage] = useState(1);
  const [ownPage, setOwnPage] = useState(1);
  const [linksTo, setLinksTo] = useState<string | null>(null);
  const opportunities = usePagedApi<BacklinkOpportunity>(
    `/api/v1/site/backlinks/opportunities?page=${oppPage}&page_size=${PAGE_SIZE}${
      linksTo ? `&links_to=${encodeURIComponent(linksTo)}` : ""
    }`,
  );
  const competitors = useApi<Competitor[]>("/api/v1/site/seo/competitors");
  const own = usePagedApi<OwnBacklink>(`/api/v1/site/backlinks/own?page=${ownPage}&page_size=${PAGE_SIZE}`);
  const summary = useApi<BacklinkSummary>("/api/v1/site/backlinks/summary");
  const targets = useApi<BacklinkTarget[]>("/api/v1/site/backlinks/targets");

  const reload = () => {
    void opportunities.refresh();
    void own.refresh();
    void summary.refresh();
    void targets.refresh();
    void competitors.refresh();
  };

  const ownDomain = summary.data?.domain;
  const checked = (targets.data ?? []).filter((t) => t.domain !== ownDomain);
  const competitorDomains = new Set((competitors.data ?? []).map((c) => c.domain));
  const filterBy = (domain: string | null) => {
    setLinksTo(domain);
    setOppPage(1);
    setTab("opportunities");
  };

  return (
    <PageEnter>
      <PageHeader
        title="Backlinks"
        description="Who links to your competitors and not to you, why they link, and which of your pages deserves the link. Meelu suggests; you decide who to ask."
        actions={
          <AskButton
            title="Ask — Backlinks"
            endpoint={BACKLINKS_ASK}
            hint="Ask which sites are worth asking for a link, why they link to competitors, or how your own links compare."
            suggestions={[...chips.opportunities(), ...chips.yours()]}
            onRan={reload}
          />
        }
      />

      <Tabs
        active={tab}
        onChange={(k) => setTab(k as Tab)}
        tabs={[
          { key: "opportunities", label: "Opportunities", count: linksTo ? undefined : opportunities.data?.pagination.total },
          {
            key: "domains",
            label: "Competitors & domains",
            count: new Set([...competitorDomains, ...checked.map((t) => t.domain)]).size,
          },
          { key: "yours", label: "Your backlinks", count: summary.data?.linkingSites },
        ]}
      />

      {tab === "opportunities" ? (
        <Opportunities
          paged={opportunities}
          fetchedAny={checked.length > 0}
          checked={checked.map((t) => t.domain)}
          competitorDomains={competitorDomains}
          linksTo={linksTo}
          onFilter={filterBy}
          onPage={setOppPage}
          onChanged={reload}
          onShowDomains={() => setTab("domains")}
        />
      ) : tab === "domains" ? (
        <Domains
          competitors={competitors.data ?? []}
          targets={checked}
          loading={(competitors.loading && !competitors.data) || (targets.loading && !targets.data)}
          onFilter={filterBy}
          onChanged={reload}
        />
      ) : (
        <Yours paged={own} summary={summary.data} onPage={setOwnPage} onChanged={reload} />
      )}
    </PageEnter>
  );
}

function Opportunities({
  paged,
  fetchedAny,
  checked,
  competitorDomains,
  linksTo,
  onFilter,
  onPage,
  onChanged,
  onShowDomains,
}: {
  paged: ReturnType<typeof usePagedApi<BacklinkOpportunity>>;
  fetchedAny: boolean;
  checked: string[];
  competitorDomains: Set<string>;
  linksTo: string | null;
  onFilter: (domain: string | null) => void;
  onPage: (update: (p: number) => number) => void;
  onChanged: () => void;
  onShowDomains: () => void;
}) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const rows = paged.data?.data ?? [];
  const total = paged.data?.pagination.total ?? 0;

  async function dismiss(domain: string) {
    setBusy(domain);
    setError(null);
    try {
      await api("/api/v1/site/backlinks/opportunities/dismiss", { method: "POST", body: { domains: [domain] } });
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(null);
    }
  }

  return (
    <>
      <PromptCards
        title="Find opportunities"
        hint="Pick a task. The agent reads the links and answers in chat."
        prompts={chips.opportunities()}
        onRan={onChanged}
      />
      {(paged.error || error) && <p className="mb-3 text-sm text-bad">{paged.error ?? error}</p>}
      {paged.loading && !paged.data ? (
        <Spinner className="py-12" />
      ) : (
        <Card className="overflow-hidden p-0">
          <div className="flex flex-wrap items-start justify-between gap-3 border-b border-edge px-4 py-4">
            <div>
              <h2 className="font-display text-lg text-ink">Opportunities</h2>
              <p className="text-xs text-sub">
                {linksTo
                  ? `${total} sites link to ${linksTo} and not to you.`
                  : `${total} sites. The ones you added come first, then those linking to the most competitors and checked domains.`}
              </p>
              {checked.length > 0 && (
                <div className="mt-2 flex items-center gap-2">
                  <label className="text-xs text-sub" htmlFor="opportunities-links-to">
                    Links to
                  </label>
                  <Select
                    id="opportunities-links-to"
                    className="w-56"
                    value={linksTo ?? ""}
                    onChange={(e) => onFilter(e.target.value || null)}
                  >
                    <option value="">Any domain</option>
                    {checked.map((d) => (
                      <option key={d} value={d}>
                        {d}
                        {competitorDomains.has(d) ? " (competitor)" : ""}
                      </option>
                    ))}
                  </Select>
                </div>
              )}
            </div>
            <AddSite onAdded={onChanged} />
          </div>
          {rows.length === 0 ? (
            <p className="px-4 py-8 text-center text-sm text-sub">
              {fetchedAny ? (
                "No opportunities left. Every site on the list links you already, or was dismissed."
              ) : (
                <>
                  Add a site above, or fetch the backlinks of a competitor or any other domain under{" "}
                  <button type="button" onClick={onShowDomains} className="text-accent hover:text-accent-hi">
                    Competitors &amp; domains
                  </button>{" "}
                  to see who links to them.
                </>
              )}
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] border-collapse text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase tracking-wide text-sub">
                    <th className="px-4 py-2.5 font-medium">Site</th>
                    <th className="px-3 py-2.5 font-medium">Links to</th>
                    <th className="px-3 py-2.5 text-right font-medium">Domain rank</th>
                    <th className="px-3 py-2.5 text-right font-medium">Spam</th>
                    <th className="px-3 py-2.5 font-medium">Their link</th>
                    <th className="px-4 py-2.5">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((o) => (
                    <tr key={o.domain} className="border-t border-edge align-top">
                      <td className="max-w-xs px-4 py-3">
                        <span className="flex flex-wrap items-center gap-2">
                          <SiteLink domain={o.domain} />
                          {o.added && <Badge tone="accent">Added by you</Badge>}
                        </span>
                        {o.note && <span className="mt-0.5 block text-xs text-sub">{o.note}</span>}
                      </td>
                      <td className="px-3 py-3">
                        {o.linksTo.length ? (
                          <span className="flex flex-wrap gap-1">
                            {o.linksTo.map((d) => (
                              <button
                                key={d}
                                type="button"
                                title={`Only sites linking to ${d}`}
                                onClick={() => onFilter(d)}
                              >
                                <Badge tone={competitorDomains.has(d) ? "accent" : "neutral"}>{d}</Badge>
                              </button>
                            ))}
                          </span>
                        ) : (
                          <span className="text-faint">—</span>
                        )}
                      </td>
                      <td className="px-3 py-3 text-right tabular-nums text-ink">{o.domainRank ?? "—"}</td>
                      <td className="px-3 py-3 text-right tabular-nums text-sub">
                        {o.domainSpamScore ?? o.backlinkSpamScore ?? "—"}
                      </td>
                      <td className="max-w-xs px-3 py-3">
                        <a
                          href={o.exampleUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="flex items-center gap-1 font-mono text-xs text-sub hover:text-accent"
                        >
                          <span className="truncate">{o.exampleUrl.replace(/^https?:\/\//, "")}</span>
                          <ExternalLink size={11} className="shrink-0" />
                        </a>
                        {o.exampleAnchor && <span className="mt-0.5 block text-xs text-faint">anchor “{o.exampleAnchor}”</span>}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <Button variant="ghost" size="sm" disabled={busy !== null} onClick={() => void dismiss(o.domain)}>
                          <X size={13} /> {busy === o.domain ? "Dismissing…" : "Dismiss"}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <Pager pagination={paged.data?.pagination} onPage={onPage} />
        </Card>
      )}
    </>
  );
}

function Yours({
  paged,
  summary,
  onPage,
  onChanged,
}: {
  paged: ReturnType<typeof usePagedApi<OwnBacklink>>;
  summary: BacklinkSummary | null;
  onPage: (update: (p: number) => number) => void;
  onChanged: () => void;
}) {
  const rows = paged.data?.data ?? [];
  const stats = summary
    ? [
        { label: "Linking sites", value: summary.linkingSites.toLocaleString() },
        {
          label: "Dofollow",
          value: summary.linkingSites ? `${Math.round((summary.dofollowSites / summary.linkingSites) * 100)}%` : "—",
          hint: "of linking sites",
        },
        { label: "Median domain rank", value: summary.medianDomainRank ?? "—", hint: "of linking sites" },
        { label: "Pages linked", value: summary.pagesLinked.toLocaleString() },
      ]
    : [];

  return (
    <>
      {stats.length > 0 && (
        <div className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
          {stats.map((s) => (
            <Card key={s.label} className="p-4">
              <div className="text-xs uppercase tracking-wide text-sub">{s.label}</div>
              <div className="mt-1 text-2xl font-semibold text-ink">{s.value}</div>
              {s.hint && <div className="mt-0.5 text-xs text-faint">{s.hint}</div>}
            </Card>
          ))}
        </div>
      )}
      <PromptCards
        title="Understand your links"
        hint="Answers in chat, grounded in the stored links."
        prompts={chips.yours()}
        onRan={onChanged}
      />
      {paged.error && <p className="mb-3 text-sm text-bad">{paged.error}</p>}
      {paged.loading && !paged.data ? (
        <Spinner className="py-12" />
      ) : (
        <Card className="overflow-hidden p-0">
          <div className="border-b border-edge px-4 py-4">
            <h2 className="font-display text-lg text-ink">Links to {summary?.domain ?? "your site"}</h2>
            <p className="text-xs text-sub">
              {summary?.fetchedAt
                ? `${summary.linkingSites} sites, fetched ${formatRelative(summary.fetchedAt)}. Spammy, paid and weak links are left out.`
                : "Your own backlinks are fetched the first time you fetch a competitor's."}
            </p>
          </div>
          {rows.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] border-collapse text-sm">
                <thead>
                  <tr className="text-left text-xs uppercase tracking-wide text-sub">
                    <th className="px-4 py-2.5 font-medium">Linking site</th>
                    <th className="px-3 py-2.5 font-medium">Anchor</th>
                    <th className="px-3 py-2.5 font-medium">Your page</th>
                    <th className="px-3 py-2.5 text-right font-medium">Domain rank</th>
                    <th className="px-3 py-2.5 font-medium">Type</th>
                    <th className="px-4 py-2.5 text-right font-medium">First seen</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((b) => (
                    <tr key={b.id} className="border-t border-edge align-top">
                      <td className="max-w-xs px-4 py-3">
                        <SiteLink domain={b.backlinkingDomain} />
                        <a
                          href={b.backlinkingUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="flex items-center gap-1 font-mono text-xs text-faint hover:text-accent"
                        >
                          <span className="truncate">{b.backlinkingUrl.replace(/^https?:\/\//, "")}</span>
                          <ExternalLink size={11} className="shrink-0" />
                        </a>
                      </td>
                      <td className="px-3 py-3 text-ink">{b.anchor ? `“${b.anchor}”` : "—"}</td>
                      <td className="max-w-[16rem] truncate px-3 py-3 font-mono text-xs text-sub">
                        {new URL(b.backlinkUrl).pathname}
                      </td>
                      <td className="px-3 py-3 text-right tabular-nums">{b.domainRank ?? "—"}</td>
                      <td className="px-3 py-3">
                        <Badge tone={b.dofollow ? "good" : "neutral"}>{b.dofollow ? "dofollow" : "nofollow"}</Badge>
                      </td>
                      <td className="px-4 py-3 text-right text-sub">
                        {b.firstSeen ? new Date(b.firstSeen).toLocaleDateString(undefined, { month: "short", year: "numeric" }) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <Pager pagination={paged.data?.pagination} onPage={onPage} />
        </Card>
      )}
    </>
  );
}

function Domains({
  competitors,
  targets,
  loading,
  onFilter,
  onChanged,
}: {
  competitors: Competitor[];
  targets: BacklinkTarget[];
  loading: boolean;
  onFilter: (domain: string) => void;
  onChanged: () => void;
}) {
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fetched = new Map(targets.map((t) => [t.domain, t]));
  const ranks = new Map(competitors.map((c) => [c.domain, c.domainRank]));
  const domains = [
    ...competitors.map((c) => c.domain),
    ...targets.map((t) => t.domain).filter((d) => !ranks.has(d)),
  ];

  async function run(key: string, work: () => Promise<unknown>) {
    setBusy(key);
    setError(null);
    try {
      await work();
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(null);
    }
  }

  const fetchBacklinks = (domain: string) =>
    run(`fetch:${domain}`, () => api("/api/v1/site/backlinks/fetch", { method: "POST", body: { domains: [domain] } }));

  if (loading) return <Spinner className="py-12" />;

  return (
    <Card className="overflow-hidden p-0">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-edge px-4 py-4">
        <div className="max-w-md">
          <h2 className="font-display text-lg text-ink">Competitors &amp; checked domains</h2>
          <p className="text-xs text-sub">
            Your saved competitors from the{" "}
            <Link href="/dashboard/seo/competitors" className="text-accent hover:text-accent-hi">
              SEO desk
            </Link>
            , plus any other domain whose backlinks you checked. Their links become your opportunities. Each fetch uses
            credits.
          </p>
        </div>
        <form
          className="flex flex-wrap gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            const domain = draft.trim();
            if (!domain) return;
            void run(`fetch:${domain}`, async () => {
              await api("/api/v1/site/backlinks/fetch", { method: "POST", body: { domains: [domain] } });
              setDraft("");
            });
          }}
        >
          <label className="sr-only" htmlFor="backlinks-check-domain">
            Domain to check
          </label>
          <Input
            id="backlinks-check-domain"
            className="w-56"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="any-site.com"
          />
          <Button type="submit" disabled={!draft.trim() || busy !== null}>
            {busy === `fetch:${draft.trim()}` ? "Checking…" : "Check backlinks"}
          </Button>
        </form>
      </div>
      {busy?.startsWith("fetch:") && <p className="px-4 pt-3 text-sm text-sub">Fetching backlinks. This can take a minute.</p>}
      {error && <p className="px-4 pt-3 text-sm text-bad">{error}</p>}
      {domains.length === 0 ? (
        <p className="px-4 py-8 text-center text-sm text-sub">
          No competitors saved and no domain checked yet. Check any domain above, or save competitors on the SEO desk.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-sub">
                <th className="px-4 py-2.5 font-medium">Domain</th>
                <th className="px-3 py-2.5 text-right font-medium">Domain rank</th>
                <th className="px-3 py-2.5 text-right font-medium">Backlinks</th>
                <th className="px-3 py-2.5 font-medium">Fetched</th>
                <th className="px-4 py-2.5">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {domains.map((d) => {
                const target = fetched.get(d);
                const isCompetitor = ranks.has(d);
                return (
                  <tr key={d} className="border-t border-edge">
                    <td className="px-4 py-3">
                      <span className="flex flex-wrap items-center gap-2">
                        <SiteLink domain={d} />
                        <Badge tone={isCompetitor ? "accent" : "neutral"}>{isCompetitor ? "Competitor" : "Checked"}</Badge>
                      </span>
                    </td>
                    <td className="px-3 py-3 text-right tabular-nums text-sub">{ranks.get(d) ?? "—"}</td>
                    <td className="px-3 py-3 text-right tabular-nums text-sub">{target ? target.backlinks.toLocaleString() : "—"}</td>
                    <td className="px-3 py-3 text-sub">{target ? formatRelative(target.fetchedAt) : "not fetched"}</td>
                    <td className="px-4 py-3">
                      <span className="flex flex-wrap items-center justify-end gap-2">
                        {target && (
                          <Button variant="ghost" size="sm" onClick={() => onFilter(d)}>
                            Opportunities
                          </Button>
                        )}
                        <Button variant="outline" size="sm" disabled={busy !== null} onClick={() => void fetchBacklinks(d)}>
                          <RefreshCw size={12} />{" "}
                          {busy === `fetch:${d}` ? "Fetching…" : target ? "Refetch" : "Fetch backlinks"}
                        </Button>
                        {!isCompetitor && (
                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={busy !== null}
                            onClick={() =>
                              void run(`save:${d}`, () =>
                                api("/api/v1/site/seo/competitors", { method: "POST", body: { domains: [d] } }),
                              )
                            }
                          >
                            {busy === `save:${d}` ? "Saving…" : "Save as competitor"}
                          </Button>
                        )}
                        {target && (
                          <Button
                            variant="ghost"
                            size="sm"
                            title="Remove the stored backlinks of this domain"
                            disabled={busy !== null}
                            onClick={() =>
                              void run(`remove:${d}`, () =>
                                api(`/api/v1/site/backlinks/domains/${encodeURIComponent(d)}`, { method: "DELETE" }),
                              )
                            }
                          >
                            <Trash2 size={12} /> Links
                          </Button>
                        )}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

function AddSite({ onAdded }: { onAdded: () => void }) {
  const [domain, setDomain] = useState("");
  const [pageUrl, setPageUrl] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function add() {
    setBusy(true);
    setError(null);
    try {
      await api("/api/v1/site/backlinks/prospects", {
        method: "POST",
        body: { domain: domain.trim(), pageUrl: pageUrl.trim() || null, note: note.trim() || null },
      });
      setDomain("");
      setPageUrl("");
      setNote("");
      onAdded();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      className="flex flex-col gap-1.5"
      onSubmit={(e) => {
        e.preventDefault();
        if (domain.trim()) void add();
      }}
    >
      <div className="flex flex-wrap gap-2">
        <label className="sr-only" htmlFor="prospect-domain">Site to add</label>
        <Input
          id="prospect-domain"
          className="w-44"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
          placeholder="site.com"
        />
        <label className="sr-only" htmlFor="prospect-page">Page the link would go on</label>
        <Input
          id="prospect-page"
          className="w-56"
          value={pageUrl}
          onChange={(e) => setPageUrl(e.target.value)}
          placeholder="Page (optional)"
        />
        <label className="sr-only" htmlFor="prospect-note">Why it fits</label>
        <Input
          id="prospect-note"
          className="w-56"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Why it fits (optional)"
        />
        <Button type="submit" disabled={!domain.trim() || busy}>
          {busy ? "Adding…" : "Add a site"}
        </Button>
      </div>
      {error && <p className="text-xs text-bad">{error}</p>}
    </form>
  );
}

function SiteLink({ domain }: { domain: string }) {
  return (
    <a
      href={`https://${domain}`}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-1 font-medium text-ink hover:text-accent"
    >
      {domain}
      <ExternalLink size={11} className="shrink-0 text-faint" />
    </a>
  );
}

function Pager({
  pagination,
  onPage,
}: {
  pagination?: Paging;
  onPage: (update: (p: number) => number) => void;
}) {
  if (!pagination || pagination.total_pages <= 1) return null;
  return (
    <div className="flex items-center justify-between border-t border-edge px-4 py-3 text-xs text-sub">
      <span>
        Page {pagination.page} of {pagination.total_pages}
      </span>
      <span className="flex gap-2">
        <Button variant="outline" size="sm" disabled={!pagination.has_prev} onClick={() => onPage((p) => p - 1)}>
          Previous
        </Button>
        <Button variant="outline" size="sm" disabled={!pagination.has_next} onClick={() => onPage((p) => p + 1)}>
          Next
        </Button>
      </span>
    </div>
  );
}
