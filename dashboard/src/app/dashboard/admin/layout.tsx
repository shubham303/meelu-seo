import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { sessionIsAdmin } from "@/lib/server-session";

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  const token = (await cookies()).get("meelu_session")?.value;
  if (!(await sessionIsAdmin(token))) redirect("/dashboard");
  return <>{children}</>;
}
