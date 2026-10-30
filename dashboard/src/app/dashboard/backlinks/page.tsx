"use client";

import Link from "next/link";
import { useState } from "react";
import { ExternalLink, X } from "lucide-react";
import { PageEnter } from "@/components/animate";
import { Badge, Button, Card, Input, PageHeader, Spinner, Tabs } from "@/components/ui";
import { api, useApi, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import * as chips from "@/features/prompt-chips/backlinks";
import { AskButton } from "../ask-button";
import { BACKLINKS_ASK, PromptCards } from "./prompt-cards";
import type { BacklinkOpportunity, BacklinkSummary, BacklinkTarget, OwnBacklink } from "./types";

const PAGE_SIZE = 25;

type Tab = "opportunities" | "yours";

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
  const opportunities = usePagedApi<BacklinkOpportunity>(
    `/api/v1/site/backlinks/opportunities?page=${oppPage}&page_size=${PAGE_SIZE}`,
  );
  const own = usePagedApi<OwnBacklink>(`/api/v1/site/backlinks/own?page=${ownPage}&page_size=${PAGE_SIZE}`);
  const summary = useApi<BacklinkSummary>("/api/v1/site/backlinks/summary");
  const targets = useApi<BacklinkTarget[]>("/api/v1/site/backlinks/targets");

  const reload = () => {
    void opportunities.refresh();
    void own.refresh();
    void summary.refresh();
    void targets.refresh();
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
          { key: "opportunities", label: "Opportunities", count: opportunities.data?.pagination.total },
          { key: "yours", label: "Your backlinks", count: summary.data?.linkingSites },
        ]}
      />

      {tab === "opportunities" ? (
        <Opportunities
          paged={opportunities}
          fetchedAny={(targets.data ?? []).some((t) => t.domain !== summary.data?.domain)}
          onPage={setOppPage}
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
  onPage,
  onChanged,
}: {
  paged: ReturnType<typeof usePagedApi<BacklinkOpportunity>>;
  fetchedAny: boolean;
  onPage: (update: (p: number) => number) => void;
  onChanged: () => void;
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
                {total} sites. The ones you added come first, then those linking to the most competitors.
              </p>
            </div>
            <AddSite onAdded={onChanged} />
          </div>
          {rows.length === 0 ? (
            <p className="px-4 py-8 text-center text-sm text-sub">
              {fetchedAny ? (
                "No opportunities left. Every site on the list links you already, or was dismissed."
              ) : (
                <>
                  Add a site above, or fetch a competitor&apos;s backlinks on the{" "}
                  <Link href="/dashboard/seo/competitors" className="text-accent hover:text-accent-hi">
                    Competitors screen
                  </Link>{" "}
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
                              <Badge key={d}>{d}</Badge>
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
