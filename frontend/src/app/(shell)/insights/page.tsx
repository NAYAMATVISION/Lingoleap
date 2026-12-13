"use client";
import { useQuery } from "@tanstack/react-query";
import { api, type ApiError, type InsightsData } from "@/lib/api";

const Card = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <section className="card"><h2 className="mb-3 text-lg font-black">{title}</h2>{children}</section>
);

function XpChart({ days, goal }: { days: InsightsData["xp_per_day"]; goal: number }) {
  const W = 560, H = 180, pad = 24, max = Math.max(goal, ...days.map((d) => d.xp), 10);
  const bw = (W - pad * 2) / days.length, y = (v: number) => H - pad - (v / max) * (H - pad * 2);
  const total = days.reduce((a, d) => a + d.xp, 0);
  return (
    <div style={{ overflowX: "auto" }}>
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ maxWidth: W }} role="img" aria-label={`XP per day for the last ${days.length} days, ${total} XP in total`}>
        <line x1={pad} x2={W - pad} y1={y(goal)} y2={y(goal)} stroke="var(--yellow-shade)" strokeDasharray="5 4" />
        <text x={W - pad} y={y(goal) - 4} textAnchor="end" fontSize="11" fontWeight="800" fill="var(--yellow-shade)">goal {goal}</text>
        {days.map((d, i) => {
          const h = H - pad - y(d.xp), x = pad + i * bw + 3;
          return (
            <g key={d.date}>
              <title>{`${d.date}: ${d.xp} XP`}</title>
              <rect x={x} y={y(d.xp)} width={bw - 6} height={Math.max(h, 0)} rx={4} fill={d.xp >= goal ? "var(--green)" : "var(--blue)"} />
              <text x={x + (bw - 6) / 2} y={H - 8} textAnchor="middle" fontSize="10" fill="var(--muted)">{new Date(`${d.date}T12:00:00`).toLocaleDateString(undefined, { weekday: "narrow" })}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function Page() {
  const q = useQuery<InsightsData, ApiError>({ queryKey: ["insights"], queryFn: () => api.get<InsightsData>("/insights"), staleTime: 15_000 });
  if (q.isError) return <p role="alert" className="card mt-8 text-center">{q.error.message} <button className="underline" onClick={() => q.refetch()}>Try again</button></p>;
  if (!q.data) return <p className="card mt-8 text-center" role="status">Loading insights…</p>;
  const d = q.data, f = d.forecast;
  const eta = f.days_to_next_thousand;
  return (
    <div className="mx-auto grid max-w-[640px] gap-4 py-4">
      <h1 className="text-3xl font-black">Insights</h1>
      <Card title="XP, last 14 days"><XpChart days={d.xp_per_day} goal={f.goal} /></Card>
      <Card title="Forecast">
        <p className="text-lg font-extrabold">{f.on_track ? "You are on track" : "Below your daily goal lately"}: {f.avg_daily_xp} XP a day against a goal of {f.goal}.</p>
        <p className="mt-1" style={{ color: "var(--muted)" }}>
          You hit your goal on {f.goal_days_last_7} of the last 7 days and would earn about {f.projected_week_xp} XP this week.
          {eta != null ? ` At this pace the next 1000 XP milestone is ${f.xp_to_next_thousand} XP (about ${eta} ${eta === 1 ? "day" : "days"}) away.` : " Finish a lesson to start a forecast."}
        </p>
      </Card>
      <Card title="Accuracy by skill">
        {d.skills.length === 0 ? <p>Finish a lesson to see your accuracy.</p> : (
          <ul className="grid gap-2">
            {d.skills.map((s) => (
              <li key={s.skill_id}>
                <div className="flex justify-between font-extrabold"><span>{s.title}</span><span>{Math.round(s.accuracy * 100)}%</span></div>
                <div className="h-3 overflow-hidden rounded-full" style={{ background: "var(--border)" }} role="progressbar" aria-label={`${s.title} accuracy`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(s.accuracy * 100)}>
                  <div className="h-full rounded-full" style={{ width: `${s.accuracy * 100}%`, background: s.accuracy >= 0.8 ? "var(--green)" : s.accuracy >= 0.6 ? "var(--yellow)" : "var(--red)" }} />
                </div>
                <p className="text-xs" style={{ color: "var(--muted)" }}>{s.answers} answers</p>
              </li>
            ))}
          </ul>
        )}
      </Card>
      <Card title="Words to practise">
        {d.weakest_words.length === 0 ? <p>No weak words yet. Keep going!</p> : (
          <ul className="grid gap-2">
            {d.weakest_words.map((w) => (
              <li key={w.lemma} className="flex items-center justify-between gap-3">
                <span><b>{w.lemma}</b> <span style={{ color: "var(--muted)" }}>· {w.translation}</span></span>
                <span className="text-sm font-extrabold" style={{ color: w.strength < 0.6 ? "var(--red)" : "var(--muted)" }}>{w.lapses > 0 ? `${w.lapses} slip${w.lapses === 1 ? "" : "s"} · ` : ""}{Math.round(w.strength * 100)}% fresh</span>
              </li>
            ))}
          </ul>
        )}
        <a href="/practice" className="mt-3 inline-block font-extrabold" style={{ color: "var(--blue)" }}>Open the practice hub</a>
      </Card>
    </div>
  );
}
