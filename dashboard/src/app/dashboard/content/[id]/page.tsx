"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import type { Editor } from "@tiptap/react";
import { ArrowLeft, Eye, PanelLeft, PanelRight, PencilLine, Sparkles } from "lucide-react";
import { Button, Card, ConfirmDelete, Spinner } from "@/components/ui";
import type { SiteProfile } from "@/lib/types";
import { api, useApi } from "@/lib/use-api";
import { cn, formatRelative } from "@/lib/utils";
import type { ContentPiece, PieceIssue } from "../types";
import { ChecksPanel, CheckIcon } from "./checks-panel";
import { buildProposal, pendingCount, resolve, type Proposal } from "./diff";
import { Document, scrollToAnchor } from "./document";
import { PageFields } from "./page-fields";
import { ProposalReview } from "./proposal-review";
import { Rail } from "./rail";
import { SectionsPanel } from "./sections";
import { useAgent } from "./use-agent";
import { formFrom, useAutosave, type SaveState } from "./use-autosave";
import { useAgentTasks } from "../../agent-tasks";
import { ExportMenu, type ExportTarget } from "./export-menu";
import { usePlan } from "@/features/plan/plan";
import { showPaywall } from "@/features/plan/paywall-signal";

type Panel = "rail" | "checks" | null;

const SECTIONS_KEY = "meelu.content.sections";

function readSectionsOpen(): boolean {
  try {
    return localStorage.getItem(SECTIONS_KEY) !== "0";
  } catch {
    return true;
  }
}

function issuesDraft(issues: PieceIssue[]): string | undefined {
  if (issues.length === 0) return undefined;
  return issues
    .map((i, n) =>
      [
        `${n + 1}. ${i.title}`,
        i.detail ? ` — ${i.detail}` : "",
        i.anchorText ? ` Where: """${i.anchorText}"""` : "",
        i.suggestion ? ` Suggested: """${i.suggestion}"""` : "",
      ].join(""),
    )
    .join("\n");
}

const SAVE_LABEL: Record<SaveState, string> = {
  idle: "",
  dirty: "Unsaved",
  saving: "Saving…",
  saved: "Saved",
  error: "Could not save",
};

function readingTime(words: number): string {
  return `${Math.max(1, Math.round(words / 238))} min read`;
}

