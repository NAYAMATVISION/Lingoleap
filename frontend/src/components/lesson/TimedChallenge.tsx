"use client";
import { useEffect, useRef, useState } from "react";

/** Countdown bar for a timed practice round. Calls `onExpire` once, when the time runs out. */
export function TimedChallenge({ seconds, onExpire }: { seconds: number; onExpire: () => void }) {
  const end = useRef(Date.now() + seconds * 1000);   // deadline based, so a throttled background tab does not drift
  const fired = useRef(false);
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    const id = setInterval(() => {
      const s = Math.max(0, Math.ceil((end.current - Date.now()) / 1000));
      setLeft(s);
      if (s === 0 && !fired.current) { fired.current = true; clearInterval(id); onExpire(); }
    }, 250);
    return () => clearInterval(id);
  }, []);
  const color = left <= 10 ? "var(--red)" : left <= 20 ? "var(--orange)" : "var(--blue)";
  return (
    <div className="mx-auto flex w-full max-w-[640px] items-center gap-3 px-4 pt-2" role="timer" aria-label="Time left">
      <span aria-hidden>⏱</span>
      <div className="meter" style={{ height: 10 }}>
        <div className="meter-fill" style={{ width: `${(left / seconds) * 100}%`, background: color, transition: "width .25s linear, background .3s" }} />
      </div>
      <span className="w-12 text-right font-black tabular-nums" style={{ color }}>{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span>
    </div>
  );
}
