import type { Metadata } from "next";
import { site } from "@/lib/site";

type OpenGraph = NonNullable<Metadata["openGraph"]>;

export const shareImage = {
  url: "/opengraph-image",
  width: 1200,
  height: 630,
  alt: `${site.name} — ${site.tagline}`,
};

export function pageOpenGraph<T extends OpenGraph>(openGraph: T) {
  return { siteName: site.name, images: [shareImage], ...openGraph };
}
