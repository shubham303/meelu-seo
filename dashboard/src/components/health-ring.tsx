"use client";

const RADIUS = 52;
const FULL = Math.round(2 * Math.PI * RADIUS);

export function HealthRing({ score, size = 120 }: { score: number | null; size?: number }) {
  const value = score ?? 0;
  const offset = FULL - (FULL * value) / 100;
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 120 120"
        role="img"
        aria-label={score === null ? "Site health not checked yet" : `Site health ${score} out of 100`}
      >
        <circle cx="60" cy="60" r={RADIUS} fill="none" stroke="var(--color-accent-soft)" strokeWidth="12" />
        {score !== null && (
          <circle
            className="ring-fill"
            cx="60"
            cy="60"
            r={RADIUS}
            fill="none"
            stroke="var(--color-accent)"
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={FULL}
            strokeDashoffset={offset}
            transform="rotate(-90 60 60)"
            style={{ ["--ring-full" as string]: FULL }}
          />
        )}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-[32px] font-extrabold leading-none text-ink">{score ?? "—"}</span>
        <span className="mt-1 text-[11px] text-faint">of 100</span>
      </div>
    </div>
  );
}
