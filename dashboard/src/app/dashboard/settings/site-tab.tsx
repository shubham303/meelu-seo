"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Copy, LogOut, Sparkles } from "lucide-react";
import { MeeluAvatar } from "@/components/page";
import { CountrySelect } from "@/components/country-select";
import { Button, Card, Field, IconButton, Input, Spinner, Textarea } from "@/components/ui";
import * as chips from "@/features/prompt-chips/profile";
import { setCurrentSite } from "@/lib/current-site";
import { signOut, useSession } from "@/lib/session";
import { api, useApi, useCurrentSite } from "@/lib/use-api";
import type { SiteProfile, UserProfile } from "@/lib/types";
import { useAgentTasks } from "../agent-tasks";
import { usePlan } from "@/features/plan/plan";

const PROFILE_SETUP = "/api/agent/profile-setup";

const COUNTRY_NAMES = new Intl.DisplayNames(["en"], { type: "region" });
const LANGUAGE_NAMES = new Intl.DisplayNames(["en"], { type: "language" });

function Label({ children }: { children: string }) {
  return <div className="text-xs font-semibold text-faint">{children}</div>;
}

function SiteCard() {
  const siteId = useCurrentSite();
  const { data: site, refresh } = useApi<SiteProfile>(siteId ? "/api/v1/site" : null);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({ name: "", summary: "", country: "" });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!siteId) return <p className="text-sub">Add a website from the website menu first.</p>;
  if (!site) return <Spinner className="py-8" />;

  const startEdit = () => {
    setForm({ name: site.name, summary: site.summary ?? "", country: site.markets[0] ?? "" });
    setError(null);
    setEditing(true);
  };

  async function save() {
    setSaving(true);
    setError(null);
    try {
      await api("/api/v1/site", {
        method: "PATCH",
        body: { name: form.name.trim(), summary: form.summary.trim(), markets: [form.country] },
      });
      await refresh();
      setEditing(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card className="flex flex-col gap-4 p-6">
      <div className="flex items-center gap-2.5">
        <MeeluAvatar size={24} />
        <span className="text-sub">
          Meelu wrote this from your website when you added it, and every agent reads it, so fix anything
          that is wrong.
        </span>
      </div>
      {editing ? (
        <>
          <Field label="Business name">
            <Input value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} />
          </Field>
          <Field label={`What ${site.domain} does`}>
            <Textarea
              rows={5}
              value={form.summary}
              onChange={(e) => setForm((f) => ({ ...f, summary: e.target.value }))}
            />
          </Field>
          <Field label="Where your customers are" hint="Meelu looks up search volumes and results for this country.">
            <CountrySelect value={form.country} onChange={(country) => setForm((f) => ({ ...f, country }))} />
          </Field>
          {error && <p className="text-sm text-bad">{error}</p>}
          <div className="flex gap-2">
            <Button disabled={saving || !form.name.trim() || !form.country} onClick={() => void save()}>
              {saving ? "Saving…" : "Save"}
            </Button>
            <Button variant="ghost" onClick={() => setEditing(false)}>
              Cancel
            </Button>
          </div>
        </>
      ) : (
        <>
          <div>
            <Label>{`What ${site.domain} does`}</Label>
            <p className="mt-1 text-ink">
              {site.summary || "Meelu has not written this yet, but it will read your homepage soon after you add the site."}
            </p>
          </div>
          <div className="grid gap-4 [grid-template-columns:repeat(auto-fit,minmax(200px,1fr))]">
            <div>
              <Label>Business name</Label>
              <div className="text-ink">{site.name}</div>
            </div>
            <div>
              <Label>Where your customers are</Label>
              <div className="text-ink">
                {site.markets.map((m) => COUNTRY_NAMES.of(m) ?? m).join(", ") || "—"}
              </div>
            </div>
            <div>
              <Label>Language of the site</Label>
              <div className="text-ink">{site.language ? (LANGUAGE_NAMES.of(site.language) ?? site.language) : "—"}</div>
            </div>
          </div>
          <Button variant="outline" className="self-start" onClick={startEdit}>
            Edit
          </Button>
        </>
      )}
    </Card>
  );
}

