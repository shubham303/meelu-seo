import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionUserId } from "@/lib/server-session";
import { Onboarding, type OnboardingStep } from "./onboarding";

const STEPS: OnboardingStep[] = ["site", "connect", "first"];

export default async function OnboardingPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const site = typeof params.site === "string" ? params.site : null;
  const token = (await cookies()).get("meelu_session")?.value;
  if (!(await sessionUserId(token))) {
    redirect(site ? `/login?site=${encodeURIComponent(site)}` : "/login");
  }
  const step = STEPS.find((s) => s === params.step) ?? "site";
  return <Onboarding step={step} site={site} />;
}