export default function ContentPiecePage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { ai, canAsk, hasDesk } = usePlan();
  const { data: fetched, loading, error } = useApi<ContentPiece>(`/api/v1/content/pieces/${id}`);
  const [saved, setSaved] = useState<ContentPiece | null>(null);
  const piece = saved ?? fetched;
  const [exportLinks, setExportLinks] = useState<{ cmsUrl?: string | null; docsUrl?: string | null } | null>(null);
  const cmsUrl = exportLinks ? (exportLinks.cmsUrl ?? null) : (piece?.cmsUrl ?? null);
  const docsUrl = exportLinks ? (exportLinks.docsUrl ?? null) : (piece?.docsUrl ?? null);

  const initial = useMemo(() => (fetched ? formFrom(fetched) : null), [fetched]);
  const { form, setForm, state: saveState, error: saveError, savedAt, flush, current } = useAutosave(
    id,
    initial,
    setSaved,
  );

  const [panel, setPanel] = useState<Panel>(null);
  const [deleting, setDeleting] = useState(false);
  const [docVersion, setDocVersion] = useState(0);
  const [mode, setMode] = useState<"edit" | "preview">("edit");
  const { data: site } = useApi<SiteProfile>("/api/v1/site");
  const [proposal, setProposal] = useState<Proposal | null>(null);
  const editorRef = useRef<Editor | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const [sectionsOpen, setSectionsOpen] = useState(true);
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setSectionsOpen(readSectionsOpen());
  }, []);
  const toggleSections = () => {
    const next = !sectionsOpen;
    setSectionsOpen(next);
    try {
      localStorage.setItem(SECTIONS_KEY, next ? "1" : "0");
    } catch {}
  };
  const togglePanel = (next: Exclude<Panel, null>) => setPanel((p) => (p === next ? null : next));

  const { data: issueRows, refresh: refreshIssues } = useApi<PieceIssue[]>(
    `/api/v1/content/pieces/${id}/issues?page_size=100`,
  );
  const issues = useMemo(() => issueRows ?? [], [issueRows]);
  const [activeIssue, setActiveIssue] = useState<string | null>(null);
  const openIssues = useMemo(() => issues.filter((i) => i.state === "open"), [issues]);
  const openIssuesRef = useRef(openIssues);
  useEffect(() => {
    openIssuesRef.current = openIssues;
  }, [openIssues]);
  const activeAnchor = issues.find((i) => i.id === activeIssue)?.anchorText ?? null;
  const openAnchors = useMemo(
    () => openIssues.map((i) => i.anchorText).filter((a): a is string => Boolean(a)),
    [openIssues],
  );

  const getDraft = useCallback(() => current(), [current]);
  const getIssues = useCallback(() => openIssuesRef.current, []);
  const agent = useAgent(id, getDraft, getIssues);
  const { launchTask, openTask, findTask, tasksReady, updateTaskHooks } = useAgentTasks();
  const taskKey = `content:${id}`;

  const wordCount = useMemo(
    () => (form?.bodyMarkdown.match(/\S+/g) ?? []).length,
    [form?.bodyMarkdown],
  );

  const propose = useCallback(
    (next: string, note: string): number => {
      const base = current()?.bodyMarkdown ?? "";
      const built = buildProposal(base, next, note);
      if (!built) return 0;
      setProposal(built);
      setActiveIssue(null);
      return pendingCount(built);
    },
    [current],
  );

  const applyMarkdown = useCallback(
    (markdown: string) => {
      setForm((f) => {
        const patch: Partial<typeof f> = { bodyMarkdown: markdown };
        if (!f.h1.trim()) {
          const heading = markdown.match(/^#\s+(.+?)\s*$/m);
          if (heading) patch.h1 = heading[1].trim();
        }
        return patch;
      });
      setDocVersion((v) => v + 1);
    },
    [setForm],
  );

  const finishProposal = useCallback(
    (settled: Proposal) => {
      setProposal(null);
      applyMarkdown(resolve(settled));
    },
    [applyMarkdown],
  );

  const takeAgentSave = useCallback(async () => {
    const fresh = await api<ContentPiece>(`/api/v1/content/pieces/${id}`);
    const live = current();
    if (!live) return;
    const fields = formFrom(fresh);
    const changed = (["title", "h1", "metaDescription", "slug", "targetKeyword"] as const).filter(
      (key) => fields[key] !== live[key],
    );
    if (changed.length > 0) setForm(Object.fromEntries(changed.map((key) => [key, fields[key]])));
    if (fresh.bodyMarkdown !== live.bodyMarkdown) {
      const proposed = propose(fresh.bodyMarkdown, "From the conversation");
      if (proposed === 0) applyMarkdown(fresh.bodyMarkdown);
    }
  }, [applyMarkdown, current, id, propose, setForm]);

  const taskDraft = useCallback(() => {
    const live = current();
    return {
      piece: `"${live?.title ?? ""}" (id ${id})`,
      title: live?.title || "(empty)",
      h1: live?.h1 || "(empty)",
      metaDescription: live?.metaDescription || "(empty)",
      slug: live?.slug || "(empty)",
      targetKeyword: live?.targetKeyword || "(empty)",
      text: live?.bodyMarkdown ? `"""${live.bodyMarkdown}"""` : "(empty so far)",
      openIssues: issuesDraft(openIssuesRef.current),
    };
  }, [current, id]);

  useEffect(() => {
    const taskId = findTask(taskKey);
    if (!taskId) return;
    updateTaskHooks(taskId, { onWrote: takeAgentSave, getDraft: taskDraft });
  }, [findTask, taskKey, tasksReady, takeAgentSave, taskDraft, updateTaskHooks]);

  const openAgent = () => {
    const existing = findTask(taskKey);
    if (existing) {
      updateTaskHooks(existing, { onWrote: takeAgentSave, getDraft: taskDraft });
      openTask(existing);
      return;
    }
    launchTask({
      key: taskKey,
      title: `Edit: ${form?.title || "Untitled piece"}`,
      endpoint: "/api/agent/content-draft",
      emptyHint:
        "Tell Meelu what you want, and it marks its changes in the draft so you can keep or discard each one. If you only ask a question, Meelu answers without changing the draft." +
        (openIssues.length > 0 ? " Meelu can also see every open issue the checks found." : ""),
      draft: taskDraft(),
      getDraft: taskDraft,
      suggestions: [
        ...(openIssues.length > 0
          ? [
              {
                label: `Fix all ${openIssues.length} flagged issues`,
                prompt: "Fix every open issue the checks flagged, all in one pass. Keep every fact and the structure.",
              },
            ]
          : []),
        {
          label: "Better keyword and links",
          prompt: "Check the target keyword against our search data and the internal links against our crawled pages, then improve both.",
        },
        { label: "Tighten the opening", prompt: "Tighten the opening paragraph. Keep every fact." },
        { label: "Is anything unclear?", prompt: "Is anything in this piece unclear or unsupported? Answer, don't rewrite." },
      ],
      onWrote: takeAgentSave,
    });
  };

  const replaceSelection = useCallback(
    (passage: string, replacement: string) => {
      const base = current()?.bodyMarkdown ?? "";
      const at = base.indexOf(passage);
      if (at >= 0 && base.indexOf(passage, at + 1) < 0) {
        propose(base.slice(0, at) + replacement + base.slice(at + passage.length), "Rewrote the selection");
        return;
      }
      const editor = editorRef.current;
      if (!editor) return;
      editor.chain().focus().insertContent(replacement).run();
    },
    [current, propose],
  );

  const paywalledRewrite = async () => {
    showPaywall();
    return null;
  };

  const fixIssue = async (issue: PieceIssue) => {
    if (!issue.anchorText || agent.busy) return;
    setActiveIssue(issue.id);
    const instruction = [
      `A check flagged this passage: ${issue.title}.`,
      issue.detail ?? "",
      issue.suggestion ? `A suggested replacement: "${issue.suggestion}"` : "",
      "Fix it.",
    ]
      .filter(Boolean)
      .join(" ");
    const replacement = await agent.rewritePassage({ instruction, passage: issue.anchorText });
    if (replacement === null) return;
    const base = current()?.bodyMarkdown ?? "";
    const at = base.indexOf(issue.anchorText);
    if (at < 0) return;
    propose(
      base.slice(0, at) + replacement + base.slice(at + issue.anchorText.length),
      `Fix for: ${issue.title}`,
    );
  };

  const setIssueState = async (issue: PieceIssue, state: PieceIssue["state"]) => {
    await api(`/api/v1/content/pieces/${id}/issues/${issue.id}`, { method: "PATCH", body: { state } });
    await refreshIssues();
  };

  const applyIssue = async (issue: PieceIssue) => {
    if (!issue.anchorText || issue.suggestion === null) return;
    const base = current()?.bodyMarkdown ?? "";
    const at = base.indexOf(issue.anchorText);
    if (at < 0) return;
    setActiveIssue(issue.id);
    propose(
      base.slice(0, at) + issue.suggestion + base.slice(at + issue.anchorText.length),
      `Fix for: ${issue.title}`,
    );
    await setIssueState(issue, "fixed");
  };

  const exportTo = async (target: ExportTarget, app: string | null) => {
    const endpoint = "/api/agent/ask-content";
    if (!canAsk(endpoint) || !hasDesk(target)) {
      showPaywall();
      return;
    }
    const key = `content-export:${id}:${target}`;
    const existing = findTask(key);
    if (existing) {
      openTask(existing);
      return;
    }
    await flush();
    const live = current();
    const title = live?.title || "Untitled page";
    const where =
      target === "cms"
        ? app
          ? `my ${app}`
          : "my CMS (Webflow, WordPress.com or Contentful)"
        : app
          ? `my ${app}`
          : "my docs (Notion or Google Docs)";
    const steps =
      target === "cms"
        ? [
            `Save my content piece "${title}" (id ${id}) as a draft in ${where}.`,
            "First load the CMS desk and check whether this website has a CMS connected. If none is connected, tell me to connect one in Settings, under Connections, and stop there.",
            "Use the piece exactly as saved, with its title, slug and meta description. Show me what you will save and where, and save it only after I say yes. Do not publish it.",
            `Once the draft exists, save its link with content_save_export_link, where "cms".`,
          ]
        : [
            `Save my content piece "${title}" (id ${id}) as a new page in ${where}.`,
            "First load the Docs desk and check whether this website has Notion or Google Docs connected. If neither is connected, tell me to connect one in Settings, under Connections, and stop there.",
            "Use the piece exactly as saved: the title, then the meta description and target keyword, then the full text with its headings. Show me where you will put it, and create it only after I say yes.",
            `Once the page exists, save its link with content_save_export_link, where "docs".`,
          ];
    launchTask({
      key,
      title: target === "cms" ? "Export to CMS" : "Export to docs",
      endpoint,
      emptyHint:
        target === "cms"
          ? "Meelu checks your CMS connection, then saves the page as a draft once you approve it."
          : "Meelu checks your Notion or Google Docs connection, then saves the page once you approve it.",
      draft: {},
      autoStart: steps.join(" "),
      onWrote: async (tool) => {
        if (!tool.endsWith("content_save_export_link")) return;
        const fresh = await api<ContentPiece>(`/api/v1/content/pieces/${id}`).catch(() => null);
        if (fresh) setExportLinks({ cmsUrl: fresh.cmsUrl ?? null, docsUrl: fresh.docsUrl ?? null });
      },
    });
  };

  const selectIssue = (issue: PieceIssue) => {
    setActiveIssue(issue.id);
    if (issue.anchorText && editorRef.current) scrollToAnchor(editorRef.current, issue.anchorText);
  };

  if (loading || (piece && !form)) {
    return (
      <div className="py-10">
        <Spinner />
      </div>
    );
  }

  if (error || !piece || !form) {
    return (
      <div>
        <Back />
        <Card className="text-sm text-sub">{error ?? "This piece no longer exists."}</Card>
      </div>
    );
  }

  const saveLabel =
    saveState === "saved" && savedAt
      ? `Saved · ${formatRelative(savedAt.toISOString())}`
      : SAVE_LABEL[saveState];

  return (
    <div data-full-bleed className="-mx-8 -my-8 flex h-screen flex-col overflow-hidden">
      <div className="flex h-14 shrink-0 items-center justify-between border-b border-edge bg-panel px-8">
        <div className="flex items-center gap-4">
          <Back />
          <TopToggle active={sectionsOpen} onClick={toggleSections}>
            <PanelLeft size={14} /> Sections
          </TopToggle>
          <div className="flex rounded-lg border border-edge2 p-0.5 text-xs">
            {(["edit", "preview"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 transition-colors cursor-pointer",
                  mode === m ? "bg-accent-soft text-accent" : "text-sub hover:text-ink",
                )}
              >
                {m === "edit" ? <PencilLine size={13} /> : <Eye size={13} />}
                {m === "edit" ? "Edit" : "Preview"}
              </button>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className={cn("text-xs", saveState === "error" ? "text-bad" : "text-faint")} title={saveError ?? undefined}>
            {saveLabel}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={saveState !== "dirty" && saveState !== "error"}
            onClick={() => void flush()}
          >
            Save
          </Button>
          <ExportMenu target="cms" savedUrl={cmsUrl} onPick={(app) => void exportTo("cms", app)} />
          <ExportMenu target="docs" savedUrl={docsUrl} onPick={(app) => void exportTo("docs", app)} />
          <TopToggle active={panel === "rail"} onClick={() => togglePanel("rail")}>
            <PanelRight size={14} /> Details
          </TopToggle>
          <TopToggle active={panel === "checks"} onClick={() => (ai ? togglePanel("checks") : showPaywall())}>
            <CheckIcon /> Checks
            {openIssues.length > 0 && (
              <span className="inline-flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-warn/10 px-1.5 text-[11px] text-warn">
                {openIssues.length}
              </span>
            )}
          </TopToggle>
          <TopToggle active={false} onClick={openAgent}>
            <Sparkles size={14} className="text-accent" /> Write with Meelu
          </TopToggle>
        </div>
      </div>

      <div className="flex min-h-0 flex-1">
        {sectionsOpen && <SectionsPanel markdown={form.bodyMarkdown} issues={openIssues} scrollRef={scrollRef} />}
        <div ref={scrollRef} className="min-w-0 flex-1 overflow-y-auto px-16 py-14">
          <div className="mx-auto max-w-[680px]">
            <PageFields
              form={form}
              onChange={setForm}
              meta={
                <>
                  <span>{wordCount} words</span>
                  <span>·</span>
                  <span>{readingTime(wordCount)}</span>
                  <span>·</span>
                  <span>edited {formatRelative(piece.updatedAt)}</span>
                </>
              }
            />

            {proposal ? (
              <ProposalReview proposal={proposal} onChange={setProposal} onDone={finishProposal} />
            ) : (
              <Document
                markdown={form.bodyMarkdown}
                version={docVersion}
                onChange={(md) => setForm({ bodyMarkdown: md })}
                onSelectionRequest={ai ? agent.rewritePassage : paywalledRewrite}
                onReplaceSelection={replaceSelection}
                anchors={openAnchors}
                activeAnchor={activeAnchor}
                editorRef={editorRef}
                editable={mode === "edit"}
                siteOrigin={site?.domain ? `https://${site.domain}` : undefined}
              />
            )}
          </div>
        </div>

        {panel === "rail" && <Rail piece={piece} onDelete={() => setDeleting(true)} />}
        {panel === "checks" && (
          <ChecksPanel
            issues={issues}
            activeId={activeIssue}
            agentBusy={agent.busy}
            onClose={() => setPanel(null)}
            onSelect={selectIssue}
            onEdit={selectIssue}
            onFix={(issue) => void fixIssue(issue)}
            onApply={(issue) => void applyIssue(issue)}
            onState={(issue, state) => void setIssueState(issue, state)}
          />
        )}
      </div>

      <ConfirmDelete
        open={deleting}
        onClose={() => setDeleting(false)}
        what={`“${form.title || "this piece"}”`}
        onConfirm={async () => {
          await api(`/api/v1/content/pieces/${id}`, { method: "DELETE" });
          router.push("/dashboard/content");
        }}
      />
    </div>
  );
}

function TopToggle({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <Button
      variant="outline"
      size="sm"
      onClick={onClick}
      className={cn(active && "border-accent/30 bg-accent-soft text-accent hover:bg-accent-soft")}
    >
      {children}
    </Button>
  );
}

function Back() {
  return (
    <Link
      href="/dashboard/content"
      className="inline-flex items-center gap-1.5 text-sm text-sub transition-colors hover:text-ink"
    >
      <ArrowLeft size={14} /> Content
    </Link>
  );
}
