export function ProgressRing({ fraction, size, stroke }: { fraction: number; size: number; stroke: number }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const circle = { cx: size / 2, cy: size / 2, r, fill: "none", strokeWidth: stroke };
  return (
    <svg width={size} height={size} className="absolute inset-0 -rotate-90" aria-hidden>
      <circle {...circle} stroke="var(--border)" />
      {/* a round cap would leave a dot at zero */}
      {fraction > 0 && (
        <circle {...circle} stroke="var(--yellow)" strokeLinecap="round" strokeDasharray={c}
          strokeDashoffset={c * (1 - fraction)} style={{ transition: "stroke-dashoffset .8s ease-out" }} />
      )}
    </svg>
  );
}
