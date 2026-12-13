import { describe, expect, it } from "vitest";
import type { AnswerResult, StartResult } from "@/lib/api";
import { initState, reducer, type LessonState } from "./lessonReducer";

const start = (over: Partial<StartResult> = {}): StartResult => ({
  attempt_id: 1, hearts: 5, seconds_to_next_heart: null, progress: 0, base_len: 3, combo: 0,
  queue: [1, 2, 3], exercises: [1, 2, 3].map((id) => ({ id, type: "choice", payload: {} })) as unknown as StartResult["exercises"], ...over,
});
const result = (over: Partial<AnswerResult> = {}): AnswerResult => ({
  correct: true, flag: null, correct_answer: "x", hearts: 5, seconds_to_next_heart: null, combo: 1,
  progress: 0.33, requeued: false, status: "in_progress", explanation: null, queue: [2, 3], ...over,
});
const checking = (s: LessonState): LessonState => reducer(reducer(s, { t: "input", value: "a" }), { t: "check", now: 1000 });
const feedback = (s: LessonState, r: AnswerResult) => reducer(checking(s), { t: "graded", result: r });

describe("lessonReducer", () => {
  it("starts answering, or goes straight to summary when the queue is already empty", () => {
    expect(initState(start(), 0).phase).toBe("answering");
    expect(initState(start({ queue: [] }), 0).phase).toBe("summary");
  });

  it("progress never goes backwards", () => {
    let s = feedback(initState(start(), 0), result({ progress: 0.6 }));
    s = reducer(s, { t: "next", now: 2000 });
    s = feedback(s, result({ progress: 0.4, queue: [3] }));   // the denominator grew after a requeue
    expect(s.progress).toBe(0.6);
  });

  it("goes to outOfHearts when the attempt failed", () => {
    const s = feedback(initState(start(), 0), result({ correct: false, hearts: 0, status: "failed" }));
    expect(s.hearts).toBe(0);
    expect(reducer(s, { t: "next", now: 2000 }).phase).toBe("outOfHearts");
  });

  it("goes to summary when the queue is empty after the last answer", () => {
    const s = feedback(initState(start({ queue: [3] }), 0), result({ queue: [], progress: 1 }));
    const done = reducer(s, { t: "next", now: 2000 });
    expect(done.phase).toBe("summary");
    expect(done.progress).toBe(1);
  });

  it("ignores input outside the answering phase", () => {
    const s = feedback(initState(start(), 0), result());
    expect(reducer(s, { t: "input", value: "b" })).toBe(s);
  });

  it("check needs a non-null answer", () => {
    const s = initState(start(), 0);
    expect(reducer(s, { t: "check", now: 5 })).toBe(s);
    expect(reducer(reducer(s, { t: "input", value: "a" }), { t: "check", now: 5 }).phase).toBe("checking");
  });

  it("a failed request returns to answering with the error message", () => {
    const s = reducer(checking(initState(start(), 0)), { t: "failed", message: "offline" });
    expect(s.phase).toBe("answering");
    expect(s.error).toBe("offline");
  });

  it("a requeued exercise gets a new step key", () => {
    let s = feedback(initState(start(), 0), result({ correct: false, requeued: true, queue: [2, 3, 1] }));
    s = reducer(s, { t: "next", now: 2000 });
    expect(s.step).toBe(1);
    expect(s.queue).toEqual([2, 3, 1]);
  });
});
