"use client";

import { useState, useSyncExternalStore } from "react";
import { BookmarkPlus } from "lucide-react";
import { usePinnedSite } from "@/components/agent";
import { AgentChat, type AgentChatItem } from "@/components/agent/agent-chat";
import { PermissionPrompt } from "@/components/agent/permission-prompt";
import { ask as askChips, SAVE_REPORT_PROMPT } from "@/features/prompt-chips/analytics";
import { openChatSession, type Decision } from "./chat-session";

export function AnalyticsChatView({ chatId }: { chatId?: string }) {
  const siteId = usePinnedSite();
  const [session] = useState(() => openChatSession(chatId, siteId));
  const { chat, items, hasEarlier, loading, busy, error } = useSyncExternalStore(
    session.subscribe,
    session.getState,
    session.getState,
  );

  const send = (message: string, displayAs?: string) => void session.send(message, displayAs);
  const loadEarlier = () => session.loadEarlier();
  const answer = (requestId: string, decision: Decision) => session.answer(requestId, decision);

  const lastAnswer = items.findLastIndex((i) => i.kind === "assistant");
  const chatItems: AgentChatItem[] = [];
  if (hasEarlier) {
    chatItems.push({
      kind: "custom",
      key: "earlier",
      render: (
        <button
          type="button"
          onClick={() => void loadEarlier()}
          className="mx-auto block cursor-pointer text-xs text-faint transition-colors hover:text-ink"
        >
          Show earlier messages
        </button>
      ),
    });
  }
  items.forEach((item, index) => {
    if (item.kind === "permission") {
      chatItems.push({
        kind: "custom",
        key: item.id,
        render: <PermissionPrompt item={item} onAnswer={(d) => void answer(item.requestId, d)} />,
      });
    } else {
      chatItems.push({ kind: item.kind, key: item.id, text: item.text });
    }
    if (index === lastAnswer && !busy) {
      chatItems.push({
        kind: "custom",
        key: `${item.id}-save`,
        render: (
          <button
            type="button"
            onClick={() => void send(SAVE_REPORT_PROMPT, "Save this as a report")}
            className="inline-flex items-center gap-1.5 rounded-full border border-accent/30 bg-accent-soft px-3 py-1.5 text-xs font-medium text-accent transition-colors hover:border-accent cursor-pointer"
          >
            <BookmarkPlus size={13} /> Save as report
          </button>
        ),
      });
    }
  });

  return (
    <div className="flex h-full min-w-0 flex-col">
      <div className="flex h-14 shrink-0 items-center border-b border-edge bg-panel px-8">
        <h1 className="truncate font-display text-lg text-ink">{chat?.title ?? "New analysis"}</h1>
      </div>
      <AgentChat
        className="mx-auto min-h-0 w-full max-w-4xl flex-1 px-8 pt-6 pb-20"
        items={chatItems}
        busy={busy}
        thinkingLabel="Meelu is analysing"
        emptyState={
          loading ? null : (
            <p className="text-sm text-sub">
              Ask about this website&apos;s Search Console and Analytics data. Meelu shapes the data
              in the database, runs the analysis there and shows you what it found.
            </p>
          )
        }
        chips={chatId ? [] : askChips}
        chipsRoomy
        onPickChip={(chip) => void send(chip.prompt, chip.label)}
        onSend={(text) => void send(text)}
        onStop={() => session.stop()}
        error={error}
        disabled={loading}
        placeholder="Ask about this website's data…"
        busyPlaceholder="Meelu is working…"
        autoFocus
      />
    </div>
  );
}
