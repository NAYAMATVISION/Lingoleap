import type { Mood } from "@/components/mascot/Mascot";
import type { CompleteResult, Stats } from "@/lib/api";

export type Encouragement = { mood: Mood; line: string };

const MILESTONES = [3, 7, 14, 30, 50, 100, 365];

/** After a lesson: first matching rule wins. Pure, so it is unit tested. */
export function afterLesson(r: Pick<CompleteResult, "accuracy" | "streak" | "skill" | "goal_hit" | "already_completed">): Encouragement {
  if (r.already_completed) return { mood: "wink", line: "A fine refresher. New lessons earn new XP." };
  if (r.streak.extended && MILESTONES.includes(r.streak.count)) return { mood: "cheer", line: `${r.streak.count} days in a row. You are on fire!` };
  if (r.skill.leveled_up) return { mood: "cheer", line: "Level up! That skill just got stronger." };
  if (r.accuracy === 1) return { mood: "cheer", line: "Flawless. Not one slip!" };
  if (r.goal_hit) return { mood: "wink", line: "Daily goal done. See you tomorrow?" };
  if (r.accuracy >= 0.8) return { mood: "happy", line: "Great work, keep it up!" };
  return { mood: "wink", line: "You got through it. Practice makes it stick." };
}

/** On the path: reacts to the learner's current situation. */
export function onPath(s: Pick<Stats, "hearts" | "streak" | "xp_today" | "goal">): Encouragement {
  if (s.streak.state === "lost") return { mood: "sad", line: "Your streak ended, but today is a fresh start." };
  if (s.hearts === 0) return { mood: "sad", line: "No hearts left. Practise to earn one back." };
  if (s.streak.state === "at_risk") return { mood: "sleepy", line: "Do a lesson to keep your streak alive." };
  if (s.streak.state === "protected") return { mood: "happy", line: "Your streak freeze has you covered." };
  if (s.xp_today >= s.goal) return { mood: "cheer", line: "Daily goal done! Anything extra is a bonus." };
  if (s.streak.state === "none") return { mood: "wink", line: "Start your first lesson to light the flame." };
  return { mood: "happy", line: "Nice and steady. One more lesson?" };
}
