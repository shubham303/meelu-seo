const marks = {
  regular: {
    viewBox: "5 11 38 26",
    ratio: 38 / 26,
    disk: { cx: 30, r: 13 },
    ring: { cx: 18, r: 11, width: 4 },
  },
  small: {
    viewBox: "3.25 9.5 41.25 29",
    ratio: 41.25 / 29,
    disk: { cx: 30, r: 14.5 },
    ring: { cx: 17, r: 11, width: 5.5 },
  },
} as const;

export function Logo({ size = 22, withWordmark = true }: { size?: number; withWordmark?: boolean }) {
  const mark = size < 32 ? marks.small : marks.regular;
  return (
    <span className="inline-flex items-center gap-2">
      <svg
        width={Math.round(size * mark.ratio)}
        height={size}
        viewBox={mark.viewBox}
        fill="none"
        aria-hidden
      >
        <circle cx={mark.disk.cx} cy="24" r={mark.disk.r} fill="var(--color-accent)" />
        <circle
          cx={mark.ring.cx}
          cy="24"
          r={mark.ring.r}
          fill="none"
          stroke="var(--color-ink)"
          strokeWidth={mark.ring.width}
        />
      </svg>
      {withWordmark && <span className="font-display text-lg text-ink tracking-tight">Meelu</span>}
    </span>
  );
}
