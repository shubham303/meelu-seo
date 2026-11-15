"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { AuthShell, errorText } from "@/components/auth-screen";
import { finishGoogleSignIn } from "@/lib/auth";
import { landingAfterSignIn, siteParam, withSite } from "@/lib/after-sign-in";

export function FinishSignIn({ site: rawSite }: { site: string | null }) {
  const router = useRouter();
  const site = siteParam(rawSite);
  const [error, setError] = useState<string | null>(null);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void (async () => {
      try {
        const session = await finishGoogleSignIn();
        router.replace(await landingAfterSignIn(session, site));
      } catch (err) {
        setError(errorText(err, "Sign-in failed, so please try again."));
      }
    })();
  }, [router, site]);

  return (
    <AuthShell
      title={error ? "Sign in did not finish" : "Signing you in…"}
      footer={
        error ? (
          <Link href={withSite("/login", site)} className="text-accent hover:text-accent-hi">
            Back to sign in
          </Link>
        ) : undefined
      }
    >
      {error ? (
        <p className="text-center text-sm text-bad">{error}</p>
      ) : (
        <div className="flex justify-center py-4">
          <Loader2 className="animate-spin text-accent" size={22} />
        </div>
      )}
    </AuthShell>
  );
}
