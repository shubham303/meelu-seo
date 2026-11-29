import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionIsAdmin, sessionSiteCount, sessionUser } from "@/lib/server-session";
import { Sidebar } from "@/components/sidebar";
import { PlanProvider } from "@/features/plan/plan";
import { PaywallDialog, PlanGate } from "@/features/plan/paywall";
import { AgentTasksProvider } from "./agent-tasks";
import { MainFrame } from "./main-frame";

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  const token = (await cookies()).get("meelu_session")?.value;
  const user = await sessionUser(token);
  if (!user) redirect("/");
  if (!(await sessionIsAdmin(token))) redirect("/portal");
  if ((await sessionSiteCount(token)) === 0) redirect("/onboarding");

  return (
    <PlanProvider plan={user.plan} desks={user.desks} ai={user.ai}>
      <AgentTasksProvider>
        <div className="flex min-h-screen">
          <Sidebar />
          <div className="flex min-w-0 flex-1 flex-col">
            <MainFrame>
              <PlanGate>{children}</PlanGate>
            </MainFrame>
          </div>
        </div>
        <PaywallDialog />
      </AgentTasksProvider>
    </PlanProvider>
  );
}
