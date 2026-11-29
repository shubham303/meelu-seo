import type { Metadata } from "next";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionUser } from "@/lib/server-session";
import { PortalShell } from "./portal-shell";

export const metadata: Metadata = { title: "Your SEO portal" };

export default async function PortalLayout({ children }: { children: React.ReactNode }) {
  const token = (await cookies()).get("meelu_session")?.value;
  if (!(await sessionUser(token))) redirect("/");
  return <PortalShell>{children}</PortalShell>;
}
