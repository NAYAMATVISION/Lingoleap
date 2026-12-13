"use client";
import { useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { REGISTRY } from "@/components/exercises/registry";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ExerciseDTO } from "@/lib/api";

type Item = { exercise_id: number; exercise: Record<string, unknown> };
type Reply = { next_exercise: Item | null; jump_to_unit_id: number | null };

export default function Page() {
  const qc = useQueryClient();
  const [item, setItem] = useState<Item | null>(null);
  const [value, setValue] = useState<unknown>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function run(work: () => Promise<void>) {
    setBusy(true); setError("");
    try { await work(); } catch { setError("That didn’t work. Try again."); }
    setBusy(false);
  }
  const start = () => run(async () => {
    const r = await api.post<Item & { jump_to_unit_id: number | null }>("/placement/start");
    if (r.jump_to_unit_id) setDone(true); else setItem(r);
  });
  const answer = (given: unknown) => run(async () => {
    const r = await api.post<Reply>("/placement/answer", { exercise_id: item!.exercise_id, answer: given });
    setValue(null);
    if (r.next_exercise) setItem(r.next_exercise);
    else { setDone(true); await qc.invalidateQueries(); }
  });

  const kind = item?.exercise.kind as keyof typeof REGISTRY | undefined;
  const View = kind ? REGISTRY[kind] : null;
  return (
    <main className="mx-auto flex max-w-[600px] flex-col gap-6 px-4 py-8">
      <Link href="/learn" className="font-black uppercase" style={{ color: "var(--blue)" }}>Back to path</Link>
      <h1 className="text-2xl font-black">Placement test</h1>
      {done ? <><p>All set. Your path is updated.</p><Link href="/learn" className="btn3d text-center">See my path</Link></>
        : !item || !View ? <><p>Answer a few questions and skip the units you already know.</p><Button3D onClick={start} disabled={busy}>Start test</Button3D></>
        : <>
            <View key={item.exercise_id} exercise={{ id: item.exercise_id, type: kind, payload: item.exercise } as unknown as ExerciseDTO}
              value={value} onChange={setValue} disabled={busy} result={null} />
            <Button3D onClick={() => answer(value)} disabled={busy || value == null}>Check</Button3D>
            <Button3D variant="secondary" onClick={() => answer("?")} disabled={busy}>I don’t know</Button3D>
          </>}
      {error && <p role="alert">{error}</p>}
    </main>
  );
}
