"use client";
import { useRef, useState } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import type { ExerciseProps } from "./registry";

const KEYS = ["á", "é", "í", "ó", "ú", "ñ", "ü", "¿", "¡"];

/** Shared by type_answer and listen_type: a textarea plus accent helper keys. Enter checks (handled by the player). */
export function TextBox({ value, onText, disabled, label }: { value: string; onText: (t: string) => void; disabled: boolean; label: string }) {
  const ref = useRef<HTMLTextAreaElement>(null);
  const insert = (ch: string) => {
    const el = ref.current; if (!el || disabled) return;
    const a = el.selectionStart, b = el.selectionEnd;
    onText(value.slice(0, a) + ch + value.slice(b));
    requestAnimationFrame(() => { el.focus(); el.setSelectionRange(a + 1, a + 1); });
  };
  return (
    <>
      <textarea ref={ref} value={value} rows={3} disabled={disabled} autoFocus aria-label={label} lang="es"
        autoCapitalize="off" autoCorrect="off" autoComplete="off" spellCheck={false} placeholder="Type in Spanish"
        onChange={(e) => onText(e.target.value)} className="w-full resize-none rounded-2xl border-2 p-4 text-lg font-extrabold"
        style={{ borderColor: "var(--border)", background: "var(--surface)", color: "var(--text)" }} />
      <div className="mt-3 flex flex-wrap gap-2" aria-label="Accent keys">
        {KEYS.map((k) => <button key={k} type="button" className="chip !min-h-[40px] !px-3" disabled={disabled} onMouseDown={(e) => e.preventDefault()} onClick={() => insert(k)}>{k}</button>)}
      </div>
    </>
  );
}

export function TypeAnswerExercise({ exercise, onChange, disabled }: ExerciseProps<string>) {
  const [text, setText] = useState("");   // the player remounts per exercise, so this starts empty
  const set = (t: string) => { setText(t); onChange(t.trim() ? t.trim() : null); };
  return (
    <section>
      <h1 className="mb-6 text-2xl font-black sm:text-3xl">Write this in Spanish</h1>
      <div className="mb-6 flex items-center gap-4">
        <Mascot size={84} />
        <p className="card text-lg font-extrabold">{exercise.payload.prompt}</p>
      </div>
      <TextBox value={text} onText={set} disabled={disabled} label="Your answer" />
    </section>
  );
}
