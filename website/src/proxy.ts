import { NextResponse, type NextRequest } from "next/server";
import { gonePage } from "@/lib/gone-page";
import { site } from "@/lib/site";

const goneOnSite = new Set(["/contact", "/use-cases"]);
const goneSiteSection = "/use-cases/";

const goneOnDocs = new Set([
  "/analytics",
  "/analytics/asking-questions",
  "/analytics/limits",
  "/analytics/reading-the-results",
  "/concepts/notes",
  "/reports",
  "/seo",
  "/seo/asking-the-seo-desk",
  "/seo/cannibalization",
  "/seo/indexation",
  "/seo/keyword-clusters",
  "/seo/tracked-keywords",
  "/settings/your-profile",
  "/settings/your-prompts",
  "/site",
  "/site/asking-the-site-desk",
  "/site/page-detail",
  "/site/pages",
  "/site/structure",
  "/site/website-profile",
]);

const docsHost = new URL(site.docsUrl).hostname;

function isGone(host: string, path: string): boolean {
  if (host === docsHost) return goneOnDocs.has(path);
  return goneOnSite.has(path) || path.startsWith(goneSiteSection);
}

export function proxy(request: NextRequest) {
  const host = (request.headers.get("host") ?? request.nextUrl.host).split(":")[0];
  if (!isGone(host, request.nextUrl.pathname)) return NextResponse.next();
  return new NextResponse(request.method === "HEAD" ? null : gonePage(), {
    status: 410,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "X-Robots-Tag": "noindex",
      "Cache-Control": "public, max-age=3600",
    },
  });
}

export const config = {
  matcher: [
    "/contact",
    "/use-cases/:path*",
    "/analytics/:path*",
    "/concepts/notes",
    "/reports/:path*",
    "/seo/:path*",
    "/settings/your-profile",
    "/settings/your-prompts",
    "/site/:path*",
  ],
};
