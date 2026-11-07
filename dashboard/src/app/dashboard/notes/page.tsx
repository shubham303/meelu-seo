"use client";

import { useMemo, useState, type FormEvent, type KeyboardEvent } from "react";
import {
  BookOpen,
  MessageSquareWarning,
  NotebookPen,
  Pencil,
  Search as SearchIcon,
  Trash2,
  X,
} from "lucide-react";
import { PageEnter } from "@/components/animate";
import {
  Button,
  ConfirmDelete,
  EmptyState,
  IconButton,
  PageHeader,
  Spinner,
  Textarea,
} from "@/components/ui";
import { api, useApi } from "@/lib/use-api";
import { cn, formatRelative } from "@/lib/utils";
import { NOTE_KINDS, type Note, type NoteHit, type NoteKind } from "@/lib/types";

const KIND_LABEL: Record<NoteKind, string> = {
  note: "Rule",
  feedback: "Correction",
};

const KIND_PLURAL: Record<NoteKind, string> = {
  note: "Rules",
  feedback: "Corrections",
};

const KIND_HINT: Record<NoteKind, string> = {
  note: "How you want things done",
  feedback: "Something it got wrong once",
};

interface SearchResult {
  hits: NoteHit[];
  mode: string;
  note?: string;
}

export default function NotesPage() {
  const {
    data,
    loading,
    error,
    refresh: reload,
  } = useApi<Note[]>("/api/v1/notes?page_size=100");
  const notes = useMemo(() => data ?? [], [data]);

  const [query, setQuery] = useState("");
  const [searched, setSearched] = useState<SearchResult | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [editing, setEditing] = useState<Note | null>(null);
  const [deleting, setDeleting] = useState<Note | null>(null);

  const refresh = async () => {
    setSearched(null);
    setQuery("");
    await reload();
  };

  async function runSearch(e: FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (!q) {
      setSearched(null);
      return;
    }
    try {
      setSearched(await api<SearchResult>(`/api/v1/notes?q=${encodeURIComponent(q)}&limit=25`));
      setProblem(null);
    } catch (err) {
      setProblem(err instanceof Error ? err.message : "Could not search the notes.");
    }
  }

  const shown: Note[] = searched ? searched.hits : notes;
  const byKind = (k: NoteKind) => shown.filter((n) => n.kind === k);
  const total = (k: NoteKind) => notes.filter((n) => n.kind === k).length;
  const lastChange = notes.reduce<string | null>(
    (latest, n) => (!latest || n.updatedAt > latest ? n.updatedAt : latest),
    null,
  );

  return (
    <PageEnter>
      <PageHeader
        title="Notes"
        description="Your coworker reads this brief before every task. A line here outranks whatever it was about to do."
      />

      <div className="mx-auto grid max-w-5xl gap-7 lg:grid-cols-[minmax(0,1fr)_260px]">
        <div className="min-w-0 space-y-5">
          <Composer onSaved={refresh} />

          <section className="overflow-hidden rounded-2xl border border-edge bg-panel">
            <header className="flex flex-wrap items-center justify-between gap-3 border-b border-edge bg-panel2 px-5 py-3">
              <h2 className="font-display text-[15px] text-ink">
                {searched ? "Matching notes" : "The brief"}
              </h2>
              <form onSubmit={runSearch} className="relative w-full sm:w-60">
                <SearchIcon className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-faint" />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Find in brief…"
                  className="w-full rounded-lg border border-edge bg-panel py-1 pl-8 pr-7 text-[13px] text-ink placeholder:text-faint focus:border-accent focus:outline-none"
                />
                {searched && (
                  <button
                    type="button"
                    aria-label="Clear search"
                    onClick={() => void refresh()}
                    className="absolute right-2 top-1/2 -translate-y-1/2 text-faint transition-colors hover:text-ink"
                  >
                    <X size={13} />
                  </button>
                )}
              </form>
            </header>

            {(problem || error) && <p className="px-5 pt-3 text-sm text-bad">{problem ?? error}</p>}
            {searched?.note && <p className="px-5 pt-3 text-xs text-faint">{searched.note}</p>}

            {loading ? (
              <Spinner className="py-10" />
            ) : shown.length === 0 ? (
              <div className="p-5">
                <EmptyState
                  icon={searched ? SearchIcon : NotebookPen}
                  title={searched ? "No note matches that" : "The brief is empty"}
                  hint={
                    searched
                      ? "Try fewer, plainer words, or clear the search to see everything."
                      : "The next time you correct your coworker, or explain how you want something done, add it above — it reads this before every task."
                  }
                />
              </div>
            ) : (
              NOTE_KINDS.map((k, i) => (
                <BriefSection
                  key={k}
                  kind={k}
                  notes={byKind(k)}
                  divided={i > 0}
                  editing={editing}
                  onEdit={setEditing}
                  onDelete={setDeleting}
                  onSaved={async () => {
                    setEditing(null);
                    await refresh();
                  }}
                />
              ))
            )}
          </section>
        </div>

        <aside className="space-y-3">
          <div className="rounded-xl border border-edge bg-panel p-4">
            <h3 className="mb-2 text-xs font-medium text-sub">In the brief</h3>
            <Stat label="Rules" value={total("note")} className="text-accent" />
            <Stat label="Corrections" value={total("feedback")} className="text-warn" />
            <Stat label="Last change" value={lastChange ? formatRelative(lastChange) : "—"} />
          </div>
          <div className="rounded-xl border border-edge bg-panel p-4 text-[12.5px] leading-relaxed text-sub">
            <h3 className="mb-2 text-xs font-medium text-sub">What makes a good note</h3>
            <p>Still true next month, and specific enough to act on.</p>
            <p className="mt-2 text-ink">
              <span className="mr-1.5 text-bad">✕</span>“Be careful with titles”
            </p>
            <p className="mt-1 text-ink">
              <span className="mr-1.5 text-good">✓</span>“Titles under 60 characters, brand at the end”
            </p>
          </div>
        </aside>
      </div>

      <ConfirmDelete
        open={!!deleting}
        onClose={() => setDeleting(null)}
        what="this note"
        onConfirm={async () => {
          if (!deleting) return;
          await api(`/api/v1/notes/${deleting.id}`, { method: "DELETE" });
          setDeleting(null);
          await refresh();
        }}
      />
    </PageEnter>
  );
}

