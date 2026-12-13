"use client";
import { useMutation } from "@tanstack/react-query";
import type { ExerciseDTO } from "@/lib/api";
import { api } from "@/lib/api";

export function ExplainButton({ exercise, answer }: { exercise?: ExerciseDTO; answer: unknown }) {
  const choices = (exercise?.payload as { choices?: { id: string; text: string }[] } | undefined)?.choices;
  // the tutor needs words, not choice ids
  const text = (Array.isArray(answer) ? answer : [answer])
    .map((a) => choices?.find((c) => c.id === a)?.text ?? (typeof a === "string" ? a : "")).join(" ").trim();
  const ask = useMutation({
    mutationFn: () => api.post<{ explanation: string }>("/ai/explain", { exercise_id: exercise!.id, wrong_answer: text.slice(0, 500) }),
  });
  if (!exercise || !text) return null;
  if (ask.data) return <p className="mt-1 max-w-[520px] text-sm">{ask.data.explanation}</p>;
  return (
    <button type="button" className="mt-1 text-sm font-black uppercase underline" onClick={() => ask.mutate()} disabled={ask.isPending}>
      {ask.isPending ? "Thinking…" : ask.isError ? "Try again" : "Explain my mistake"}
    </button>
  );
}
