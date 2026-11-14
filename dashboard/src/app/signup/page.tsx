import { googleSignInEnabled } from "@/lib/auth-server";
import { SignupForm } from "./signup-form";

export default async function SignupPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const site = typeof params.site === "string" ? params.site : null;
  const failed = typeof params.error === "string" ? params.error : null;
  return <SignupForm google={googleSignInEnabled()} site={site} googleError={failed} />;
}
