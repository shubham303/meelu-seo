"use client";

import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { MailCheck, RotateCw } from "lucide-react";
import { Logo } from "@/components/logo";
import { Reveal } from "@/components/animate";
import { Button, Card, Field, Input } from "@/components/ui";

export const RESEND_COOLDOWN_SECONDS = 60;

export function AuthShell({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <main className="min-h-screen bg-bg flex flex-col items-center justify-center px-4 py-10">
      <Reveal className="w-full max-w-sm">
        <Card className="p-8">
          <div className="flex justify-center mb-6">
            <Logo size={26} />
          </div>
          <h1 className="font-display text-xl text-ink text-center">{title}</h1>
          {subtitle && <p className="text-sm text-sub text-center mt-1.5 mb-6">{subtitle}</p>}
          {children}
          {footer && <div className="text-sm text-sub text-center mt-6 space-y-2">{footer}</div>}
        </Card>
      </Reveal>
    </main>
  );
}

export function errorText(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

export function useCooldown(initial: number): [number, () => void] {
  const [left, setLeft] = useState(initial);
  useEffect(() => {
    if (left <= 0) return;
    const timer = setTimeout(() => setLeft((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [left]);
  return [left, () => setLeft(RESEND_COOLDOWN_SECONDS)];
}

export function CodeInput({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <Input
      inputMode="numeric"
      autoComplete="one-time-code"
      pattern="[0-9]{6}"
      maxLength={6}
      placeholder="123456"
      className="text-center tracking-[0.4em] font-mono"
      value={value}
      onChange={(e) => onChange(e.target.value.replace(/\D/g, "").slice(0, 6))}
      required
    />
  );
}

export function ResendButton({
  secondsLeft,
  busy,
  onResend,
}: {
  secondsLeft: number;
  busy: boolean;
  onResend: () => void;
}) {
  return (
    <Button type="button" variant="ghost" size="sm" disabled={busy || secondsLeft > 0} onClick={onResend}>
      <RotateCw size={13} /> {secondsLeft > 0 ? `Send a new code in ${secondsLeft}s` : "Send a new code"}
    </Button>
  );
}

export function VerifyEmailForm({
  email,
  onVerify,
  onResend,
}: {
  email: string;
  onVerify: (code: string) => Promise<void>;
  onResend: () => Promise<void>;
}) {
  const [code, setCode] = useState("");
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
      await onVerify(code);
    } catch (err) {
      setError(errorText(err, "Could not check the code. Please try again."));
      setBusy(false);
    }
  }

  async function handleResend() {
    setError(null);
    setNotice(null);
    setResending(true);
    try {
      await onResend();
      setCode("");
      setNotice("A new code is on its way.");
      restartCooldown();
    } catch (err) {
      setError(errorText(err, "Could not send a new code. Please try again."));
    } finally {
      setResending(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <p className="text-sm text-sub text-center">
        We sent a 6-digit code to <span className="text-ink">{email}</span>. It expires in 10 minutes.
      </p>
      <Field label="Code">
        <CodeInput value={code} onChange={setCode} />
      </Field>
      {error && <p className="text-sm text-bad">{error}</p>}
      {notice && <p className="text-sm text-good">{notice}</p>}
      <Button type="submit" disabled={busy || code.length !== 6} className="w-full">
        <MailCheck size={15} /> {busy ? "Checking…" : "Confirm email"}
      </Button>
      <div className="flex justify-center">
        <ResendButton secondsLeft={secondsLeft} busy={resending} onResend={handleResend} />
      </div>
    </form>
  );
}

const AUTH_TICKS = [
  { color: "#34d399", text: "Site health found pages that Google cannot see", pulse: false },
  { color: "#fbbf24", text: "Search: a search you almost rank on page one for", pulse: false },
  { color: "#a5b4fc", text: "Backlinks: looking for sites that could link to you…", pulse: true },
];

export function AuthSplit({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <main className="flex min-h-screen flex-wrap bg-panel">
      <section className="flex flex-[1_1_480px] flex-col gap-8 bg-[#13112e] p-8 text-white sm:p-12">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-[9px] bg-[#6366f1] font-display text-[17px] font-extrabold">
            m
          </div>
          <span className="font-display text-[22px] font-extrabold">meelu</span>
        </div>
        <div className="mt-auto">
          <h2 className="mb-3.5 max-w-[460px] font-display text-[32px] font-bold leading-tight sm:text-[38px]">
            Your website&apos;s growth team.
          </h2>
          <p className="mb-7 max-w-[440px] text-base text-[#c7d2fe]">
            Meelu&apos;s agents check your site, your Google data and your competitors every few days, and
            tell you what to do next. You decide.
          </p>
          <div className="flex max-w-[440px] flex-col gap-2.5">
            {AUTH_TICKS.map((t) => (
              <div
                key={t.text}
                className="flex items-center gap-3 rounded-[14px] border border-white/10 bg-white/5 px-3.5 py-3 text-[#e0e7ff]"
              >
                <span
                  className={`h-2 w-2 shrink-0 rounded-full ${t.pulse ? "animate-pulse" : ""}`}
                  style={{ background: t.color }}
                />
                {t.text}
              </div>
            ))}
          </div>
        </div>
      </section>
      <section className="flex flex-[1_1_420px] items-center justify-center px-6 py-12">
        <Reveal className="flex w-full max-w-[380px] flex-col gap-4">
          <h1 className="font-display text-[30px] font-bold text-ink">{title}</h1>
          {subtitle && <p className="-mt-2 mb-2 text-sub">{subtitle}</p>}
          {children}
          {footer && <div className="mt-2 space-y-2 text-sm text-sub">{footer}</div>}
        </Reveal>
      </section>
    </main>
  );
}

function GoogleMark() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true">
      <path fill="#4285F4" d="M22.6 12.2c0-.8-.1-1.5-.2-2.2H12v4.2h5.9a5 5 0 0 1-2.2 3.3v2.7h3.6c2.1-1.9 3.3-4.8 3.3-8z" />
      <path fill="#34A853" d="M12 23c3 0 5.5-1 7.3-2.7l-3.6-2.7c-1 .7-2.2 1.1-3.7 1.1-2.9 0-5.3-1.9-6.2-4.5H2.1v2.8A11 11 0 0 0 12 23z" />
      <path fill="#FBBC05" d="M5.8 14.2a6.6 6.6 0 0 1 0-4.3V7.1H2.1a11 11 0 0 0 0 9.9z" />
      <path fill="#EA4335" d="M12 5.4c1.6 0 3.1.6 4.2 1.7l3.2-3.2A11 11 0 0 0 2.1 7.1l3.7 2.8C6.7 7.3 9.1 5.4 12 5.4z" />
    </svg>
  );
}

export function GoogleButton({ onClick, busy }: { onClick: () => void; busy: boolean }) {
  return (
    <>
      <button
        type="button"
        onClick={onClick}
        disabled={busy}
        className="inline-flex min-h-12 w-full cursor-pointer items-center justify-center gap-2.5 rounded-xl border border-edge2 bg-panel px-4 text-[15px] font-semibold text-ink transition-colors hover:bg-bg disabled:opacity-60"
      >
        <GoogleMark />
        {busy ? "Opening Google…" : "Continue with Google"}
      </button>
      <div className="flex items-center gap-3 text-[13px] text-faint">
        <span className="h-px flex-1 bg-edge" />
        or
        <span className="h-px flex-1 bg-edge" />
      </div>
    </>
  );
}
