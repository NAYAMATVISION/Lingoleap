import type { ExerciseProps } from "./registry";
import { sfx } from "@/lib/sound";

/** Prompt plus 2-4 large selectable cards. The answer is the choice id. */
export function ChoiceExercise({ exercise, value, onChange, disabled, result }: ExerciseProps<string>) {
  const p = exercise.payload;
  return (
    <section>
      <h1 className="mb-6 text-2xl font-black sm:text-3xl" style={{ color: "var(--text)" }}>{p.prompt}</h1>
      <div role="radiogroup" aria-label={p.prompt} className="grid gap-3 sm:grid-cols-2">
        {p.choices?.map((c, n) => {
          const picked = value === c.id;
          const verdict = picked && result ? (result.correct ? "ok" : "bad") : null;
          const color = verdict === "ok" ? "var(--ok-fg)" : verdict === "bad" ? "var(--bad-fg)" : "var(--blue)";
          return (
            <button key={c.id} type="button" role="radio" aria-checked={picked} disabled={disabled}
              onClick={() => { if (!disabled) { sfx.tap(); onChange(c.id); } }}
              className={`choice-card ${verdict === "bad" ? "shake" : verdict === "ok" ? "pop" : ""}`}
              style={{
                borderColor: picked ? color : "var(--border)", boxShadow: `0 4px 0 ${picked ? color : "var(--border)"}`,
                background: picked ? `color-mix(in srgb, ${color} 12%, var(--surface))` : "var(--surface)",
                color: picked ? color : "var(--text)",
              }}>
              {c.image && <img src={c.image} alt="" className="mb-2 h-20 w-20 rounded-lg object-cover" />}
              <span className="text-lg font-extrabold"><span className="mr-2 text-sm" style={{ opacity: 0.6 }} aria-hidden>{n + 1}</span>{c.text}</span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
