import type { Skill, SkillStatus } from "@/lib/api";
import { ProgressRing } from "./ProgressRing";

const FACE: Record<SkillStatus, [string, string]> = {
  locked: ["var(--locked)", "var(--locked-shade)"],
  available: ["var(--green)", "var(--green-shade)"],
  in_progress: ["var(--green)", "var(--green-shade)"],
  completed: ["var(--yellow)", "var(--yellow-shade)"],
  legendary: ["var(--purple)", "var(--purple-shade)"],
};

// 24x24 filled glyphs, keyed by the seed's skill icon names.
const GLYPHS: Record<string, string> = {
  apple: "M12 7c2-2 8-2 8 5 0 5-3 10-5 10-1 0-2-1-3-1s-2 1-3 1c-2 0-5-5-5-10 0-7 6-7 8-5Zm0-1c0-3 2-5 5-5 0 3-2 5-5 5Z",
  hand: "M7 12V6a1.5 1.5 0 0 1 3 0v4-6a1.5 1.5 0 0 1 3 0v6-5a1.5 1.5 0 0 1 3 0v7-4a1.5 1.5 0 0 1 3 0v7c0 4-3 7-7 7s-5-2-8-8c-1-2 1-3 2-2Z",
  utensils: "M5 2h2v6h1V2h2v6h1V2h2v7c0 2-1 3-3 3v10H7V12C5 12 4 11 4 9V2ZM18 2h2v20h-3v-7h-3V9c0-4 2-7 4-7Z",
  users: "M9 4a4 4 0 1 1 0 8 4 4 0 0 1 0-8Zm8 2a3 3 0 1 1 0 6 3 3 0 0 1 0-6ZM1 21c0-4 3-7 8-7s8 3 8 7Zm17 0c0-3-1-5-2-6 4-1 7 2 7 6Z",
  star: "m12 2 3 7h7l-5.5 4.5 2 7.5L12 16.5 5.5 21l2-7.5L2 9h7Z",
  lock: "M7 10V7a5 5 0 0 1 10 0v3h2v12H5V10Zm3 0h4V7a2 2 0 0 0-4 0Z",
};

const STATE_TEXT: Record<SkillStatus, string> = {
  locked: "locked", available: "ready to start", in_progress: "in progress", completed: "completed", legendary: "legendary",
};

export function SkillNode({ skill, open, onToggle }: { skill: Skill; open: boolean; onToggle: () => void }) {
  const [face, shade] = FACE[skill.status];
  const locked = skill.status === "locked";
  return (
    <div className="relative grid h-24 w-24 place-items-center">
      {skill.cracked && <span role="img" aria-label="Needs practice" title="Needs practice" className="pointer-events-none absolute left-0 top-0 z-10 text-2xl">💔</span>}
      {skill.is_current && !open && (
        <span aria-hidden className="pointer-events-none absolute -top-9 left-1/2 z-10 rounded-xl px-3 py-2 text-sm font-black uppercase"
          style={{ transform: "translateX(-50%)", animation: "bob 1.6s ease-in-out infinite", color: "var(--green)", background: "var(--surface)", border: "2px solid var(--border)" }}>
          Start
        </span>
      )}
      {!locked && <ProgressRing fraction={skill.ring_fraction} size={96} stroke={8} />}
      <button type="button" onClick={onToggle} aria-expanded={open} aria-label={`${skill.title}, ${STATE_TEXT[skill.status]}`}
        className="btn3d relative grid place-items-center"
        style={{ "--face": face, "--shade": shade, "--ink": locked ? "var(--locked-shade)" : "#fff", width: 72, height: 68, padding: 0, borderRadius: 999 } as React.CSSProperties}>
        <svg viewBox="0 0 24 24" width="34" height="34" fill="currentColor" aria-hidden>
          <path d={locked ? GLYPHS.lock : (GLYPHS[skill.icon] ?? GLYPHS.star)} />
        </svg>
      </button>
      {skill.level > 0 && (
        <span className="absolute -right-1 bottom-0 grid h-9 w-9 place-items-center" title={`Crown level ${skill.level}`}>
          <svg viewBox="0 0 24 24" className="absolute inset-0 h-full w-full" fill="var(--yellow)" stroke="var(--yellow-shade)" aria-hidden>
            <path d="m2 6 5 4 5-7 5 7 5-4-2 15H4Z" />
          </svg>
          <span className="relative mt-2 text-xs font-black" style={{ color: "#7a4b00" }}>
            <span className="sr-only">Crown level </span>{skill.level}
          </span>
        </span>
      )}
    </div>
  );
}
