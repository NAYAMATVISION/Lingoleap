"use client";
import { useState } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import type { ExerciseProps } from "./registry";

function Chip({ children, ghost, onClick, disabled }: { children: React.ReactNode; ghost?: boolean; onClick?: () => void; disabled?: boolean }) {
  if (ghost) return <span className="chip chip-ghost" aria-hidden>{children}</span>;
  return <button type="button" className="chip" onClick={onClick} disabled={disabled}>{children}</button>;
}

/** Controlled bank: `value` = bank indices in answer order (indices, because a bank can hold the same word twice). */
export function WordBank({ bank, value, onChange, disabled }: { bank: string[]; value: number[]; onChange: (v: number[]) => void; disabled: boolean }) {
  const placed = new Set(value);
  const toggle = (i: number) => !disabled && onChange(placed.has(i) ? value.filter((v) => v !== i) : [...value, i]);
  return (
    <>
      <div aria-label="Your answer" className="flex min-h-[72px] flex-wrap content-start gap-2 border-y-2 py-3" style={{ borderColor: "var(--border)" }}>
        {value.map((i) => <Chip key={i} onClick={() => toggle(i)} disabled={disabled}>{bank[i]}</Chip>)}
      </div>
      <div aria-label="Word bank" className="mt-8 flex flex-wrap justify-center gap-2">
        {bank.map((w, i) => placed.has(i) ? <Chip key={i} ghost>{w}</Chip> : <Chip key={i} onClick={() => toggle(i)} disabled={disabled}>{w}</Chip>)}
      </div>
    </>
  );
}

/** Translate by tapping words. The answer sent to the API is the token list, `value.map(i => bank[i])`. */
export function TranslateBankExercise({ exercise, onChange, disabled }: ExerciseProps<string[]>) {
  const bank = exercise.payload.bank ?? [];
  const [idx, setIdx] = useState<number[]>([]);   // the player remounts this per exercise (key), so it starts empty
  const set = (next: number[]) => { setIdx(next); onChange(next.length ? next.map((i) => bank[i]) : null); };
  return (
    <section>
      <h1 className="mb-6 text-2xl font-black sm:text-3xl">Translate this sentence</h1>
      <div className="mb-6 flex items-center gap-4">
        <Mascot size={84} />
        <p className="card text-lg font-extrabold">{exercise.payload.source_text}</p>
      </div>
      <WordBank bank={bank} value={idx} onChange={set} disabled={disabled} />
    </section>
  );
}
