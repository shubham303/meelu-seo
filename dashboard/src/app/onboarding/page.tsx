import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionIsAdmin, sessionUser } from "@/lib/server-session";
import { PlanProvider } from "@/features/plan/plan";
import { Onboarding, type OnboardingStep } from "./onboarding";

const STEPS: OnboardingStep[] = ["site", "connect"];

export default async function OnboardingPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const site = typeof params.site === "string" ? params.site : null;
  const token = (await cookies()).get("meelu_session")?.value;
  const user = await sessionUser(token);
  if (!user) {
    redirect("/");
  }
  if (!(await sessionIsAdmin(token))) redirect("/portal");
  const step = STEPS.find((s) => s === params.step) ?? "site";
  return (
    <PlanProvider plan={user.plan} desks={user.desks} ai={user.ai}>
      <Onboarding step={step} site={site} />
    </PlanProvider>
  );
}