function Stat({
  label,
  value,
  className,
}: {
  label: string;
  value: string | number;
  className?: string;
}) {
  return (
    <div className="flex items-center justify-between py-1 text-[13px]">
      <span className="text-sub">{label}</span>
      <span className={cn("font-semibold tabular-nums text-ink", className)}>{value}</span>
    </div>
  );
}

function BriefSection({
  kind,
  notes,
  divided,
  editing,
  onEdit,
  onDelete,
  onSaved,
}: {
  kind: NoteKind;
  notes: Note[];
  divided: boolean;
  editing: Note | null;
  onEdit: (n: Note | null) => void;
  onDelete: (n: Note) => void;
  onSaved: () => void | Promise<void>;
}) {
  const isRule = kind === "note";
  const Icon = isRule ? BookOpen : MessageSquareWarning;
  return (
    <div className={cn("px-5 pb-3", divided && "border-t border-edge")}>
      <h3 className="flex items-center gap-1.5 pb-1.5 pt-3.5 text-[10px] font-medium uppercase tracking-wider text-faint">
        <Icon size={12} className={isRule ? "text-accent" : "text-warn"} />
        {KIND_PLURAL[kind]} · {notes.length}
      </h3>
      {notes.length === 0 ? (
        <p className="py-2 text-[13px] text-faint">
          {isRule ? "No rules yet." : "No corrections yet."}
        </p>
      ) : (
        <ul>
          {notes.map((n) =>
            editing?.id === n.id ? (
              <li key={n.id} className="-mx-3 my-1 rounded-lg border border-accent/40 bg-bg p-3">
                <NoteEditor note={n} onClose={() => onEdit(null)} onSaved={onSaved} />
              </li>
            ) : (
              <li
                key={n.id}
                className="group -mx-3 flex items-start gap-2.5 rounded-lg px-3 py-2 transition-colors hover:bg-panel2"
              >
                <span
                  className={cn(
                    "w-3.5 shrink-0 pt-0.5 font-mono text-xs",
                    isRule ? "text-accent" : "text-warn",
                  )}
                >
                  {isRule ? "—" : "!"}
                </span>
                <p className="min-w-0 flex-1 whitespace-pre-wrap text-sm leading-relaxed text-ink">
                  {n.note}
                </p>
                <span className="shrink-0 pt-0.5 text-[11px] text-faint group-hover:hidden group-focus-within:hidden">
                  {formatRelative(n.updatedAt)}
                </span>
                <span className="-my-1 hidden shrink-0 items-center gap-0.5 group-hover:flex group-focus-within:flex">
                  <IconButton aria-label="Edit note" onClick={() => onEdit(n)}>
                    <Pencil size={13} />
                  </IconButton>
                  <IconButton aria-label="Delete note" onClick={() => onDelete(n)}>
                    <Trash2 size={13} />
                  </IconButton>
                </span>
              </li>
            ),
          )}
        </ul>
      )}
    </div>
  );
}

