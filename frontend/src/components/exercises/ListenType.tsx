"use client";
import { useEffect, useState } from "react";
import { say, ttsSupported } from "@/lib/tts";
import type { ExerciseProps } from "./registry";
import { TextBox } from "./TypeAnswer";

const Speaker = () => <svg viewBox="0 0 24 24" width="40" height="40" fill="currentColor" aria-hidden><path d="M3 9v6h4l5 4V5L7 9H3Zm13.5 3a4.5 4.5 0 0 0-2.5-4v8a4.5 4.5 0 0 0 2.5-4Z" /></svg>;

/** Play the phrase (SpeechSynthesis, normal and slow), then type it. */
export function ListenTypeExercise({ exercise, onChange, disabled }: ExerciseProps<string>) {
  const text = exercise.payload.audio_text ?? "";
  const [typed, setTyped] = useState("");
  const [ok] = useState(ttsSupported);
  useEffect(() => { if (ok && text) say(text); }, [ok, text]);   // a click just happened (Continue), so autoplay is usually allowed
  const set = (t: string) => { setTyped(t); onChange(t.trim() ? t.trim() : null); };
  return (
    <section>
      <h1 className="mb-6 text-2xl font-black sm:text-3xl">{exercise.payload.prompt ?? "Type what you hear"}</h1>
      <div className="mb-6 flex items-center justify-center gap-4">
        <button type="button" disabled={!ok} onClick={() => say(text, "es-ES", 1)} aria-label="Play audio"
          className="btn3d !h-24 !w-24 !rounded-3xl" data-variant="secondary"><Speaker /></button>
        <button type="button" disabled={!ok} onClick={() => say(text, "es-ES", 0.6)} aria-label="Play slowly"
          className="btn3d !h-14 !w-14 !rounded-2xl text-2xl" data-variant="secondary"><span aria-hidden>🐢</span></button>
      </div>
      {!ok && <p role="status" className="card mb-4 font-extrabold">Audio isn't available on this device. You can skip this one.</p>}
      <TextBox value={typed} onText={set} disabled={disabled} label="What you heard" />
    </section>
  );
}
