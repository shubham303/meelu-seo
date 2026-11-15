"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { cn } from "@/lib/utils";
import type { PieceIssue } from "../types";

interface Section {
  label: string;
  level: number;
  words: number;
  issues: number;
}

const HEADING = /^(#{2,4})\s+(.+?)\s*#*\s*$/;
const FENCE = /^\s*(```|~~~)/;
const HEADING_SELECTOR = ".piece-doc > h2, .piece-doc > h3, .piece-doc > h4";
const ACTIVE_OFFSET = 80;

function plain(text: string): string {
  return text
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/[*_`~]/g, "");
}

function outline(markdown: string, issues: PieceIssue[]): Section[] {
  const heads: Array<{ label: string; level: number; start: number }> = [];
  const lines = markdown.split("\n");
  let fenced = false;
  lines.forEach((line, index) => {
    if (FENCE.test(line)) fenced = !fenced;
    if (fenced) return;
    const match = line.match(HEADING);
    if (match) heads.push({ label: plain(match[2]), level: match[1].length, start: index });
  });

  const ownText = heads.map((head, i) => {
    const end = i + 1 < heads.length ? heads[i + 1].start : lines.length;
    return plain(lines.slice(head.start + 1, end).join("\n"));
  });
  const ownWords = ownText.map((text) => (text.match(/\S+/g) ?? []).length);

  const issueCounts = heads.map(() => 0);
  for (const issue of issues) {
    const anchor = issue.anchorText ? plain(issue.anchorText).trim() : "";
    if (!anchor) continue;
    const at = ownText.findIndex((text) => text.includes(anchor));
    if (at >= 0) issueCounts[at] += 1;
  }

  return heads.map((head, i) => {
    let words = ownWords[i];
    for (let j = i + 1; j < heads.length && heads[j].level > head.level; j++) words += ownWords[j];
    return { label: head.label, level: head.level, words, issues: issueCounts[i] };
  });
}

export function SectionsPanel({
  markdown,
  issues,
  scrollRef,
}: {
  markdown: string;
  issues: PieceIssue[];
  scrollRef: React.RefObject<HTMLDivElement | null>;
}) {
  const sections = useMemo(() => outline(markdown, issues), [markdown, issues]);
  const [active, setActive] = useState(-1);

  const headings = useCallback(
    () => Array.from(scrollRef.current?.querySelectorAll<HTMLElement>(HEADING_SELECTOR) ?? []),
    [scrollRef],
  );

  useEffect(() => {
    const container = scrollRef.current;
    if (!container) return;
    const track = () => {
      const top = container.getBoundingClientRect().top + ACTIVE_OFFSET;
      let current = -1;
      headings().forEach((el, i) => {
        if (el.getBoundingClientRect().top <= top) current = i;
      });
      setActive(current);
    };
    track();
    container.addEventListener("scroll", track, { passive: true });
    return () => container.removeEventListener("scroll", track);
  }, [headings, scrollRef, markdown]);

  const jump = (index: number) => {
    headings()[index]?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <aside className="flex w-[248px] shrink-0 flex-col gap-3 overflow-y-auto border-r border-edge bg-panel px-3.5 py-6">
      <div className="flex items-baseline justify-between px-2">
        <p className="text-[10px] font-medium uppercase tracking-[.08em] text-faint">Sections</p>
        {sections.length > 0 && <span className="text-[11px] tabular-nums text-faint">{sections.length}</span>}
      </div>
      {sections.length === 0 ? (
        <p className="px-2 text-xs leading-relaxed text-faint">
          There are no sections yet. Add headings to the page and they will show up here.
        </p>
      ) : (
        <div className="flex flex-col gap-px">
          {sections.map((section, i) => (
            <button
              key={i}
              type="button"
              onClick={() => jump(i)}
              title={section.label}
              style={{ paddingLeft: 8 + (section.level - 2) * 14 }}
              className={cn(
                "flex w-full items-center gap-2 rounded-md py-1.5 pr-2 text-left text-[13px] transition-colors cursor-pointer",
                section.level === 2 && "font-medium",
                i === active
                  ? "bg-accent-soft text-accent"
                  : cn(section.level === 2 ? "text-ink" : "text-sub", "hover:bg-panel2 hover:text-ink"),
              )}
            >
              <span className="min-w-0 flex-1 truncate">{section.label}</span>
              {section.issues > 0 && (
                <span className="inline-flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-warn/10 px-1.5 text-[11px] font-normal text-warn">
                  {section.issues}
                </span>
              )}
              <span className="text-[11px] font-normal tabular-nums text-faint">
                {section.words.toLocaleString("en-US")}
              </span>
            </button>
          ))}
        </div>
      )}
    </aside>
  );
}
