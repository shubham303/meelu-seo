"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LogIn } from "lucide-react";
import { AuthShell, AuthSplit, GoogleButton, VerifyEmailForm, errorText } from "@/components/auth-screen";
import { Button, Field, Input } from "@/components/ui";
import {
  AuthFailure,
  resendVerificationCode,
  signInWithGoogle,
  signInWithPassword,
  verifyEmailCode,
  type MeeluSession,
} from "@/lib/auth";
import {
  googleCallbacks,
  googleErrorText,
  landingAfterSignIn,
  siteParam,
  withSite,
} from "@/lib/after-sign-in";

const linkClass = "text-accent hover:text-accent-hi transition-colors";

export function LoginForm({
  google,
  site: rawSite,
  googleError,
}: {
  google: boolean;
  site: string | null;
  googleError: string | null;
}) {
  const router = useRouter();
  const site = siteParam(rawSite);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(googleErrorText(googleError));
  const [busy, setBusy] = useState(false);
  const [googleBusy, setGoogleBusy] = useState(false);
  const [verifying, setVerifying] = useState(false);

  async function enter(session: MeeluSession) {
    router.push(await landingAfterSignIn(session, site));
  }

  async function handleGoogle() {
    setError(null);
    setGoogleBusy(true);
    const { callback, error: back } = googleCallbacks(site, "/login");
    try {
      await signInWithGoogle(callback, back);
    } catch (err) {
      setError(errorText(err, "We could not open Google sign-in, so please try again."));
      setGoogleBusy(false);
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await enter(await signInWithPassword(email, password));
    } catch (err) {
      if (err instanceof AuthFailure && err.code === "EMAIL_NOT_VERIFIED") {
        setVerifying(true);
      } else {
        setError(errorText(err, "Sign-in failed, so please try again."));
      }
      setBusy(false);
    }
  }

  if (verifying) {
    return (
      <AuthShell
        title="Confirm your email"
        subtitle="Your account is not confirmed yet."
        footer={
          <button type="button" className={linkClass} onClick={() => setVerifying(false)}>
            Back to sign in
          </button>
        }
      >
        <VerifyEmailForm
          email={email}
          onVerify={async (code) => enter(await verifyEmailCode(email, code))}
          onResend={() => resendVerificationCode(email)}
        />
      </AuthShell>
    );
  }

  return (
    <AuthSplit
      title="Sign in to Meelu"
      subtitle={site ? `Sign in to start looking after ${site}.` : "Your agents' latest work is waiting."}
      footer={
        <>
          <p>
            <Link href={withSite("/forgot-password", site)} className={linkClass}>
              Forgot password?
            </Link>
          </p>
          <p>
            New to Meelu?{" "}
            <Link href={withSite("/signup", site)} className={linkClass}>
              Create an account
            </Link>
          </p>
        </>
      }
    >
      {google && <GoogleButton onClick={() => void handleGoogle()} busy={googleBusy} />}
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label="Email">
          <Input
            type="email"
            autoComplete="email"
            placeholder="you@company.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </Field>
        <Field label="Password">
          <Input
            type="password"
            autoComplete="current-password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </Field>
        {error && <p className="text-sm text-bad">{error}</p>}
        <Button type="submit" disabled={busy} className="min-h-12 w-full rounded-xl text-[15px]">
          <LogIn size={15} /> {busy ? "Signing in…" : "Sign in"}
        </Button>
      </form>
      <p className="text-xs text-faint">By continuing you agree to the Terms and Privacy Policy.</p>
    </AuthSplit>
  );
}
