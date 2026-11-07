import { DocsLayout } from "fumadocs-ui/layouts/docs";
import { Logo } from "@/components/logo";
import { docsSource } from "@/lib/docs-source";
import { site } from "@/lib/site";

export default function DocsSectionLayout({ children }: { children: React.ReactNode }) {
  return (
    <DocsLayout
      tree={docsSource.getPageTree()}
      nav={{ title: <Logo size={20} />, url: "/" }}
      themeSwitch={{ enabled: false }}
      links={[
        { text: "Meelu", url: site.url },
        { text: "Pricing", url: `${site.url}/pricing` },
        { text: "Blog", url: `${site.url}/blog` },
        { text: "Sign in", url: `${site.appUrl}/login` },
      ]}
    >
      {children}
    </DocsLayout>
  );
}
