"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Check, ChevronsUpDown, Globe, Plus, Trash2 } from "lucide-react";
import { Button, Field, IconButton, Input, Modal } from "@/components/ui";
import { CountrySelect, browserCountry } from "@/components/country-select";
import { bridge } from "@/components/agent/bridge";
import { WEBSITE_HOME } from "@/components/desks";
import { setCurrentSite } from "@/lib/current-site";
import { api, useApi, useCurrentSite } from "@/lib/use-api";
import { useCredits } from "@/lib/use-credits";
import { cn } from "@/lib/utils";
import type { SiteProfile } from "@/lib/types";

function PausedTag() {
  return (
    <span
      title="Paused: the account ran out of credits. You can still read everything. Add credits and every website turns back on. Nothing is deleted."
      className="shrink-0 rounded border border-warn/40 bg-warn/10 px-1 text-[10px] leading-4 text-warn"
    >
      paused
    </span>
  );
}

export function SiteSwitcher() {
  const { data: sites, refresh } = useApi<SiteProfile[]>("/api/v1/sites?page_size=100");
  const router = useRouter();
  const currentId = useCurrentSite();
  const [open, setOpen] = useState(false);
  const [adding, setAdding] = useState(false);
  const [deleting, setDeleting] = useState<SiteProfile | null>(null);

  const list = useMemo(() => sites ?? [], [sites]);
  const current = list.find((s) => s.id === currentId) ?? list[0] ?? null;

  useEffect(() => {
    if (current && current.id !== currentId) setCurrentSite(current.id);
  }, [current, currentId]);

  const added = useCallback(
    async (site: SiteProfile) => {
      await refresh();
      setCurrentSite(site.id);
      router.push(WEBSITE_HOME);
    },
    [refresh, router],
  );

  const pick = useCallback(
    (id: string) => {
      setOpen(false);
      if (id === currentId) return;
      setCurrentSite(id);
      router.push(WEBSITE_HOME);
    },
    [currentId, router],
  );

  if (list.length === 0) {
    return (
      <div className="px-2 pb-3">
        <Button size="sm" className="w-full" onClick={() => setAdding(true)}>
          <Plus size={14} /> Add a website
        </Button>
        {adding && (
          <AddSiteModal onClose={() => setAdding(false)} onAdded={added} />
        )}
      </div>
    );
  }

  return (
    <div className="px-2 pb-3 relative">
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-full flex items-center gap-2 rounded-lg border border-edge bg-panel2 px-2.5 py-2 text-left hover:border-edge2 transition-colors cursor-pointer"
      >
        <Globe size={14} className="text-accent shrink-0" />
        <span className="min-w-0 flex-1">
          <span className="flex items-center gap-1.5">
            <span className="block text-sm text-ink truncate">
              {current?.name}
            </span>
            {current?.status === "disabled" && <PausedTag />}
          </span>
          <span className="block text-[11px] text-faint truncate">
            {current?.domain}
          </span>
        </span>
        <ChevronsUpDown size={13} className="text-faint shrink-0" />
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-30" onClick={() => setOpen(false)} />
          <div className="absolute left-2 right-2 z-40 mt-1 rounded-lg border border-edge bg-panel shadow-lg overflow-hidden">
            <ul className="max-h-64 overflow-y-auto py-1">
              {list.map((site) => (
                <li key={site.id} className="group flex items-center">
                  <button
                    onClick={() => pick(site.id)}
                    className={cn(
                      "flex min-w-0 flex-1 items-center gap-2 px-2.5 py-2 text-left hover:bg-panel2 transition-colors cursor-pointer",
                      site.id === current?.id && "bg-accent-soft",
                    )}
                  >
                    <Check
                      size={13}
                      className={cn(
                        "shrink-0",
                        site.id === current?.id ? "text-accent" : "opacity-0",
                      )}
                    />
                    <span className="min-w-0">
                      <span className="flex items-center gap-1.5">
                        <span className="block text-sm text-ink truncate">{site.name}</span>
                        {site.status === "disabled" && <PausedTag />}
                      </span>
                      <span className="block text-[11px] text-faint truncate">{site.domain}</span>
                    </span>
                  </button>
                  <IconButton
                    aria-label={`Delete ${site.name}`}
                    title="Delete — this cannot be undone"
                    className="mr-1.5 shrink-0 opacity-0 group-hover:opacity-100 hover:text-bad"
                    onClick={(e) => {
                      e.stopPropagation();
                      setDeleting(site);
                    }}
                  >
                    <Trash2 size={13} />
                  </IconButton>
                </li>
              ))}
            </ul>
            <button
              onClick={() => {
                setOpen(false);
                setAdding(true);
              }}
              className="w-full flex items-center gap-2 border-t border-edge px-2.5 py-2 text-sm text-sub hover:text-ink hover:bg-panel2 transition-colors cursor-pointer"
            >
              <Plus size={13} /> Add a website
            </button>
          </div>
        </>
      )}

      {adding && <AddSiteModal onClose={() => setAdding(false)} onAdded={added} />}

      <DeleteSiteModal
        site={deleting}
        onClose={() => setDeleting(null)}
        onDeleted={async () => {
          await refresh();
          if (deleting && deleting.id === currentId) setCurrentSite(null);
        }}
      />
    </div>
  );
}

