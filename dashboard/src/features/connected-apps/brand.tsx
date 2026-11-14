import { cn } from "@/lib/utils";

const BRAND_ICON: Record<string, string> = {
  google_search_console: "googlesearchconsole",
  "search-console": "googlesearchconsole",
  google_analytics: "googleanalytics",
  analytics: "googleanalytics",
  google_business_profile: "googlemaps",
  anthropic: "claude",
  gmail: "gmail",
  mailchimp: "mailchimp",
  kit: "kit",
  resend: "resend",
  webflow: "webflow",
  contentful: "contentful",
  wordpress_com: "wordpress",
  hubspot: "hubspot",
  notion: "notion",
  googledocs: "googledocs",
  reddit: "reddit",
  github: "github",
  linear: "linear",
  jira: "jira",
  twitter: "x",
  linkedin: "linkedin",
};

export function BrandIcon({
  app,
  name,
  size = 44,
  className,
}: {
  app: string;
  name: string;
  size?: number;
  className?: string;
}) {
  const icon = BRAND_ICON[app];
  const inner = Math.round(size * 0.58);
  return (
    <div
      className={cn(
        "flex shrink-0 items-center justify-center rounded-xl border border-edge bg-panel font-display font-extrabold text-sub",
        className,
      )}
      style={{ width: size, height: size, fontSize: Math.round(size * 0.34) }}
      aria-hidden
    >
      {icon ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={`/brand/${icon}.svg`} alt="" width={inner} height={inner} />
      ) : (
        name.slice(0, 2)
      )}
    </div>
  );
}
