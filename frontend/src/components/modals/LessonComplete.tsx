"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Mascot } from "@/components/mascot/Mascot";
import { Button3D } from "@/components/ui/Button3D";
import type { ApiError, CompleteResult } from "@/lib/api";
import { afterLesson } from "@/lib/encourage";
import { duration } from "@/lib/format";
import { sfx } from "@/lib/sound";

function useCountUp(to: number, reduce: boolean) {
  const [v, setV] = useState(reduce ? to : 0);
  useEffect(() => {
    if (reduce) return setV(to);
    const t0 = performance.now(); let raf = 0;
    const tick = (t: number) => { const k = Math.min(1, (t - t0) / 900); setV(Math.round(to * k)); if (k < 1) raf = requestAnimationFrame(tick); };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [to, reduce]);
  return v;
}
const Stat = ({ label, value, color }: { label: string; value: string; color: string }) => (
  <div className="card flex-1 overflow-hidden !p-0 text-center" style={{ borderColor: color }}>
    <div className="px-2 py-1 text-xs font-black uppercase text-white" style={{ background: color }}>{label}</div>
    <div className="px-2 py-3 text-2xl font-black" style={{ color }}>{value}</div>
  </div>
);
const names = (xs: unknown[]) => xs.map((x) => { const o = x as { title?: string; name?: string }; return o?.title ?? o?.name ?? ""; }).filter(Boolean);

/** Full-screen summary, then follow-up screens in order: streak, daily goal, unlocks. */
export function LessonComplete({ result, error, onRetry, reduceMotion }: { result?: CompleteResult; error?: ApiError | null; onRetry: () => void; reduceMotion: boolean }) {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const xp = useCountUp(result?.xp.total ?? 0, reduceMotion);
  useEffect(() => { if (result && !result.already_completed) sfx.finish(); }, [result]);

  if (!result) {
    return (
      <main className="mx-auto flex min-h-dvh max-w-[480px] flex-col items-center justify-center gap-4 p-6 text-center">
        <Mascot size={120} />
        {error ? (<><p role="alert">{error.message}</p><Button3D onClick={onRetry}>Try again</Button3D></>) : <p>Saving your progress…</p>}
      </main>
    );
  }
  const unlocks = [...(result.skill.leveled_up ? [`Skill level ${result.skill.level} reached`] : []),
    ...(result.unlocked_skill_ids.length ? ["New skill unlocked"] : []), ...names(result.achievements), ...names((result.quests as { completed?: boolean }[]).filter((q) => q.completed))];
  const screens: { key: string; title: string; body: React.ReactNode }[] = [];
  if (result.streak.extended) screens.push({ key: "streak", title: `${result.streak.count} day streak!`, body: <p className="text-6xl" aria-hidden>🔥</p> });
  if (result.goal_hit) screens.push({ key: "goal", title: "Daily goal reached!", body: <p className="text-6xl" aria-hidden>🎯</p> });
  if (unlocks.length) screens.push({ key: "unlocks", title: "Nice work!", body: <ul className="grid gap-2 font-extrabold">{unlocks.map((u) => <li key={u} className="card">{u}</li>)}</ul> });
  const lg = result.league;
  if (lg && lg.rank_after !== lg.rank_before) {
    const up = lg.rank_after < lg.rank_before;
    screens.push({ key: "league", title: up ? `You moved up to #${lg.rank_after}!` : `You are now #${lg.rank_after}`,
      body: <p className="font-extrabold">{lg.tier} League · was #{lg.rank_before} · {lg.weekly_xp} XP this week{up ? " 🏆" : ""}</p> });
  }
  const next = () => (step < screens.length ? setStep(step + 1) : router.push("/learn"));
  const extra = step > 0 ? screens[step - 1] : null;
  const last = step === screens.length;

  return (
    <main className="relative mx-auto flex min-h-dvh max-w-[520px] flex-col items-center justify-center gap-5 overflow-hidden p-6 text-center">
      {!extra && !reduceMotion && Array.from({ length: 24 }, (_, i) => (
        <span key={i} aria-hidden className="confetti" style={{ left: `${(i * 37) % 100}%`, background: ["var(--green)", "var(--yellow)", "var(--blue)", "var(--red)", "var(--purple)"][i % 5],
          animationDelay: `${(i % 8) * 0.12}s`, animationDuration: `${2 + (i % 5) * 0.4}s` }} />
      ))}
      {extra ? (
        <>
          <h1 className="text-3xl font-black" style={{ color: "var(--orange)" }}>{extra.title}</h1>
          {extra.body}
        </>
      ) : (
        <>
          <Mascot size={140} mood={afterLesson(result).mood} className={reduceMotion ? "" : "pop"} />
          <h1 className="text-3xl font-black" style={{ color: "var(--yellow-shade)" }}>Lesson Complete!</h1>
          <p className="font-extrabold">{afterLesson(result).line}</p>
          <div className="flex w-full gap-3">
            <Stat label="Total XP" value={String(xp)} color="var(--yellow-shade)" />
            <Stat label="Accuracy" value={`${Math.round(result.accuracy * 100)}%`} color="var(--green-shade)" />
            <Stat label="Time" value={duration(Math.max(1, Math.round(result.duration_ms / 1000)))} color="var(--blue-shade)" />
          </div>
          <ul className="w-full text-left text-sm font-extrabold" aria-label="XP breakdown">
            {result.xp.lines.map((l) => <li key={l.label} className="flex justify-between border-b py-1" style={{ borderColor: "var(--border)" }}><span>{l.label}</span><span>+{l.xp}</span></li>)}
          </ul>
          {result.already_completed && <p style={{ color: "var(--muted)" }}>You already finished this one, so no new XP.</p>}
        </>
      )}
      <Button3D autoFocus key={step} className="w-full max-w-[320px]" onClick={next}>{last ? "Continue" : "Next"}</Button3D>
    </main>
  );
}