interface ProfileForm {
  fullName: string;
  role: string;
  company: string;
  timezone: string;
  signature: string;
  writingVoice: string;
  bio: string;
  linkedinUrl: string;
  xUrl: string;
  websiteUrl: string;
}

function fromProfile(p: UserProfile | null): ProfileForm {
  return {
    fullName: p?.fullName ?? "",
    role: p?.role ?? "",
    company: p?.company ?? "",
    timezone: p?.timezone ?? "",
    signature: p?.signature ?? "",
    writingVoice: p?.writingVoice ?? "",
    bio: p?.bio ?? "",
    linkedinUrl: p?.linkedinUrl ?? "",
    xUrl: p?.xUrl ?? "",
    websiteUrl: p?.websiteUrl ?? "",
  };
}

function ProfileCard() {
  const { launchTask } = useAgentTasks();
  const { canAsk } = usePlan();
  const { data, loading, refresh } = useApi<UserProfile | null>("/api/v1/profile");
  const [draft, setDraft] = useState<ProfileForm | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const form = draft ?? fromProfile(data);

  const set = (k: keyof ProfileForm) => (v: string) => {
    setSaved(false);
    setDraft({ ...form, [k]: v });
  };

  async function save() {
    setSaving(true);
    setError(null);
    try {
      await api("/api/v1/profile", {
        method: "PUT",
        body: {
          fullName: form.fullName.trim(),
          role: form.role.trim(),
          company: form.company.trim(),
          timezone: form.timezone.trim(),
          signature: form.signature,
          writingVoice: form.writingVoice.trim(),
          bio: form.bio.trim(),
          linkedinUrl: form.linkedinUrl.trim(),
          xUrl: form.xUrl.trim(),
          websiteUrl: form.websiteUrl.trim(),
        },
      });
      await refresh();
      setDraft(null);
      setSaved(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save your profile.");
    } finally {
      setSaving(false);
    }
  }

  const openAsk = () =>
    launchTask({
      title: "Set up your profile",
      endpoint: PROFILE_SETUP,
      emptyHint: "Tell Meelu who you are, or press a suggestion and Meelu will ask you.",
      suggestions: chips.setup,
      draft: {},
      global: true,
      onCreated: () => void refresh(),
    });

  return (
    <Card className="p-6">
      <div className="mb-4 flex items-start justify-between gap-3">
        <div>
          <h2 className="font-display text-lg font-bold text-ink">You</h2>
          <p className="mt-1 max-w-2xl text-sm text-sub">
            Meelu writes as you, so your voice shapes the emails and pages it drafts on all your
            websites.
          </p>
        </div>
        {canAsk(PROFILE_SETUP) && (
          <IconButton
            title="Set this up with Meelu"
            aria-label="Set this up with Meelu"
            className="shrink-0 border border-accent/30 bg-accent-soft text-accent hover:bg-accent-soft hover:text-accent"
            onClick={openAsk}
          >
            <Sparkles size={16} />
          </IconButton>
        )}
      </div>
      {loading ? (
        <Spinner className="py-6" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Your name">
              <Input value={form.fullName} onChange={(e) => set("fullName")(e.target.value)} placeholder="e.g. Ada Lovelace" />
            </Field>
            <Field label="Role" hint="Meelu uses this to introduce you.">
              <Input value={form.role} onChange={(e) => set("role")(e.target.value)} placeholder="e.g. Founder" />
            </Field>
            <Field label="Company">
              <Input value={form.company} onChange={(e) => set("company")(e.target.value)} />
            </Field>
            <Field label="Timezone" hint='For example "Asia/Kolkata".'>
              <Input value={form.timezone} onChange={(e) => set("timezone")(e.target.value)} placeholder="e.g. Europe/London" />
            </Field>
          </div>
          <div className="mt-4 space-y-4">
            <Field label="Sign-off" hint="Meelu puts this, word for word, at the end of its draft emails.">
              <Textarea rows={3} value={form.signature} onChange={(e) => set("signature")(e.target.value)} />
            </Field>
            <Field label="How you want to come across" hint="In your own words.">
              <Textarea
                rows={3}
                value={form.writingVoice}
                onChange={(e) => set("writingVoice")(e.target.value)}
                placeholder="e.g. Plain and direct. Short sentences, no jargon, never salesy."
              />
            </Field>
            <Field label="Short bio" hint="Write a line or two that tells a stranger reading your email what they should know.">
              <Textarea rows={3} value={form.bio} onChange={(e) => set("bio")(e.target.value)} />
            </Field>
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            <Field label="LinkedIn">
              <Input value={form.linkedinUrl} onChange={(e) => set("linkedinUrl")(e.target.value)} placeholder="linkedin.com/in/you" />
            </Field>
            <Field label="X">
              <Input value={form.xUrl} onChange={(e) => set("xUrl")(e.target.value)} placeholder="x.com/you" />
            </Field>
            <Field label="Your own site" hint="Your personal site, not the business site.">
              <Input value={form.websiteUrl} onChange={(e) => set("websiteUrl")(e.target.value)} placeholder="you.com" />
            </Field>
          </div>
          {error && <p className="mt-3 text-sm text-bad">{error}</p>}
          <div className="mt-4 flex items-center gap-3">
            <Button disabled={saving || draft === null} onClick={() => void save()}>
              {saving ? "Saving…" : "Save"}
            </Button>
            {saved && draft === null && (
              <span className="flex items-center gap-1.5 text-sm text-sub">
                <Check size={14} className="text-good" /> Saved
              </span>
            )}
          </div>
        </>
      )}
    </Card>
  );
}

function AccountCard() {
  const { data: session } = useSession();
  const router = useRouter();
  const [signingOut, setSigningOut] = useState(false);
  return (
    <Card className="p-6">
      <h2 className="mb-3 font-display text-lg font-bold text-ink">Account</h2>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm text-ink">{session?.user?.name || "—"}</p>
          <p className="text-sm text-sub">{session?.user?.email ?? "—"}</p>
        </div>
        <Button
          variant="outline"
          className="border-bad/30 text-bad hover:bg-bad/10"
          disabled={signingOut}
          onClick={async () => {
            setSigningOut(true);
            try {
              await signOut();
              setCurrentSite(null);
              router.push("/login");
            } finally {
              setSigningOut(false);
            }
          }}
        >
          <LogOut size={14} /> Sign out
        </Button>
      </div>
    </Card>
  );
}

function CrawlTokenCard() {
  const siteId = useCurrentSite();
  const { data } = useApi<{ token: string }>(siteId ? "/api/v1/site/crawl-token" : null);
  const [copied, setCopied] = useState(false);
  if (!siteId || !data?.token) return null;
  const header = `X-Meelu-Crawl: ${data.token}`;
  return (
    <Card className="flex flex-col gap-3 p-6">
      <h2 className="font-display text-lg font-bold text-ink">Let Meelu past your firewall</h2>
      <p className="text-sm text-sub">
        Meelu sends this header with every page it checks. If your firewall or bot protection blocks Meelu,
        allow requests that send this header.
      </p>
      <div className="flex items-center gap-2 rounded-lg border border-edge bg-panel2 px-3 py-2">
        <code className="min-w-0 flex-1 truncate text-sm text-ink">{header}</code>
        <IconButton
          aria-label={copied ? "Copied" : "Copy header"}
          onClick={async () => {
            await navigator.clipboard.writeText(header);
            setCopied(true);
          }}
        >
          {copied ? <Check size={14} /> : <Copy size={14} />}
        </IconButton>
      </div>
    </Card>
  );
}

export function SiteTab() {
  return (
    <div className="flex flex-col gap-4">
      <SiteCard />
      <CrawlTokenCard />
      <ProfileCard />
      <AccountCard />
    </div>
  );
}
