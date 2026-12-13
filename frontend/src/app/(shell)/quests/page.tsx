"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { QuestCard } from "@/components/gamification/QuestCard";
import { useToast } from "@/components/gamification/Toasts";
import { api, type ApiError, type QuestDTO, type QuestsData } from "@/lib/api";
import { duration } from "@/lib/format";

export default function Page() {
  const qc = useQueryClient();
  const toast = useToast();
  const q = useQuery<QuestsData, ApiError>({ queryKey: ["quests"], queryFn: () => api.get<QuestsData>("/quests") });
  const claim = useMutation<unknown, ApiError, QuestDTO>({
    mutationFn: (quest) => api.post(`/quests/${quest.id}/claim`),
    onSuccess: (_, quest) => { toast(`+${quest.reward_gems} gems`); qc.invalidateQueries({ queryKey: ["quests"] }); qc.invalidateQueries({ queryKey: ["stats"] }); },
    onError: (e) => { toast(e.message); qc.invalidateQueries({ queryKey: ["quests"] }); },
  });
  if (q.isError) return <p role="alert" className="card mt-8 text-center">{q.error.message} <button className="underline" onClick={() => q.refetch()}>Try again</button></p>;
  if (!q.data) return <p className="card mt-8 text-center">Loading quests…</p>;
  return (
    <div className="mx-auto max-w-[600px] py-4">
      <h1 className="text-3xl font-black">Daily quests</h1>
      <p className="mb-4" style={{ color: "var(--muted)" }}>New quests in {duration(q.data.seconds_left)}</p>
      <ul className="grid gap-3">
        {q.data.quests.map((x) => <QuestCard key={x.id} q={x} busy={claim.isPending} onClaim={(quest) => claim.mutate(quest)} />)}
      </ul>
    </div>
  );
}