function KindCards({
  value,
  onChange,
}: {
  value: NoteKind;
  onChange: (k: NoteKind) => void;
}) {
  return (
    <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Kind of note">
      {NOTE_KINDS.map((k) => {
        const on = value === k;
        return (
          <button
            key={k}
            type="button"
            role="radio"
            aria-checked={on}
            onClick={() => onChange(k)}
            className={cn(
              "flex min-w-[150px] flex-col rounded-lg border px-2.5 py-1.5 text-left transition-colors",
              on
                ? k === "note"
                  ? "border-accent bg-accent-soft"
                  : "border-warn bg-warn/10"
                : "border-edge bg-bg hover:border-edge2",
            )}
          >
            <span
              className={cn(
                "text-[13px] font-medium",
                on ? (k === "note" ? "text-accent" : "text-warn") : "text-ink",
              )}
            >
              {KIND_LABEL[k]}
            </span>
            <span className="text-[11px] text-faint">{KIND_HINT[k]}</span>
          </button>
        );
      })}
    </div>
  );
}

function submitOnModEnter(e: KeyboardEvent<HTMLTextAreaElement>, submit: () => void) {
  if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
    e.preventDefault();
    submit();
  }
}

function Composer({ onSaved }: { onSaved: () => void | Promise<void> }) {
  const [note, setNote] = useState("");
  const [kind, setKind] = useState<NoteKind>("note");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save() {
    if (!note.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      await api("/api/v1/notes", { method: "POST", body: { note: note.trim(), kind } });
      setNote("");
      setKind("note");
      await onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save that.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        void save();
      }}
      className="rounded-2xl border border-edge bg-panel px-4 py-3.5 transition-shadow focus-within:border-accent/40 focus-within:shadow-[0_0_0_4px_var(--color-accent-soft)]"
    >
      <Textarea
        value={note}
        onChange={(e) => setNote(e.target.value)}
        onKeyDown={(e) => submitOnModEnter(e, () => void save())}
        rows={2}
        placeholder='Add a line to the brief — e.g. "We do not sell to agencies — stop suggesting agency keywords"'
        className="border-0 bg-transparent p-0 text-[15px] focus:ring-0"
      />
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-edge pt-3">
        <KindCards value={kind} onChange={setKind} />
        <Button type="submit" disabled={busy || !note.trim()}>
          {busy ? "Adding…" : "Add to brief"}
        </Button>
      </div>
      {error && <p className="mt-2 text-xs text-bad">{error}</p>}
    </form>
  );
}

function NoteEditor({
  note,
  onClose,
  onSaved,
}: {
  note: Note;
  onClose: () => void;
  onSaved: () => void | Promise<void>;
}) {
  const [text, setText] = useState(note.note);
  const [kind, setKind] = useState<NoteKind>(note.kind);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const changed = text.trim() !== note.note || kind !== note.kind;

  async function save() {
    if (!text.trim() || !changed || busy) return;
    setBusy(true);
    setError(null);
    try {
      await api(`/api/v1/notes/${note.id}`, {
        method: "PUT",
        body: { note: text.trim(), kind },
      });
      await onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save that.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <Textarea
        autoFocus
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Escape") onClose();
          submitOnModEnter(e, () => void save());
        }}
        rows={3}
      />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <KindCards value={kind} onChange={setKind} />
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button size="sm" onClick={() => void save()} disabled={busy || !text.trim() || !changed}>
            {busy ? "Saving…" : "Save"}
          </Button>
        </div>
      </div>
      {error && <p className="text-xs text-bad">{error}</p>}
    </div>
  );
}
