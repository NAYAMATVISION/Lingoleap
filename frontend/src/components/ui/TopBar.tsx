"use client";
import { useHeartTimer, useStats } from "@/hooks/useStats";
import { duration } from "@/lib/format";

function Stat({ label, color, icon, children }: { label: string; color: string; icon: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-1.5 font-extrabold" style={{ color }} title={label}>
      <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor" aria-hidden><path d={icon} /></svg>
      <span className="sr-only">{label}: </span>
      <span>{children}</span>
    </div>
  );
}

const FLAME = "M13 2c1 4 7 6 7 12a8 8 0 0 1-16 0c0-3 1.5-5 3-6 0 2 1 3 2 3 2-2 1-6 4-9Z";
const GEM = "M7 3h10l5 6-10 13L2 9Z";
const HEART = "M12 21S3 15 3 8.5C3 5.4 5.4 3 8.2 3c1.6 0 3 .8 3.8 2 .8-1.2 2.2-2 3.8-2C18.6 3 21 5.4 21 8.5 21 15 12 21 12 21Z";

export function TopBar() {
  const { data: s, error, refetch } = useStats();
  const left = useHeartTimer();
  // Grey flame until today's lesson is done.
  const lit = s?.streak.state === "safe";
  return (
    <div className="flex items-center justify-between gap-3 px-4" style={{ minHeight: 54 }}>
      <span role="img" aria-label="Course: Spanish" title="Spanish" className="h-5 w-7 rounded"
        style={{ background: "linear-gradient(#c60b1e 25%, #ffc400 25% 75%, #c60b1e 75%)" }} />
      {error && !s ? (
        <button className="text-sm font-extrabold underline" onClick={() => refetch()}>Stats unavailable. Retry</button>
      ) : (
        <>
          <Stat label="Day streak" color={lit ? "var(--orange)" : "var(--locked-shade)"} icon={FLAME}>{s?.streak.count ?? "–"}</Stat>
          <Stat label="Gems" color="var(--blue)" icon={GEM}>{s?.gems ?? "–"}</Stat>
          <Stat label="Hearts" color="var(--red)" icon={HEART}>
            {s?.hearts ?? "–"}
            {left != null && left > 0 && <small className="ml-1.5 text-xs" style={{ color: "var(--muted)" }}>{duration(left)}</small>}
          </Stat>
        </>
      )}
    </div>
  );
}

export function RailCards() {
  const { data: s } = useStats();
  return (
    <div className="rail-extra">
      {s && (
        <section className="card">
          <h2 className="text-lg font-extrabold">Daily goal</h2>
          <p className="my-2 text-sm">{s.xp_today} of {s.goal} XP today. {s.total_xp} XP in total.</p>
          <div className="h-4 overflow-hidden rounded-full" style={{ background: "var(--border)" }} role="progressbar"
            aria-label="Daily goal" aria-valuemin={0} aria-valuemax={s.goal} aria-valuenow={Math.min(s.xp_today, s.goal)}>
            <div className="h-full rounded-full" style={{ width: `${Math.min(100, (s.xp_today / s.goal) * 100)}%`, background: "var(--yellow)" }} />
          </div>
        </section>
      )}
      <section className="card">
        <h2 className="text-lg font-extrabold">Leagues and quests</h2>
        <p className="mt-2 text-sm"><a href="/leaderboards" className="font-bold">View your league</a></p>
        <p className="mt-1 text-sm"><a href="/quests" className="font-bold">Daily quests</a></p>
      </section>
    </div>
  );
}
