import Link from "next/link";
import { Logo } from "@/components/logo";
import { site } from "@/lib/site";

const links = [
  { href: "/#agents", label: "Agents", short: null },
  { href: "/#how", label: "How it works", short: null, wideOnly: true },
  { href: "/#integrations", label: "Integrations", short: null, wideOnly: true },
  { href: "/tools/seo-audit", label: "Free SEO audit", short: "Audit" },
  { href: "/pricing", label: "Pricing", short: "Pricing" },
  { href: site.docsUrl, label: "Docs", short: null },
  { href: "/blog", label: "Blog", short: null, wideOnly: true },
] as const;

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b border-panel2 bg-white/90 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-2 px-4 sm:px-6">
        <Link href="/" aria-label="Meelu home">
          <Logo size={24} />
        </Link>
        <nav className="flex min-w-0 items-center gap-0.5 sm:gap-4">
          {links.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className={`whitespace-nowrap rounded-lg px-1.5 py-2 text-[13px] text-sub transition-colors hover:bg-panel2 hover:text-ink sm:px-3 sm:text-sm ${link.short ? "" : "wideOnly" in link ? "hidden lg:inline-block" : "hidden sm:inline-block"}`}
            >
              {link.short && <span className="sm:hidden">{link.short}</span>}
              <span className="hidden sm:inline">{link.label}</span>
            </Link>
          ))}
          <a
            href={`${site.appUrl}/login`}
            className="hidden whitespace-nowrap rounded-lg px-1.5 py-2 text-[13px] text-sub transition-colors hover:bg-panel2 hover:text-ink sm:inline-block sm:px-3 sm:text-sm"
          >
            Sign in
          </a>
          <a
            href={`${site.appUrl}/signup`}
            className="ml-1 whitespace-nowrap rounded-xl bg-accent px-3 py-2 text-[13px] font-medium text-white transition-colors hover:bg-accent-hi sm:px-3.5 sm:text-sm"
          >
            Start free
          </a>
        </nav>
      </div>
    </header>
  );
}
