import type { LeagueData } from "@/lib/api";
import { duration } from "@/lib/format";

const ZONE = { promotion: { icon: "▲", color: "var(--green-shade)", label: "Promotion zone" }, demotion: { icon: "▼", color: "var(--red-shade)", label: "Demotion zone" }, safe: null } as const;

function Avatar({ name, seed }: { name: string; seed: string }) {
  const hue = [...seed].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
  return <span aria-hidden className="grid h-10 w-10 shrink-0 place-items-center rounded-full font-black text-white" style={{ background: `hsl(${hue} 60% 50%)` }}>{name[0]}</span>;
}

export function LeagueTable({ data }: { data: LeagueData }) {
  const last = data.rows.length;
  return (
    <section aria-label="League table">
      <p className="mb-3 text-center font-extrabold" style={{ color: "var(--muted)" }}>
        Top {data.promote} move up · ends in {duration(data.seconds_left)}
      </p>
      <ol className="grid gap-1">
        {data.rows.map((r, i) => {
          const z = ZONE[r.zone];
          const dividerAfterPromo = r.rank === data.promote && r.zone === "promotion";
          const dividerBeforeDemo = i + 1 < last && data.rows[i + 1].zone === "demotion" && r.zone !== "demotion";
          return (
            <li key={r.user_id} aria-current={r.is_me ? "true" : undefined}>
              <div className="flex items-center gap-3 rounded-xl px-3 py-2" style={{ background: r.is_me ? "var(--ok-bg)" : "transparent" }}>
                <span className="w-6 text-center font-black" style={{ color: z?.color ?? "var(--muted)" }}>{r.rank}</span>
                <Avatar name={r.display_name} seed={r.avatar_seed} />
                <span className="flex-1 truncate font-extrabold">{r.display_name}{r.is_me && " (you)"}</span>
                {z && <span title={z.label} aria-label={z.label} style={{ color: z.color }}>{z.icon}</span>}
                <span className="font-black">{r.weekly_xp} XP</span>
              </div>
              {dividerAfterPromo && <p className="my-1 border-t-2 pt-1 text-center text-xs font-black uppercase" style={{ borderColor: "var(--green)", color: "var(--green-shade)" }}>▲ Promotion zone</p>}
              {dividerBeforeDemo && <p className="my-1 border-t-2 pt-1 text-center text-xs font-black uppercase" style={{ borderColor: "var(--red)", color: "var(--red-shade)" }}>▼ Demotion zone</p>}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
