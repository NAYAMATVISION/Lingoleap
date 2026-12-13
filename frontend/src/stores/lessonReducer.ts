import type { AnswerResult, ExerciseDTO, StartResult } from "@/lib/api";

// Phases: answering -> checking -> feedback -> (answering | summary | outOfHearts). "loading" lives in the page's query.
export type Phase = "answering" | "checking" | "feedback" | "summary" | "outOfHearts";

export interface LessonState {
  phase: Phase;
  exercises: Record<number, ExerciseDTO>;
  queue: number[];                 // server is the source of truth; queue[0] is the current exercise
  answer: unknown | null;
  result: AnswerResult | null;
  hearts: number; progress: number; combo: number;
  shownAt: number;                 // when the current exercise appeared (ms)
  timeMs: number;                  // time to answer, fixed at "check"
  step: number;                    // +1 per exercise shown; used as a React key so a requeued exercise starts clean
  error: string | null;            // last failed answer request
}

export type Action =
  | { t: "input"; value: unknown | null }
  | { t: "check"; now: number }
  | { t: "graded"; result: AnswerResult }
  | { t: "failed"; message: string }
  | { t: "next"; now: number };

export function initState(d: StartResult, now: number): LessonState {
  return {
    phase: d.queue.length === 0 ? "summary" : "answering",   // resumed after the last answer: just complete it
    exercises: Object.fromEntries(d.exercises.map((e) => [e.id, e])),
    queue: d.queue, answer: null, result: null, hearts: d.hearts, progress: d.progress, combo: d.combo,
    shownAt: now, timeMs: 0, step: 0, error: null,
  };
}

const MAX_MS = 3_600_000; // the API rejects more than an hour

export function reducer(s: LessonState, a: Action): LessonState {
  switch (a.t) {
    case "input":
      return s.phase === "answering" ? { ...s, answer: a.value, error: null } : s;
    case "check":
      if (s.phase !== "answering" || s.answer == null) return s;
      return { ...s, phase: "checking", timeMs: Math.min(MAX_MS, Math.max(1, Math.round(a.now - s.shownAt))) };
    case "graded":
      if (s.phase !== "checking") return s;
      return {
        ...s, phase: "feedback", result: a.result, hearts: a.result.hearts, combo: a.result.combo,
        progress: Math.max(s.progress, a.result.progress),   // never step backwards
      };
    case "failed":
      return s.phase === "checking" ? { ...s, phase: "answering", error: a.message } : s;
    case "next": {
      if (s.phase !== "feedback" || !s.result) return s;
      if (s.result.status === "failed") return { ...s, phase: "outOfHearts" };
      const queue = s.result.queue;
      if (queue.length === 0) return { ...s, phase: "summary", progress: 1 };
      return { ...s, phase: "answering", queue, answer: null, result: null, shownAt: a.now, step: s.step + 1 };
    }
  }
}
