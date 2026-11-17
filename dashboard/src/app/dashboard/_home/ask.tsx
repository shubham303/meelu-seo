"use client";

import { useState, type FormEvent, type KeyboardEvent } from "react";
import { ArrowRight } from "lucide-react";
import { useAskMeelu } from "@/components/page";
import type { PromptChip } from "@/features/prompt-chips/lib";

const ASK_ACTION = "ask-overview";

const STARTERS: PromptChip[] = [
  { label: "What should I fix first this week?", prompt: "Look at my open suggestions and data. What should I fix first this week, and why?" },
  { label: "Which pages lost clicks?", prompt: "Which pages lost Google clicks recently, and what changed on them?" },
  { label: "What are my agents doing?", prompt: "What are my agents doing right now, and what did they find recently?" },
  { label: "Plan next month's content", prompt: "Look at my content plans and searches. What should I write next month?" },
];

function taskTitle(question: string): string {
  const clean = question.replace(/\s+/g, " ").trim();
  return clean.length > 52 ? `${clean.slice(0, 49).trimEnd()}…` : clean;
}

export function AskBox({ title }: { title: string }) {
  const ask = useAskMeelu();
  const [draft, setDraft] = useState("");

  const send = (question: string) => {
    const text = question.trim();
    if (!text) return;
    const launched = ask({ askAction: ASK_ACTION, askTitle: taskTitle(text), askChips: STARTERS, autoStart: text });
    if (launched) setDraft("");
  };

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    send(draft);
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      send(draft);
    }
  };

  return (
    <section aria-labelledby="ask-title" className="flex flex-col gap-3.5">
      <h1 id="ask-title" className="font-display text-[28px] font-bold leading-tight text-ink sm:text-[30px]">
        {title}
      </h1>
      <form
        onSubmit={onSubmit}
        className="flex flex-col gap-2.5 rounded-[18px] border border-[#c7d2fe] bg-panel p-3.5 shadow-[0_14px_34px_-22px_rgba(79,70,229,.45)]"
      >
        <label htmlFor="home-ask" className="sr-only">
          Ask Meelu about your website
        </label>
        <textarea
          id="home-ask"
          rows={2}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Ask anything about your website, for example: why did my clicks drop last week?"
          className="w-full resize-none border-0 bg-transparent px-1.5 py-1 text-base leading-normal text-ink outline-none placeholder:text-faint"
        />
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <span className="text-[13px] text-sub">The answer opens on the right, and your agents keep working.</span>
          <button
            type="submit"
            disabled={!draft.trim()}
            className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl bg-accent px-5 text-[15px] font-semibold text-white hover:bg-accent-hi disabled:cursor-default disabled:opacity-60"
          >
            Ask Meelu
            <ArrowRight size={16} aria-hidden />
          </button>
        </div>
      </form>
      <div className="flex flex-wrap gap-2">
        {STARTERS.map((chip) => (
          <button
            key={chip.label}
            type="button"
            onClick={() => send(chip.prompt)}
            className="min-h-9 cursor-pointer rounded-full border border-edge bg-panel px-3.5 text-[13px] text-[#334155] hover:bg-panel2"
          >
            {chip.label}
          </button>
        ))}
      </div>
    </section>
  );
}
