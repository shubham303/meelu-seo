import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { LoginForm } from "@/app/login/login-form";
import { sessionIsAdmin, sessionUser } from "@/lib/server-session";

export default async function AdminSignInPage() {
  const token = (await cookies()).get("meelu_session")?.value;
  if (await sessionUser(token)) redirect((await sessionIsAdmin(token)) ? "/dashboard" : "/portal");
  return <LoginForm google={false} site={null} googleError={null} />;
}
