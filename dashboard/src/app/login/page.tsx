import { googleSignInEnabled } from "@/lib/auth-server";
import { LoginForm } from "./login-form";

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const site = typeof params.site === "string" ? params.site : null;
  const failed = typeof params.error === "string" ? params.error : null;
  return <LoginForm google={googleSignInEnabled()} site={site} googleError={failed} />;
}
