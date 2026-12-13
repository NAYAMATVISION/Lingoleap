"use client";
import type { ExerciseProps } from "./registry";
import { HintText } from "@/components/lesson/HintText";
import { sfx } from "@/lib/sound";

/** Sentence with an inline slot; options below. The answer is the choice id. */
export function FillBlankExercise({ exercise, value, onChange, disabled, result }: ExerciseProps<string>) {
  const p = exercise.payload;
  const choices = p.choices ?? [];
  const picked = choices.find((c) => c.id === value);
  const color = result ? (result.correct ? "var(--ok-fg)" : "var(--bad-fg)") : "var(--blue)";
  const pick = (id: string | null) => { if (!disabled) { sfx.tap(); onChange(id); } };
  return (
    <section>
      <h1 className="mb-6 text-2xl font-black sm:text-3xl">Fill in the blank</h1>
      <p className="mb-2 text-2xl font-extrabold leading-[3rem]">
        <HintText text={p.before ?? ""} />
        <button type="button" disabled={disabled || !picked} onClick={() => pick(null)} aria-label={picked ? `Remove ${picked.text}` : "Empty slot"}
          className={`mx-1 inline-block min-w-[96px] border-b-4 px-2 text-center align-bottom ${result && !result.correct ? "shake" : result ? "pop" : ""}`}
          style={{ borderColor: picked ? color : "var(--border)", color: picked ? color : "transparent" }}>
          {picked?.text ?? "…"}
        </button>
        <HintText text={p.after ?? ""} />
      </p>
      {p.hint && <p className="mb-6" style={{ color: "var(--muted)" }}>{p.hint}</p>}
      <div role="group" aria-label="Choices" className="mt-8 flex flex-wrap justify-center gap-2">
        {choices.map((c, i) => c.id === value
          ? <span key={c.id} className="chip chip-ghost" aria-hidden>{c.text}</span>
          : <button key={c.id} type="button" className="chip" disabled={disabled} onClick={() => pick(c.id)}>
              <span className="mr-2 text-xs" style={{ color: "var(--muted)" }} aria-hidden>{i + 1}</span>{c.text}
            </button>)}
      </div>
    </section>
  );
}
