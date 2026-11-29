import { AgencySignIn } from "@/components/agency-sign-in";
import { googleSignInEnabled } from "@/lib/auth-server";
import { LoginForm } from "./login-form";

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const failed = typeof params.error === "string" ? params.error : null;
  if (params.email === "1") return <LoginForm google={false} site={null} googleError={failed} />;
  return <AgencySignIn google={googleSignInEnabled()} googleError={failed} />;
}
