import type { MetadataRoute } from "next";
import { docsSource } from "@/lib/docs-source";
import { site } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return docsSource.getPages().map((page) => ({
    url: page.url === "/" ? site.docsUrl : `${site.docsUrl}${page.url}`,
    priority: page.url === "/" ? 0.8 : 0.6,
  }));
}
