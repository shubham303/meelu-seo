import { site } from "@/lib/site";

export function GET() {
  return new Response(`User-agent: *\nAllow: /\n\nSitemap: ${site.docsUrl}/sitemap.xml\n`, {
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
