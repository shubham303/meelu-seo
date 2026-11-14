import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionIsAdmin, sessionSiteCount, sessionUserId } from "@/lib/server-session";
import { Sidebar } from "@/components/sidebar";
import { BillingBanner } from "@/components/billing-banner";
import { AgentTasksProvider } from "./agent-tasks";
import { MainFrame } from "./main-frame";

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  const token = (await cookies()).get("meelu_session")?.value;
  if (!(await sessionUserId(token))) redirect("/login");
  if ((await sessionSiteCount(token)) === 0 && !(await sessionIsAdmin(token))) redirect("/onboarding");

  return (
    <AgentTasksProvider>
      <div className="flex min-h-screen">
        <Sidebar />
        <div className="flex min-w-0 flex-1 flex-col">
          <BillingBanner />
          <MainFrame>{children}</MainFrame>
        </div>
      </div>
    </AgentTasksProvider>
  );
}
