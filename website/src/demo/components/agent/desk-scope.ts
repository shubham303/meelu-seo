import { WEBSITE_DESKS } from "@demo/components/desks";

export function deskHref(deskId: string): string {
  return WEBSITE_DESKS.find((d) => d.id === deskId)?.href ?? "/demo/dashboard";
}

export function linkHref(link: { desk: string; id?: string | null }): string {
  const base = deskHref(link.desk);
  return link.id ? `${base}?focus=${encodeURIComponent(link.id)}` : base;
}
