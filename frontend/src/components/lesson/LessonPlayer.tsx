"use client";
import { useEffect, useReducer, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Mascot } from "@/components/mascot/Mascot";
import { CANT_ANSWER, needsSkip, REGISTRY } from "@/components/exercises/registry";
import { ExplainButton } from "@/components/lesson/ExplainButton";
import { useToast } from "@/components/gamification/Toasts";
import { LessonComplete } from "@/components/modals/LessonComplete";
import { OutOfHearts } from "@/components/modals/OutOfHearts";
import { QuitConfirm } from "@/components/modals/QuitConfirm";
import { Button3D } from "@/components/ui/Button3D";
import { api, type AnswerResult, type ApiError, type CompleteResult, type StartResult } from "@/lib/api";
import { useHotkeys } from "@/lib/hotkeys";
import { configure, haptic, sfx } from "@/lib/sound";
import { invalidateAfterLesson, useMe } from "@/hooks/useStats";
import { initState, reducer } from "@/stores/lessonReducer";
import { FeedbackBar } from "./FeedbackBar";
import { Header } from "./Header";
import { TimedChallenge } from "./TimedChallenge";

function Screen({ mood, title, children }: { mood: "happy" | "sad"; title: string; children?: React.ReactNode }) {
  return (
    <main className="mx-auto flex min-h-dvh max-w-[480px] flex-col items-center justify-center gap-4 p-6 text-center">
      <Mascot size={120} mood={mood} />
      <h1 className="text-2xl font-black">{title}</h1>
      {children}
    </main>
  );
}
const BackToPath = ({ label = "Back to path" }: { label?: string }) => <Link href="/learn" className="btn3d mt-2 w-full max-w-[280px]">{label}</Link>;

/** Starts or resumes the attempt, then hands the server's queue to <Session>. */
export function LessonPlayer({ lessonId, practice = false, timed, practiceType = "hearts" }: { lessonId?: number; practice?: boolean; timed?: number; practiceType?: "hearts" | "review" | "mistakes" }) {
  const q = useQuery<StartResult, ApiError>({
    queryKey: ["lesson-start", practice ? `practice-${practiceType}` : lessonId],
    queryFn: () => api.post<StartResult>(practice ? "/practice/start" : `/lessons/${lessonId}/start`, practice ? { type: practiceType } : undefined),
    retry: false, staleTime: Infinity, gcTime: 0, refetchOnWindowFocus: false, refetchOnReconnect: false,
  });
  if (q.data) return <Session key={q.dataUpdatedAt} data={q.data} timed={timed} resync={() => q.refetch()} />;
  const e = q.error;
  if (!e) return <Screen mood="happy" title="Getting your lesson ready…" />;
  if (e.code === "OUT_OF_HEARTS") return <OutOfHearts wait={Number(e.details?.seconds_to_next) || null} onRefilled={() => q.refetch()} />;
  if (e.code === "SKILL_LOCKED" || e.code === "NOT_FOUND") {
    return (
      <Screen mood="sad" title={e.code === "NOT_FOUND" ? "We can't find that lesson" : "This lesson is locked"}>
        <p>{e.code === "NOT_FOUND" ? "It may have been removed." : "Finish the skills before it on the path to unlock it."}</p>
        <BackToPath />
      </Screen>
    );
  }
  return (
    <Screen mood="sad" title="Something went wrong">
      <p>{e.message}</p>
      <Button3D onClick={() => q.refetch()} disabled={q.isFetching}>Try again</Button3D>
      <BackToPath label="Back to path" />
    </Screen>
  );
}

