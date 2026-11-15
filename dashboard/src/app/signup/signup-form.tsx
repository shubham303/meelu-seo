"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { UserPlus } from "lucide-react";
import { AuthShell, AuthSplit, GoogleButton, VerifyEmailForm, errorText } from "@/components/auth-screen";
import { Button, Field, Input } from "@/components/ui";
import {
  resendVerificationCode,
  signInWithGoogle,
  signUpWithPassword,
  verifyEmailCode,
} from "@/lib/auth";
import {
  googleCallbacks,
  googleErrorText,
  landingAfterSignIn,
  siteParam,
  withSite,
} from "@/lib/after-sign-in";

const linkClass = "text-accent hover:text-accent-hi transition-colors";

export function SignupForm({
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
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(googleErrorText(googleError));
  const [busy, setBusy] = useState(false);
  const [googleBusy, setGoogleBusy] = useState(false);
  const [verifying, setVerifying] = useState(false);

  async function handleGoogle() {
    setError(null);
    setGoogleBusy(true);
    const { callback, error: back } = googleCallbacks(site, "/signup");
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
      await signUpWithPassword(name, email, password);
      setVerifying(true);
    } catch (err) {
      setError(errorText(err, "Sign-up failed, so please try again."));
    } finally {
      setBusy(false);
    }
  }

  if (verifying) {
    return (
      <AuthShell
        title="Confirm your email"
        subtitle="One last step before you start."
        footer={
          <button type="button" className={linkClass} onClick={() => setVerifying(false)}>
            Use a different email
          </button>
        }
      >
        <VerifyEmailForm
          email={email}
          onVerify={async (code) => {
            const session = await verifyEmailCode(email, code);
            router.push(await landingAfterSignIn(session, site));
          }}
          onResend={() => resendVerificationCode(email)}
        />
      </AuthShell>
    );
  }

  return (
    <AuthSplit
      title="Create your Meelu account"
      subtitle={
        site ? `It is free to start, and next Meelu will look after ${site}.` : "It is free to start, and Meelu watches your site and suggests what to do next."
      }
      footer={
        <p>
          Already have an account?{" "}
          <Link href={withSite("/login", site)} className={linkClass}>
            Sign in
          </Link>
        </p>
      }
    >
      {google && <GoogleButton onClick={() => void handleGoogle()} busy={googleBusy} />}
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label="Name (optional)">
          <Input
            type="text"
            autoComplete="name"
            placeholder="Ada Lovelace"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </Field>
        <Field label="Work email">
          <Input
            type="email"
            autoComplete="email"
            placeholder="you@company.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </Field>
        <Field label="Password" hint="At least 8 characters.">
          <Input
            type="password"
            autoComplete="new-password"
            minLength={8}
            maxLength={128}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </Field>
        {error && <p className="text-sm text-bad">{error}</p>}
        <Button type="submit" disabled={busy} className="min-h-12 w-full rounded-xl text-[15px]">
          <UserPlus size={15} /> {busy ? "Creating account…" : "Create account"}
        </Button>
      </form>
      <p className="text-xs text-faint">By continuing you agree to the Terms and Privacy Policy.</p>
    </AuthSplit>
  );
}
