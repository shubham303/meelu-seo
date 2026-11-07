"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Check,
  LogOut,
  Sparkles,
  UserRound,
  type LucideIcon,
} from "lucide-react";
import { PageEnter, Stagger } from "@/components/animate";
import {
  Button,
  Card,
  Field,
  IconButton,
  Input,
  PageHeader,
  Spinner,
  Textarea,
} from "@/components/ui";
import { setCurrentSite } from "@/lib/current-site";
import { api, useApi } from "@/lib/use-api";
import { signOut, useSession } from "@/lib/session";
import type { UserProfile } from "@/lib/types";
import * as chips from "@/features/prompt-chips/profile";
import { useAgentTasks } from "../agent-tasks";

function SectionHeader({ icon: Icon, title, hint }: { icon: LucideIcon; title: string; hint?: string }) {
  return (
    <div className="mb-4">
      <h2 className="font-display text-lg text-ink flex items-center gap-2">
        <Icon size={16} className="text-accent" /> {title}
      </h2>
      {hint && <p className="text-sm text-sub mt-1 max-w-2xl">{hint}</p>}
    </div>
  );
}

export default function SettingsPage() {
  return (
    <PageEnter>
      <PageHeader
        title="Settings"
        description="Your site profile, account and workspace housekeeping."
      />
      <Stagger className="space-y-5">
        <ProfileSection />
        <AccountSection />
      </Stagger>
    </PageEnter>
  );
}

function ProfileSection() {
  const { launchTask } = useAgentTasks();
  const { data, loading, refresh } = useApi<UserProfile | null>("/api/v1/profile");

  const [form, setForm] = useState({
    fullName: "",
    role: "",
    company: "",
    timezone: "",
    signature: "",
    writingVoice: "",
    bio: "",
    linkedinUrl: "",
    xUrl: "",
    websiteUrl: "",
  });
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (dirty) return;
    setForm({
      fullName: data?.fullName ?? "",
      role: data?.role ?? "",
      company: data?.company ?? "",
      timezone: data?.timezone ?? "",
      signature: data?.signature ?? "",
      writingVoice: data?.writingVoice ?? "",
      bio: data?.bio ?? "",
      linkedinUrl: data?.linkedinUrl ?? "",
      xUrl: data?.xUrl ?? "",
      websiteUrl: data?.websiteUrl ?? "",
    });
  }, [data, dirty]);

  const set = (k: keyof typeof form) => (v: string) => {
    setDirty(true);
    setSaved(false);
    setForm((f) => ({ ...f, [k]: v }));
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
      setDirty(false);
      setSaved(true);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save your profile.");
    } finally {
      setSaving(false);
    }
  }

  const openAsk = () => {
    launchTask({
      title: "Set up your profile",
      endpoint: "/api/agent/profile-setup",
      emptyHint: "Tell Meelu who you are — or press a chip and it will ask.",
      suggestions: chips.setup,
      draft: {},
      global: true,
      onCreated: () => void refresh(),
    });
  };

  const blank = !loading && !form.signature.trim() && !form.writingVoice.trim();

  return (
    <Card className="stagger-item">
      <div className="flex items-start justify-between gap-3">
        <SectionHeader
          icon={UserRound}
          title="You"
          hint="Who Meelu writes as. Your voice steers what it drafts."
        />
        <IconButton
          title="Set this up with Meelu"
          aria-label="Set this up with Meelu"
          className="border border-accent/30 bg-accent-soft text-accent hover:bg-accent-soft hover:text-accent shrink-0"
          onClick={openAsk}
        >
          <Sparkles size={16} />
        </IconButton>
      </div>

      {loading ? (
        <Spinner className="py-6" />
      ) : (
        <>
          {blank && (
            <p className="text-sm text-sub mb-4">
              Nothing here yet, so content is written in no
              particular voice. Fill this in, or press ✳ and Meelu will ask.
            </p>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Your name">
              <Input
                value={form.fullName}
                onChange={(e) => set("fullName")(e.target.value)}
                placeholder="e.g. Shubham Randive"
              />
            </Field>
            <Field label="Role" hint="How you're introduced.">
              <Input
                value={form.role}
                onChange={(e) => set("role")(e.target.value)}
                placeholder="e.g. Founder"
              />
            </Field>
            <Field label="Company">
              <Input
                value={form.company}
                onChange={(e) => set("company")(e.target.value)}
                placeholder="e.g. Meelu"
              />
            </Field>
            <Field label="Timezone" hint='An IANA name — "Asia/Kolkata", not "IST".'>
              <Input
                value={form.timezone}
                onChange={(e) => set("timezone")(e.target.value)}
                placeholder="e.g. Asia/Kolkata"
              />
            </Field>
          </div>

          <div className="mt-4 space-y-4">
            <Field label="Sign-off" hint="Used verbatim at the bottom of emails Meelu drafts — line breaks and all.">
              <Textarea
                rows={3}
                value={form.signature}
                onChange={(e) => set("signature")(e.target.value)}
                placeholder={"Thanks,\nShubham"}
              />
            </Field>
            <Field label="How you want to come across" hint="In your own words.">
              <Textarea
                rows={3}
                value={form.writingVoice}
                onChange={(e) => set("writingVoice")(e.target.value)}
                placeholder="e.g. Plain-spoken and direct. Short sentences, no jargon, never salesy."
              />
            </Field>
            <Field
              label="Short bio"
              hint="A line or two about you — what a stranger reading a cold email would want to know."
            >
              <Textarea
                rows={3}
                value={form.bio}
                onChange={(e) => set("bio")(e.target.value)}
                placeholder="e.g. Built and sold two small SaaS products. Now working on Meelu full time."
              />
            </Field>
          </div>

          <div className="grid gap-4 sm:grid-cols-3 mt-4">
            <Field label="LinkedIn">
              <Input
                value={form.linkedinUrl}
                onChange={(e) => set("linkedinUrl")(e.target.value)}
                placeholder="linkedin.com/in/you"
              />
            </Field>
            <Field label="X">
              <Input
                value={form.xUrl}
                onChange={(e) => set("xUrl")(e.target.value)}
                placeholder="x.com/you"
              />
            </Field>
            <Field label="Your own site" hint="Personal, not the business.">
              <Input
                value={form.websiteUrl}
                onChange={(e) => set("websiteUrl")(e.target.value)}
                placeholder="you.com"
              />
            </Field>
          </div>

          {error && <p className="text-sm text-bad mt-3">{error}</p>}

          <div className="flex items-center gap-3 mt-4">
            <Button disabled={saving || !dirty} onClick={() => void save()}>
              {saving ? "Saving…" : "Save"}
            </Button>
            {saved && !dirty && (
              <span className="text-sm text-sub flex items-center gap-1.5">
                <Check size={14} className="text-good" /> Saved
              </span>
            )}
          </div>
        </>
      )}
    </Card>
  );
}

function AccountSection() {
  const { data: session } = useSession();
  const router = useRouter();
  const [signingOut, setSigningOut] = useState(false);

  return (
    <Card className="stagger-item">
      <SectionHeader icon={UserRound} title="Account" />
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm text-ink">{session?.user?.name ?? "—"}</p>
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
