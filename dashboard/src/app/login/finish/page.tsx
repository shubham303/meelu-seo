import { FinishSignIn } from "./finish-sign-in";

export default async function FinishSignInPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  return <FinishSignIn site={typeof params.site === "string" ? params.site : null} />;
}
