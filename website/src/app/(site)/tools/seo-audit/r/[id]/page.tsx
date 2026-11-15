import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { AuditResults } from "@/components/seo-audit/results";
import { formatDate } from "@/lib/blog";
import { loadSharedAudit, shareUrlPath } from "@/lib/seo-audit/share";

export const dynamic = "force-dynamic";

export async function generateMetadata({
  params,
}: PageProps<"/tools/seo-audit/r/[id]">): Promise<Metadata> {
  const { id } = await params;
  const shared = await loadSharedAudit(id);
  if (!shared) return { robots: { index: false, follow: false } };
  const host = new URL(shared.result.origin).hostname;
  return {
    title: `SEO audit of ${host}`,
    description: `Health score ${shared.result.summary.score}, ${shared.result.findings.length} issues found across ${shared.result.summary.pagesCrawled} pages of ${host}.`,
    robots: { index: false, follow: false },
  };
}

export default async function SharedAudit({ params }: PageProps<"/tools/seo-audit/r/[id]">) {
  const { id } = await params;
  const shared = await loadSharedAudit(id);
  if (!shared) notFound();

  const host = new URL(shared.result.origin).hostname;

  return (
    <div className="bg-bg">
      <div className="mx-auto w-full max-w-[1200px] px-4 pb-20 pt-10 sm:px-6 sm:pt-14">
        <nav aria-label="Breadcrumb" className="text-sm text-faint">
          <Link href="/tools" className="transition-colors hover:text-accent">
            Free tools
          </Link>
          <span className="px-1.5">/</span>
          <Link href="/tools/seo-audit" className="transition-colors hover:text-accent">
            Free SEO audit
          </Link>
        </nav>
        <p className="mt-6 text-[13px] font-bold uppercase tracking-[.08em] text-accent">Free audit for</p>
        <h1 className="mt-2.5 font-display text-[40px] font-extrabold leading-[1.04] tracking-[-0.025em] text-ink text-balance break-words sm:text-[52px]">
          {host}
        </h1>
        <p className="mt-4 max-w-[760px] text-lg leading-relaxed text-sub">
          Run on {formatDate(shared.savedAt.slice(0, 10))}. Meelu read the pages the way Google does and listed
          every problem it found, worst first, with a note on how to fix each one.
        </p>

        <AuditResults result={shared.result} shareUrl={shareUrlPath(id)} />
      </div>
    </div>
  );
}