function Session({ data, resync, timed }: { data: StartResult; resync: () => void; timed?: number }) {
  const router = useRouter();
  const qc = useQueryClient();
  const toast = useToast();
  const [s, dispatch] = useReducer(reducer, data, (d) => initState(d, Date.now()));
  const ex = s.exercises[s.queue[0]];
  const settings = useMe().data?.settings;
  const reduce = !!settings?.reduce_motion;        // <html data-reduce-motion> is set app-wide by ThemeApplier
  const [timesUp, setTimesUp] = useState(false);
  const [quit, setQuit] = useState<{ busy: boolean; error: string | null } | null>(null);
  useEffect(() => { configure(settings); }, [settings]);

  // Side effect 1: grade the answer on the server.
  useEffect(() => {
    if (s.phase !== "checking") return;
    let live = true;
    api.post<AnswerResult>(`/attempts/${data.attempt_id}/answer`, { exercise_id: s.queue[0], answer: s.answer, time_ms: s.timeMs })
      .then((r) => {
        if (!live) return;
        dispatch({ t: "graded", result: r });
        if (r.correct) sfx.correct(); else { sfx.wrong(); haptic(40); }
        if (r.hearts < s.hearts) qc.invalidateQueries({ queryKey: ["stats"] });   // the top bar shows hearts
      })
      .catch((e: ApiError) => {
        if (!live) return;
        if (e.code === "OUT_OF_ORDER") return resync();                            // the server moved on: reload its queue
        dispatch({ t: "failed", message: e.message });
      });
    return () => { live = false; };
  }, [s.phase]);

  // Side effect 2: finish the attempt once the queue is empty.
  const complete = useMutation<CompleteResult, ApiError>({
    mutationFn: () => api.post<CompleteResult>(`/attempts/${data.attempt_id}/complete`),
    onSuccess: (r) => {
      invalidateAfterLesson(qc);
      const title = (x: unknown) => { const o = x as { title?: string; name?: string }; return o?.title ?? o?.name ?? ""; };
      if (r.streak.extended) toast(`🔥 ${r.streak.count} day streak!`);
      if (r.goal_hit) toast("🎯 Daily goal reached!");
      r.achievements.map(title).filter(Boolean).forEach((t) => toast(`🏅 Achievement: ${t}`));
      (r.quests as { completed?: boolean; title?: string }[]).filter((q) => q.completed).forEach((q) => toast(`✅ Quest complete${q.title ? `: ${q.title}` : ""}`));
    },
  });
  useEffect(() => { if (s.phase === "summary") complete.mutate(); }, [s.phase]);

  const live = (s.phase === "answering" || s.phase === "feedback") && !timesUp;
  const timeIsUp = () => {                                    // timed round over: close the attempt (practice is free, so nothing is lost)
    setTimesUp(true);
    api.post(`/attempts/${data.attempt_id}/abandon`).catch(() => undefined).finally(() => invalidateAfterLesson(qc));
  };
  const skip = needsSkip(ex, settings?.speaking_on ?? true);
  const pick = (n: number) => {                               // number keys pick Choice and fill_blank cards
    const c = ex?.payload.choices?.[n];
    if (c && s.phase === "answering" && (ex.type === "choice" || ex.type === "fill_blank")) { sfx.tap(); dispatch({ t: "input", value: c.id }); }
  };
  useHotkeys({
    Enter: () => dispatch(s.phase === "feedback" ? { t: "next", now: Date.now() } : { t: "check", now: Date.now() }),
    "1": () => pick(0), "2": () => pick(1), "3": () => pick(2), "4": () => pick(3),
  }, live && !quit);

  async function endSession() {                               // decision: quitting abandons the attempt (hearts kept, no XP)
    setQuit({ busy: true, error: null });
    try { await api.post(`/attempts/${data.attempt_id}/abandon`); invalidateAfterLesson(qc); router.push("/learn"); }
    catch (e) { setQuit({ busy: false, error: (e as ApiError).message }); }
  }

  if (timesUp && s.phase !== "summary") {
    return (
      <Screen mood="sad" title="Time's up!">
        <p>You got through {Math.round(s.progress * 100)}% of the round. Mistakes were free, so try again.</p>
        <Button3D className="w-full max-w-[280px]" onClick={() => window.location.reload()}>Try again</Button3D>
        <Link href="/practice" className="p-2 font-black uppercase tracking-wide" style={{ color: "var(--blue)" }}>Back to practice</Link>
      </Screen>
    );
  }
  if (s.phase === "outOfHearts") return <OutOfHearts wait={s.result?.seconds_to_next_heart ?? null} onRefilled={resync} />;
  if (s.phase === "summary") return <LessonComplete result={complete.data} error={complete.error} onRetry={() => complete.mutate()} reduceMotion={reduce} />;

  const Comp = ex && REGISTRY[ex.type];
  const busy = s.phase === "checking";
  const doSkip = () => { dispatch({ t: "input", value: CANT_ANSWER }); dispatch({ t: "check", now: Date.now() }); };
  return (
    <div className="flex min-h-dvh flex-col">
      <Header progress={s.progress} hearts={s.hearts} combo={s.combo}
        onQuit={() => setQuit({ busy: false, error: null })} />
      {timed && <TimedChallenge seconds={timed} onExpire={timeIsUp} />}
      {quit && <QuitConfirm busy={quit.busy} error={quit.error} onKeep={() => !quit.busy && setQuit(null)} onEnd={endSession} />}
      <main className="mx-auto w-full max-w-[640px] flex-1 px-4 pb-48 pt-4">
        {!ex ? (
          <p className="card">This exercise could not be loaded. <button className="underline" onClick={resync}>Reload</button></p>
        ) : Comp ? (
          <Comp key={`${ex.id}-${s.step}`} exercise={ex} value={s.answer} onChange={(v: unknown) => dispatch({ t: "input", value: v })}
            disabled={s.phase !== "answering"} result={s.phase === "feedback" ? s.result : null} />
        ) : null}
      </main>
      <FeedbackBar explain={s.phase === "feedback" && s.result && !s.result.correct
          ? <ExplainButton key={s.step} exercise={data.exercises.find((e) => e.id === s.queue[0])} answer={s.answer} /> : null}
        phase={s.phase} result={s.result} canCheck={s.phase === "answering" && s.answer != null} busy={busy} error={s.error}
        skip={skip}
        onCheck={() => dispatch({ t: "check", now: Date.now() })} onNext={() => dispatch({ t: "next", now: Date.now() })} onSkip={doSkip} />
    </div>
  );
}
