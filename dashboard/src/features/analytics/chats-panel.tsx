"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { PanelLeftClose, PanelLeftOpen, Plus, X } from "lucide-react";
import { ConfirmDelete } from "@/components/ui";
import { api, apiPaged, useCurrentSite } from "@/lib/use-api";
import { cn } from "@/lib/utils";
import type { AnalyticsChatSummary } from "@/lib/types";
import { closeChatSession } from "./chat-session";
import { CHATS_PAGE_SIZE, chatHref, chatsChanged, onChatsChanged, startNewChat } from "./chats";

const NEW_CHAT = "/dashboard/analytics";
const COLLAPSED_KEY = "meelu.analytics.chats.collapsed";

function readCollapsed(): boolean {
  try {
    return localStorage.getItem(COLLAPSED_KEY) === "1";
  } catch {
    return false;
  }
}

export function ChatsPanel() {
  const pathname = usePathname();
  const router = useRouter();
  const siteId = useCurrentSite();
  const [chats, setChats] = useState<AnalyticsChatSummary[]>([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setCollapsed(readCollapsed());
  }, []);

  const toggleCollapsed = () => {
    const next = !collapsed;
    setCollapsed(next);
    try {
      localStorage.setItem(COLLAPSED_KEY, next ? "1" : "0");
    } catch {}
  };

  const load = useCallback(async (next: number) => {
    setLoading(true);
    try {
      const res = await apiPaged<AnalyticsChatSummary>(
        `/api/v1/analytics/chats?page=${next}&page_size=${CHATS_PAGE_SIZE}`,
      );
      setChats((prev) => {
        if (next === 1) return res.data;
        const seen = new Set(prev.map((c) => c.id));
        return [...prev, ...res.data.filter((c) => !seen.has(c.id))];
      });
      setHasMore(res.pagination.has_next);
      setPage(next);
    } catch {
      if (next === 1) setChats([]);
      setHasMore(false);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load(1);
  }, [load, siteId]);

  useEffect(() => onChatsChanged(() => void load(1)), [load]);

  const deleteChat = async (id: string) => {
    setDeleteError(null);
    try {
      await api(`/api/v1/analytics/chats/${id}`, { method: "DELETE" });
    } catch (e) {
      setDeleteError(e instanceof Error ? e.message : "Could not delete this chat.");
      return;
    }
    if (pathname === chatHref(id)) {
      startNewChat();
      router.replace(NEW_CHAT);
    }
    closeChatSession(id);
    chatsChanged();
  };

  const rowTone = (active: boolean) =>
    active ? "bg-accent-soft text-accent" : "text-sub hover:bg-panel2 hover:text-ink";

  if (collapsed) {
    return (
      <aside className="flex w-12 shrink-0 flex-col items-center gap-1 border-r border-edge bg-panel py-4">
        <button
          type="button"
          onClick={toggleCollapsed}
          title="Show chats"
          aria-label="Show chats"
          className="rounded-lg p-1.5 text-faint transition-colors hover:bg-panel2 hover:text-ink cursor-pointer"
        >
          <PanelLeftOpen size={16} />
        </button>
        <Link
          href={NEW_CHAT}
          onClick={startNewChat}
          title="New chat"
          aria-label="New chat"
          className="rounded-lg p-1.5 text-faint transition-colors hover:bg-panel2 hover:text-ink"
        >
          <Plus size={16} />
        </Link>
      </aside>
    );
  }

  return (
    <aside className="flex w-[248px] shrink-0 flex-col gap-3 overflow-y-auto border-r border-edge bg-panel px-3.5 py-6">
      <div className="flex items-center justify-between pl-2">
        <p className="text-[10px] font-medium uppercase tracking-[.08em] text-faint">Chats</p>
        <button
          type="button"
          onClick={toggleCollapsed}
          title="Hide chats"
          aria-label="Hide chats"
          className="rounded-lg p-1 text-faint transition-colors hover:bg-panel2 hover:text-ink cursor-pointer"
        >
          <PanelLeftClose size={15} />
        </button>
      </div>
      <div className="flex flex-col gap-px">
        <Link
          href={NEW_CHAT}
          onClick={startNewChat}
          className={cn(
            "flex items-center gap-2 rounded-md px-2 py-1.5 text-[13px] font-medium transition-colors",
            rowTone(pathname === NEW_CHAT),
          )}
        >
          <Plus size={13} className="shrink-0" /> New chat
        </Link>
        {chats.map((chat) => (
          <div
            key={chat.id}
            className={cn(
              "flex items-center rounded-md transition-colors",
              rowTone(pathname === chatHref(chat.id)),
            )}
          >
            <Link
              href={chatHref(chat.id)}
              title={chat.title}
              className="min-w-0 flex-1 truncate py-1.5 pl-2 text-[13px]"
            >
              {chat.title}
            </Link>
            <button
              type="button"
              onClick={() => setDeletingId(chat.id)}
              aria-label={`Delete ${chat.title}`}
              title="Delete chat"
              className="mx-1 shrink-0 rounded p-1 text-faint transition-colors hover:text-bad cursor-pointer"
            >
              <X size={13} />
            </button>
          </div>
        ))}
      </div>
      {!loading && chats.length === 0 && (
        <p className="px-2 text-xs leading-relaxed text-faint">
          No chats yet. Questions you ask show up here.
        </p>
      )}
      {deleteError && <p className="px-2 text-xs text-bad">{deleteError}</p>}
      {hasMore && (
        <button
          type="button"
          disabled={loading}
          onClick={() => void load(page + 1)}
          className="w-full cursor-pointer rounded-md px-2 py-1 text-left text-[12px] text-faint transition-colors hover:text-ink disabled:opacity-50"
        >
          {loading ? "Loading…" : "Show more"}
        </button>
      )}
      <ConfirmDelete
        open={deletingId !== null}
        what="this chat"
        onClose={() => setDeletingId(null)}
        onConfirm={() => (deletingId ? deleteChat(deletingId) : undefined)}
      />
    </aside>
  );
}
