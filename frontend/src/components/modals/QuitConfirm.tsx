"use client";
import { useEffect } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import { Button3D } from "@/components/ui/Button3D";

/** Quit dialog. KEEP LEARNING has focus; Escape also keeps learning. */
export function QuitConfirm({ busy, error, onKeep, onEnd }: { busy: boolean; error: string | null; onKeep: () => void; onEnd: () => void }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === "Escape" && onKeep();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onKeep]);
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 p-4 sm:items-center" onClick={onKeep}>
      <div role="dialog" aria-modal="true" aria-labelledby="quit-title" onClick={(e) => e.stopPropagation()}
        className="card flex w-full max-w-[420px] flex-col items-center gap-3 p-6 text-center">
        <Mascot size={96} mood="sad" />
        <h2 id="quit-title" className="text-2xl font-black">Wait, don't go!</h2>
        <p>You will lose your progress on this lesson.</p>
        {error && <p role="alert" className="font-extrabold" style={{ color: "var(--bad-fg)" }}>{error}</p>}
        <Button3D autoFocus className="w-full" onClick={onKeep}>Keep learning</Button3D>
        <button type="button" disabled={busy} onClick={onEnd} className="p-2 font-black uppercase tracking-wide" style={{ color: "var(--red)" }}>
          {busy ? "Ending…" : "End session"}
        </button>
      </div>
    </div>
  );
}
