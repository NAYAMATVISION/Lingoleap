"use client";
import { useEffect, useRef, useState } from "react";
import { recognitionCtor, recognitionSupported, say, ttsSupported } from "@/lib/tts";
import type { ExerciseProps } from "./registry";

/** Say the phrase. The recognised text is sent as a string and graded like a typed answer. */
export function SpeakExercise({ exercise, onChange, disabled }: ExerciseProps<string>) {
  const [ok] = useState(recognitionSupported);
  const [heard, setHeard] = useState("");
  const [listening, setListening] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const rec = useRef<{ stop: () => void; abort: () => void } | null>(null);
  useEffect(() => () => rec.current?.abort(), []);

  function start() {
    const C = recognitionCtor(); if (!C || disabled) return;
    const r = new C();
    r.lang = "es-ES"; r.interimResults = false; r.maxAlternatives = 1;
    r.onresult = (e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => {
      const t = e.results[0][0].transcript.trim();
      setHeard(t); onChange(t || null);
    };
    r.onerror = (e: { error: string }) => setErr(e.error === "not-allowed" ? "Microphone access is blocked." : e.error === "no-speech" ? "I didn't hear anything. Try again." : "That didn't work. Try again.");
    r.onend = () => setListening(false);
    setErr(null); setListening(true); rec.current = r;
    try { r.start(); } catch { setListening(false); }
  }
  const phrase = exercise.payload.audio_text;
  return (
    <section>
      <h1 className="mb-6 text-2xl font-black sm:text-3xl">Say this sentence</h1>
      <p className="card mb-6 text-lg font-extrabold">{exercise.payload.prompt}{phrase && phrase !== exercise.payload.prompt && ` — ${phrase}`}</p>
      {phrase && ttsSupported() && <button type="button" className="chip mb-6" onClick={() => say(phrase)}>🔊 Listen</button>}
      {ok ? (
        <div className="flex flex-col items-center gap-3">
          <button type="button" disabled={disabled || listening} onClick={start} aria-label={listening ? "Listening" : "Start speaking"}
            className="btn3d !h-24 !w-24 !rounded-full text-4xl" data-variant={listening ? "danger" : "primary"}><span aria-hidden>🎤</span></button>
          <p role="status" className="min-h-6 font-extrabold">{listening ? "Listening…" : heard ? `You said: ${heard}` : "Tap the mic and speak"}</p>
          {err && <p role="alert" style={{ color: "var(--bad-fg)" }}>{err}</p>}
        </div>
      ) : (
        <p role="status" className="card font-extrabold">Speaking isn't available on this device or browser.</p>
      )}
    </section>
  );
}
