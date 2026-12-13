"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { useHints } from "@/hooks/useHints";
import { tokenize } from "@/lib/hints";
import type { HintWord } from "@/lib/api";

function Word({ text, hint }: { text: string; hint: HintWord }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (!open) return;
    const away = (e: Event) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopPropagation(); setOpen(false); } };
    document.addEventListener("pointerdown", away); document.addEventListener("keydown", esc, true);
    return () => { document.removeEventListener("pointerdown", away); document.removeEventListener("keydown", esc, true); };
  }, [open]);
  return (
    <span ref={ref} className="hint-wrap">
      <button type="button" className="hint-word" aria-expanded={open} aria-label={`${text}: tap for the translation`} onClick={() => setOpen((o) => !o)}>{text}</button>
      {open && <span role="tooltip" className="hint-pop">{hint.translation}{hint.pos && <small>{hint.pos}</small>}</span>}
    </span>
  );
}

/**
 * Text whose Spanish words open a translation popover on tap. Only use it where the words are not the answer
 * (a sentence being completed, or a solution already shown after grading). Falls back to plain text while loading.
 */
export function HintText({ text }: { text: string }) {
  const hints = useHints();
  const pieces = useMemo(() => (hints ? tokenize(text, hints) : null), [text, hints]);
  if (!pieces) return <>{text}</>;
  return <>{pieces.map((p, i) => (p.hint ? <Word key={i} text={p.text} hint={p.hint} /> : <span key={i}>{p.text}</span>))}</>;
}
