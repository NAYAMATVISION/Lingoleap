"use client";
import { useEffect, useRef, useState } from "react";

const HEART = "M12 21S3 15 3 8.5C3 5.4 5.4 3 8.2 3c1.6 0 3 .8 3.8 2 .8-1.2 2.2-2 3.8-2C18.6 3 21 5.4 21 8.5 21 15 12 21 12 21Z";

export function Header({ progress, hearts, combo, onQuit }: { progress: number; hearts: number; combo: number; onQuit: () => void }) {
  const prev = useRef(hearts);
  const [lostKey, setLostKey] = useState(0);
  useEffect(() => {                         // a heart drifts up when one is lost
    if (hearts < prev.current) setLostKey((k) => k + 1);
    prev.current = hearts;
  }, [hearts]);
  const pct = Math.round(Math.min(1, Math.max(0, progress)) * 100);
  const hot = combo >= 5;
  return (
    <header className="mx-auto flex w-full max-w-[1000px] items-center gap-4 px-4 py-5 sm:px-6">
      <button type="button" aria-label="Quit lesson" onClick={onQuit} className="grid h-10 w-10 shrink-0 place-items-center rounded-full text-3xl font-black leading-none"
        style={{ color: "var(--muted)" }}>×</button>
      <div className="meter" role="progressbar" aria-label="Lesson progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
        <div className="meter-fill" style={{ width: `${pct}%`, background: hot ? "var(--orange)" : undefined, boxShadow: hot ? "0 0 10px var(--orange)" : undefined }} />
      </div>
      <div className="relative flex shrink-0 items-center gap-1.5 font-extrabold" style={{ color: "var(--red)" }} aria-label={`${hearts} hearts left`}>
        <svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor" aria-hidden><path d={HEART} /></svg>
        <span>{hearts}</span>
        {lostKey > 0 && (
          <svg key={lostKey} viewBox="0 0 24 24" width="24" height="24" fill="currentColor" aria-hidden className="pointer-events-none absolute left-0 top-0"
            style={{ animation: "breakheart .7s ease-out forwards" }}><path d={HEART} /></svg>
        )}
      </div>
    </header>
  );
}
