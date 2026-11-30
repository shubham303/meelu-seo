import type { Metadata } from "next";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { AgencySignIn } from "@/components/agency-sign-in";
import { googleSignInEnabled } from "@/lib/auth-server";
import { sessionIsAdmin, sessionUser } from "@/lib/server-session";

export const metadata: Metadata = {
  alternates: { canonical: "https://meelu.tech/" },
};

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const token = (await cookies()).get("meelu_session")?.value;
  if (await sessionUser(token)) redirect((await sessionIsAdmin(token)) ? "/dashboard" : "/portal");
  const params = await searchParams;
  const failed = typeof params.error === "string" ? params.error : null;
  return <AgencySignIn google={googleSignInEnabled()} googleError={failed} />;
}
