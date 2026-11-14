"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export function AuditForm({ inputId }: { inputId: string }) {
  const [url, setUrl] = useState("");
  const router = useRouter();

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        const target = url.trim();
        if (!target) return;
        router.push(`/tools/seo-audit?url=${encodeURIComponent(target)}`);
      }}
      className="flex max-w-[560px] flex-wrap gap-2 rounded-2xl border border-edge2 bg-white p-1.5 shadow-[0_12px_34px_rgba(79,70,229,0.12)] focus-within:border-[#6366f1] focus-within:shadow-[0_0_0_4px_#e0e7ff,0_12px_34px_rgba(79,70,229,0.12)]"
    >
      <label htmlFor={inputId} className="sr-only">
        Your website
      </label>
      <input
        id={inputId}
        type="text"
        inputMode="url"
        autoComplete="url"
        spellCheck={false}
        required
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        placeholder="yourcompany.com"
        className="min-h-[52px] min-w-0 flex-[1_1_220px] bg-transparent px-3.5 text-[17px] font-medium text-ink outline-none placeholder:text-faint"
      />
      <button
        type="submit"
        className="inline-flex min-h-[52px] flex-[1_1_auto] cursor-pointer items-center justify-center rounded-xl bg-accent px-[22px] text-base font-semibold text-white transition-colors hover:bg-accent-hi sm:flex-none"
      >
        Get a free SEO audit
      </button>
    </form>
  );
}
