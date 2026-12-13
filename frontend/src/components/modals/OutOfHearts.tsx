"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useQueryClient } from "@tanstack/react-query";
import { Mascot } from "@/components/mascot/Mascot";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ApiError } from "@/lib/api";
import { duration } from "@/lib/format";
import { invalidateAfterLesson, useStats } from "@/hooks/useStats";

export const REFILL_COST = 350;

/** Out-of-hearts screen. `wait` = seconds to the next free heart. `onRefilled` restarts the lesson. */
export function OutOfHearts({ wait, onRefilled }: { wait: number | null; onRefilled: () => void }) {
  const qc = useQueryClient();
  const gems = useStats().data?.gems ?? 0;
  const [left, setLeft] = useState(wait);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    if (wait == null) return;
    const end = Date.now() + wait * 1000;
    setLeft(wait);
    const id = setInterval(() => setLeft(Math.max(0, Math.ceil((end - Date.now()) / 1000))), 1000);
    return () => clearInterval(id);
  }, [wait]);

  async function refill() {
    setBusy(true); setErr(null);
    try { await api.post("/hearts/refill"); invalidateAfterLesson(qc); onRefilled(); }
    catch (e) { setErr((e as ApiError).message || "Couldn't refill hearts."); setBusy(false); }
  }
  return (
    <main role="alertdialog" aria-labelledby="ooh-title" className="mx-auto flex min-h-dvh max-w-[480px] flex-col items-center justify-center gap-3 p-6 text-center">
      <Mascot size={120} mood="sad" />
      <h1 id="ooh-title" className="text-2xl font-black">You ran out of hearts</h1>
      <p>{left ? `Your next free heart arrives in ${duration(left)}.` : "A heart is ready. Try again."}</p>
      {err && <p role="alert" className="font-extrabold" style={{ color: "var(--bad-fg)" }}>{err}</p>}
      <Link href="/practice" className="btn3d mt-2 w-full max-w-[320px]">Practice to earn a heart</Link>
      <Button3D variant="secondary" className="w-full max-w-[320px]" disabled={busy || gems < REFILL_COST} onClick={refill}>
        Refill ({REFILL_COST} gems){gems < REFILL_COST && ` · you have ${gems}`}
      </Button3D>
      <Link href="/learn" className="p-2 font-black uppercase tracking-wide" style={{ color: "var(--blue)" }}>No thanks</Link>
    </main>
  );
}
