import type { AchievementDTO } from "@/lib/api";

const ICON: Record<string, string> = { streak: "🔥", xp: "⭐", perfect: "🎯" };

export function Achievements({ items }: { items: AchievementDTO[] }) {
  return (
    <ul className="grid gap-3 sm:grid-cols-2" aria-label="Achievements">
      {items.map((a) => {
        const pct = a.next_target ? Math.min(100, Math.round((a.progress / a.next_target) * 100)) : 100;
        return (
          <li key={a.code} className="card flex gap-3" style={{ opacity: a.tier ? 1 : 0.75 }}>
            <span aria-hidden className="text-4xl">{ICON[a.code] ?? "🏆"}</span>
            <div className="flex-1">
              <p className="font-black">{a.title} <span style={{ color: "var(--yellow-shade)" }}>{a.tier ? `Level ${a.tier}` : "Locked"}</span></p>
              <p className="text-sm" style={{ color: "var(--muted)" }}>{a.description}</p>
              <div className="mt-2" style={{ height: 10, borderRadius: 6, background: "var(--border)", overflow: "hidden" }}>
                <div style={{ width: `${pct}%`, height: "100%", background: "var(--yellow)" }} />
              </div>
              <p className="mt-1 text-xs font-extrabold" style={{ color: "var(--muted)" }}>
                {a.next_target ? `${a.progress} / ${a.next_target}` : `${a.progress} · max level`}
              </p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
