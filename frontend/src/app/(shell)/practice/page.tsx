"use client";
import Link from "next/link";
import { Mascot } from "@/components/mascot/Mascot";
import { useStats } from "@/hooks/useStats";

export default function Page() {
  const hearts = useStats().data?.hearts;
  return (
    <div className="mx-auto flex max-w-[520px] flex-col items-center gap-4 py-8 text-center">
      <Mascot size={120} />
      <h1 className="text-2xl font-black">Practice</h1>
      <p>A quick round of 10 questions from words you learned. Mistakes are free, and finishing earns you a heart.</p>
      {hearts != null && <p className="font-extrabold" style={{ color: "var(--muted)" }}>Your hearts: {hearts} / 5</p>}
      <Link href="/practice/session" className="btn3d w-full max-w-[320px] text-center">Start practice</Link>
      <Link href="/practice/session?type=review" className="btn3d w-full max-w-[320px] text-center" data-variant="secondary">Review words due</Link>
      <Link href="/practice/session?type=mistakes" className="btn3d w-full max-w-[320px] text-center" data-variant="secondary">Practice my mistakes</Link>
      <Link href="/practice/timed" className="btn3d w-full max-w-[320px] text-center" data-variant="secondary">Timed challenge · 60 s</Link>
      <Link href="/placement" className="p-2 font-black">Take a placement test</Link>
      <Link href="/learn" className="p-2 font-black uppercase tracking-wide" style={{ color: "var(--blue)" }}>Back to path</Link>
    </div>
  );
}