function DeleteSiteModal({
  site,
  onClose,
  onDeleted,
}: {
  site: SiteProfile | null;
  onClose: () => void;
  onDeleted: () => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  return (
    <Modal open={!!site} onClose={onClose} title={site ? `Delete ${site.name}?` : "Delete?"}>
      <div className="space-y-4">
        <p className="text-sm text-sub">
          Everything under {site?.name} goes with it — pages, content, social posts, notes
          and crawls. This cannot be undone; to work on {site?.domain} again you would add it back
          and crawl it from scratch.
        </p>
        {err && <p className="text-sm text-bad">{err}</p>}
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button
            variant="danger"
            disabled={busy}
            onClick={async () => {
              if (!site) return;
              setBusy(true);
              setErr(null);
              try {
                await api(`/api/v1/sites/${site.id}`, { method: "DELETE" });
                await onDeleted();
                onClose();
              } catch (e) {
                setErr(e instanceof Error ? e.message : "Something went wrong");
              } finally {
                setBusy(false);
              }
            }}
          >
            <Trash2 size={14} /> Delete
          </Button>
        </div>
      </div>
    </Modal>
  );
}

function AddSiteModal({
  onClose,
  onAdded,
}: {
  onClose: () => void;
  onAdded: (site: SiteProfile) => Promise<void> | void;
}) {
  const [domain, setDomain] = useState("");
  const [name, setName] = useState("");
  const [country, setCountry] = useState(browserCountry);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const { data: credits } = useCredits();
  async function save() {
    if (!domain.trim() || !name.trim() || !country) {
      setErr("The domain, a name and a country, please.");
      return;
    }
    setBusy(true);
    setErr(null);
    try {
      const site = await api<SiteProfile>("/api/v1/sites", {
        method: "POST",
        body: { domain, name, markets: [country] },
      });
      void bridge()?.describeSite(site.id);
      await onAdded(site);
      onClose();
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Could not add that website");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal open onClose={onClose} title="Add a website">
      <div className="space-y-4">
        <p className="text-sm text-sub">
          A second business is a second website, not a second account. Its projects, posts,
          content and pages stay entirely separate — only your profile and saved prompts are shared.
        </p>
        <Field label="Website" hint="The host it serves on, www and all: www.example.com">
          <Input
            autoFocus
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            placeholder="www.example.com"
          />
        </Field>
        <Field label="Business name">
          <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Example Co" />
        </Field>
        <Field
          label="Country"
          hint="Where your customers search. Keyword volumes and search results are looked up for this country."
        >
          <CountrySelect value={country} onChange={setCountry} />
        </Field>
        {credits?.billingEnabled !== false && (
          <p className="text-xs text-faint">
            One website costs $0.50 a day; with 2–10 websites each costs $0.30 a day, and with
            11 or more $0.20. The account is charged once a day for all of them, and adding one
            charges the difference for the rest of today. If the balance can&apos;t cover a day,
            every website pauses until you top up. Nothing is deleted.
          </p>
        )}
        <p className="text-xs text-faint">
          That&apos;s all we need — your coworker reads the homepage and writes up what the site is
          about in the background.
        </p>
        {err && <p className="text-sm text-bad">{err}</p>}
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button disabled={busy} onClick={() => void save()}>
            Add
          </Button>
        </div>
      </div>
    </Modal>
  );
}

