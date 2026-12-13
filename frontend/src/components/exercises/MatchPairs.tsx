"use client";
import { useState } from "react";
import type { ExerciseProps } from "./registry";
import { sfx } from "@/lib/sound";

type Sel = { side: "L" | "R"; i: number };

/** Tap a word on the left, then its match on the right. The answer is {mistakes}; fewer than 3 counts as correct. */
export function MatchPairsExercise({ exercise, onChange, disabled }: ExerciseProps<{ mistakes: number }>) {
  const { left = [], right = [], pairs = [] } = exercise.payload;
  const [sel, setSel] = useState<Sel | null>(null);
  const [done, setDone] = useState<Set<string>>(new Set());   // matched left words
  const [mistakes, setMistakes] = useState(0);
  const [flash, setFlash] = useState<string | null>(null);     // "L:i|R:j" shown red for 400ms
  const isPair = (l: string, r: string) => pairs.some(([a, b]) => a === l && b === r);
  const rightDone = new Set(pairs.filter(([a]) => done.has(a)).map(([, b]) => b));

  function tap(side: "L" | "R", i: number) {
    if (disabled || flash) return;
    if (!sel || sel.side === side) { sfx.tap(); return setSel({ side, i }); }
    const li = side === "L" ? i : sel.i, ri = side === "R" ? i : sel.i;
    if (isPair(left[li], right[ri])) {
      const next = new Set(done).add(left[li]);
      setDone(next); sfx.correct();
      if (next.size === left.length) onChange({ mistakes });
    } else {
      setMistakes((m) => m + 1); sfx.wrong();
      setFlash(`${li}|${ri}`); setTimeout(() => setFlash(null), 400);
    }
    setSel(null);
  }

  const cell = (side: "L" | "R", i: number, text: string, matched: boolean) => {
    const [fl, fr] = (flash ?? "|").split("|");
    const bad = flash != null && (side === "L" ? fl === String(i) : fr === String(i));
    const on = sel?.side === side && sel.i === i;
    const c = bad ? "var(--bad-fg)" : matched ? "var(--ok-fg)" : on ? "var(--blue)" : "var(--border)";
    return (
      <button key={`${side}${i}`} type="button" disabled={disabled || matched} aria-pressed={on}
        onClick={() => tap(side, i)} className={`choice-card min-h-[56px] ${bad ? "shake" : ""}`}
        style={{ borderColor: c, boxShadow: `0 4px 0 ${c}`, opacity: matched ? 0.5 : 1,
          background: on || bad || matched ? `color-mix(in srgb, ${c} 12%, var(--surface))` : "var(--surface)",
          color: on || bad || matched ? c : "var(--text)" }}>
        <span className="text-lg font-extrabold">{text}</span>
        {matched && <span className="sr-only"> (matched)</span>}
      </button>
    );
  };

  return (
    <section>
      <h1 className="mb-6 text-2xl font-black sm:text-3xl">Tap the matching pairs</h1>
      <div className="grid grid-cols-2 gap-3">
        <div className="grid content-start gap-3">{left.map((t, i) => cell("L", i, t, done.has(t)))}</div>
        <div className="grid content-start gap-3">{right.map((t, i) => cell("R", i, t, rightDone.has(t)))}</div>
      </div>
    </section>
  );
}
