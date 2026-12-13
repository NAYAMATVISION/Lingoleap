import { Button3D } from "@/components/ui/Button3D";
import type { QuestDTO } from "@/lib/api";

export function QuestCard({ q, onClaim, busy }: { q: QuestDTO; onClaim: (q: QuestDTO) => void; busy: boolean }) {
  const pct = Math.min(100, Math.round((q.progress / q.target) * 100));
  return (
    <li className="card flex items-center gap-4">
      <div className="flex-1">
        <p className="font-black">{q.title}</p>
        <div className="meter mt-2" role="progressbar" aria-valuemin={0} aria-valuemax={q.target} aria-valuenow={q.progress} aria-label={q.title}
          style={{ height: 14, borderRadius: 8, background: "var(--border)", overflow: "hidden" }}>
          <div style={{ width: `${pct}%`, height: "100%", background: q.completed ? "var(--green)" : "var(--yellow)" }} />
        </div>
        <p className="mt-1 text-sm font-extrabold" style={{ color: "var(--muted)" }}>{q.progress} / {q.target}</p>
      </div>
      {q.claimed ? <span className="font-black" style={{ color: "var(--green-shade)" }}>✓ Claimed</span>
        : q.completed ? <Button3D disabled={busy} onClick={() => onClaim(q)}>Claim 💎 {q.reward_gems}</Button3D>
        : <span className="font-black" style={{ color: "var(--muted)" }}>💎 {q.reward_gems}</span>}
    </li>
  );
}
