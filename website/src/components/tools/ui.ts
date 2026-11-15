export const toolCard =
  "rounded-[20px] border border-edge bg-white p-5 shadow-[0_24px_60px_rgba(15,23,42,0.08)] sm:p-8";

export const toolLabel = "text-[13px] font-bold uppercase tracking-[.08em] text-faint";

export const toolInput =
  "h-12 rounded-xl border border-edge2 bg-bg px-4 text-base text-ink placeholder:text-faint focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/30";

export const toolTextarea =
  "w-full resize-y rounded-xl border border-edge2 bg-bg p-4 text-base leading-relaxed text-ink placeholder:text-faint focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/30";

export const toolButton =
  "inline-flex h-12 shrink-0 items-center justify-center gap-2 rounded-xl bg-accent px-6 text-[15px] font-semibold text-white transition-colors hover:bg-accent-hi disabled:opacity-60";

export const toolTabs = "flex w-full items-stretch gap-1 rounded-xl border border-edge2 bg-white p-1 sm:inline-flex sm:w-auto";

export function toolTab(active: boolean) {
  return `inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg px-2 py-2 text-center text-sm font-medium leading-tight transition-colors sm:flex-none sm:px-3.5 sm:text-[15px] ${
    active ? "bg-accent-soft text-accent-hi" : "text-sub hover:text-ink"
  }`;
}

export const toolEmpty =
  "mt-6 rounded-[20px] border border-dashed border-edge2 bg-white/60 p-10 text-center text-[15px] leading-relaxed text-sub";
