"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Achievements } from "@/components/gamification/Achievements";
import { api, type ApiError, type ProfileData } from "@/lib/api";

const Stat = ({ label, value }: { label: string; value: string | number }) => (
  <div className="card text-center"><p className="text-2xl font-black">{value}</p><p className="text-xs font-black uppercase" style={{ color: "var(--muted)" }}>{label}</p></div>
);

function Heatmap({ data }: { data: ProfileData["heatmap"] }) {
  const xp = new Map(data.map((d) => [d.date, d.xp]));
  const today = new Date();
  const days = Array.from({ length: 84 }, (_, i) => { const d = new Date(today); d.setDate(today.getDate() - (83 - i)); return d.toISOString().slice(0, 10); });
  const shade = (n: number) => (n === 0 ? "var(--border)" : n < 20 ? "#9BE15D" : n < 40 ? "var(--green)" : "var(--green-shade)");
  return (
    <div role="img" aria-label="XP over the last 12 weeks" className="grid grid-flow-col grid-rows-7 gap-1" style={{ width: "fit-content", maxWidth: "100%", overflowX: "auto" }}>
      {days.map((d) => <span key={d} title={`${d}: ${xp.get(d) ?? 0} XP`} style={{ width: 14, height: 14, borderRadius: 3, background: shade(xp.get(d) ?? 0) }} />)}
    </div>
  );
}

function WeekChart({ data }: { data: ProfileData["heatmap"] }) {
  const xp = new Map(data.map((d) => [d.date, d.xp]));
  const today = new Date();
  const days = Array.from({ length: 7 }, (_, i) => { const d = new Date(today); d.setDate(today.getDate() - (6 - i)); return { key: d.toISOString().slice(0, 10), label: d.toLocaleDateString(undefined, { weekday: "narrow" }) }; });
  const vals = days.map((d) => xp.get(d.key) ?? 0), max = Math.max(...vals, 1), total = vals.reduce((a, b) => a + b, 0);
  return (
    <figure className="card">
      <figcaption className="mb-2 font-extrabold" style={{ color: "var(--muted)" }}>{total} XP in the last 7 days</figcaption>
      <div role="img" aria-label={`XP per day, last 7 days: ${vals.join(", ")}`} className="flex h-28 items-end gap-2">
        {days.map((d, i) => (
          <div key={d.key} className="flex flex-1 flex-col items-center justify-end gap-1" style={{ height: "100%" }}>
            <span className="text-xs font-black">{vals[i] || ""}</span>
            <span style={{ width: "100%", height: `${Math.max(4, (vals[i] / max) * 72)}%`, borderRadius: 6, background: vals[i] ? "var(--green)" : "var(--border)" }} />
            <span className="text-xs font-bold" style={{ color: "var(--muted)" }}>{d.label}</span>
          </div>
        ))}
      </div>
    </figure>
  );
}

export default function Page() {
  const username = useParams<{ username: string }>().username;
  const q = useQuery<ProfileData, ApiError>({ queryKey: ["profile", username], queryFn: () => api.get<ProfileData>(`/profile/${encodeURIComponent(username)}`), retry: false });
  if (q.isError) {
    return (
      <div className="card mt-8 text-center" role="alert">
        <p className="mb-3">{q.error.code === "NOT_FOUND" ? "We can't find that learner." : q.error.message}</p>
        <Link href="/learn" className="btn3d">Back to path</Link>
      </div>
    );
  }
  if (!q.data) return <p className="card mt-8 text-center">Loading profile…</p>;
  const p = q.data, st = p.stats;
  return (
    <div className="mx-auto grid max-w-[640px] gap-5 py-4">
      <header className="flex items-center gap-4">
        <span aria-hidden className="grid h-20 w-20 place-items-center rounded-full text-4xl font-black text-white" style={{ background: "var(--blue)" }}>{p.display_name[0]}</span>
        <div><h1 className="text-3xl font-black">{p.display_name}</h1><p style={{ color: "var(--muted)" }}>@{p.username} · joined {new Date(p.joined).toLocaleDateString()}</p></div>
      </header>
      <nav aria-label="More" className="my-3 flex gap-4 font-bold"><a href="/shop">Shop</a><a href="/settings">Settings</a></nav>
      <section aria-label="Statistics" className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Stat label="Day streak" value={st.streak} />
        <Stat label="Total XP" value={st.total_xp} />
        <Stat label="League" value={st.league ?? "None"} />
        <Stat label="Longest streak" value={st.longest_streak} />
        <Stat label="Lessons" value={st.lessons} />
        <Stat label="Perfect lessons" value={st.perfect_lessons} />
      </section>
      <section><h2 className="mb-2 text-xl font-black">Activity</h2><WeekChart data={p.heatmap} /><div className="mt-3"><Heatmap data={p.heatmap} /></div></section>
      <section><h2 className="mb-2 text-xl font-black">Achievements</h2><Achievements items={p.achievements} /></section>
    </div>
  );
}
