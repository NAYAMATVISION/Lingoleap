import { describe, expect, it } from "vitest";
import { afterLesson, onPath } from "./encourage";

const base = { accuracy: 0.9, streak: { count: 2, extended: true }, skill: { id: 1, level: 0, lessons_done: 1, leveled_up: false }, goal_hit: false, already_completed: false };
const stats = (o: object) => ({ hearts: 5, streak: { count: 3, state: "safe" as const }, xp_today: 5, goal: 20, ...o });

describe("encouragement rules", () => {
  it("celebrates streak milestones first", () => {
    expect(afterLesson({ ...base, accuracy: 1, streak: { count: 7, extended: true } }).line).toContain("7 days");
  });
  it("level up beats flawless", () => { expect(afterLesson({ ...base, accuracy: 1, skill: { ...base.skill, leveled_up: true } }).line).toContain("Level up"); });
  it("flawless, goal, good, and fallback", () => {
    expect(afterLesson({ ...base, accuracy: 1 }).mood).toBe("cheer");
    expect(afterLesson({ ...base, goal_hit: true }).line).toContain("goal");
    expect(afterLesson(base).mood).toBe("happy");
    expect(afterLesson({ ...base, accuracy: 0.5 }).mood).toBe("wink");
  });
  it("replays earn no fanfare", () => { expect(afterLesson({ ...base, accuracy: 1, already_completed: true }).line).toContain("refresher"); });
  it("path mood follows the situation", () => {
    expect(onPath(stats({ streak: { count: 0, state: "lost" } })).mood).toBe("sad");
    expect(onPath(stats({ hearts: 0 })).mood).toBe("sad");
    expect(onPath(stats({ streak: { count: 3, state: "at_risk" } })).mood).toBe("sleepy");
    expect(onPath(stats({ xp_today: 20 })).mood).toBe("cheer");
    expect(onPath(stats({})).mood).toBe("happy");
    expect(onPath(stats({ streak: { count: 0, state: "none" } })).mood).toBe("wink");
  });
});
