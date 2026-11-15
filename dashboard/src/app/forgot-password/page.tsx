"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { KeyRound, Mail } from "lucide-react";
import {
  AuthShell,
  CodeInput,
  RESEND_COOLDOWN_SECONDS,
  ResendButton,
  errorText,
  useCooldown,
} from "@/components/auth-screen";
import { Button, Field, Input } from "@/components/ui";
import { requestPasswordReset, resetPasswordWithCode } from "@/lib/auth";
import { landingAfterSignIn, siteParam, withSite } from "@/lib/after-sign-in";

const linkClass = "text-accent hover:text-accent-hi transition-colors";

function ResetForm({ email, site }: { email: string; site: string | null }) {
  const router = useRouter();
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [resending, setResending] = useState(false);
  const [secondsLeft, restartCooldown] = useCooldown(RESEND_COOLDOWN_SECONDS);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusy(true);
    try {
      const session = await resetPasswordWithCode(email, code, password);
      router.push(await landingAfterSignIn(session, site));
    } catch (err) {
      setError(errorText(err, "We could not set the new password, so please try again."));
      setBusy(false);
    }
  }

  async function handleResend() {
    setError(null);
    setNotice(null);
    setResending(true);
    try {
      await requestPasswordReset(email);
      setCode("");
      setNotice("A new code is on its way.");
      restartCooldown();
    } catch (err) {
      setError(errorText(err, "We could not send a new code, so please try again."));
    } finally {
      setResending(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <p className="text-sm text-sub text-center">
        We sent a 6-digit code to <span className="text-ink">{email}</span> if it has an account, and the
        code expires in 10 minutes.
      </p>
      <Field label="Code">
        <CodeInput value={code} onChange={setCode} />
      </Field>
      <Field label="New password" hint="At least 8 characters.">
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
      {notice && <p className="text-sm text-good">{notice}</p>}
      <Button type="submit" disabled={busy || code.length !== 6} className="w-full">
        <KeyRound size={15} /> {busy ? "Saving…" : "Set new password"}
      </Button>
      <div className="flex justify-center">
        <ResendButton secondsLeft={secondsLeft} busy={resending} onResend={handleResend} />
      </div>
    </form>
  );
}

function ForgotPassword() {
  const site = siteParam(useSearchParams().get("site"));
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await requestPasswordReset(email);
      setSent(true);
    } catch (err) {
      setError(errorText(err, "We could not send the reset code, so please try again."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell
      title="Reset your password"
      subtitle={sent ? undefined : "We will email you a code to set a new password."}
      footer={
        <p>
          <Link href={withSite("/login", site)} className={linkClass}>
            Back to sign in
          </Link>
        </p>
      }
    >
      {sent ? (
        <div className="mt-6">
          <ResetForm email={email} site={site} />
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <Field label="Email">
            <Input
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </Field>
          {error && <p className="text-sm text-bad">{error}</p>}
          <Button type="submit" disabled={busy} className="w-full">
            <Mail size={15} /> {busy ? "Sending…" : "Send reset code"}
          </Button>
        </form>
      )}
    </AuthShell>
  );
}

export default function ForgotPasswordPage() {
  return (
    <Suspense>
      <ForgotPassword />
    </Suspense>
  );
}
