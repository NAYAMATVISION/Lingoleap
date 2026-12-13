"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useToast } from "@/components/gamification/Toasts";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ApiError, type ShopData } from "@/lib/api";

const ICON: Record<string, string> = { heart_refill: "❤️", streak_freeze: "🧊", xp_boost: "⚡", streak_repair: "🔥" };

export default function Page() {
  const qc = useQueryClient();
  const toast = useToast();
  const q = useQuery<ShopData, ApiError>({ queryKey: ["shop"], queryFn: () => api.get<ShopData>("/shop") });
  const buy = useMutation<unknown, ApiError, string>({
    mutationFn: (item) => api.post("/shop/purchase", { item }),
    onSuccess: (_, item) => { toast(`Bought: ${q.data?.items.find((i) => i.id === item)?.title ?? item}`); ["shop", "stats", "path"].forEach((k) => qc.invalidateQueries({ queryKey: [k] })); },
    onError: (e) => toast(e.message),
  });
  if (q.isError) return <p role="alert" className="card mt-8 text-center">{q.error.message} <button className="underline" onClick={() => q.refetch()}>Try again</button></p>;
  if (!q.data) return <p className="card mt-8 text-center">Loading the shop…</p>;
  const d = q.data;
  return (
    <div className="mx-auto max-w-[600px] py-4">
      <h1 className="text-3xl font-black">Shop</h1>
      <p className="mb-4 font-extrabold" style={{ color: "var(--muted)" }}>You have 💎 {d.gems} · ❤️ {d.hearts}/5 · 🧊 {d.streak_freezes}/2</p>
      <ul className="grid gap-3">
        {d.items.map((i) => (
          <li key={i.id} className="card flex items-center gap-4">
            <span aria-hidden className="text-4xl">{ICON[i.id]}</span>
            <div className="flex-1"><p className="font-black">{i.title}</p><p className="text-sm" style={{ color: "var(--muted)" }}>{i.available === false ? "Not needed right now: your streak is safe" : i.description}</p></div>
            <Button3D disabled={buy.isPending || d.gems < i.cost || i.available === false} onClick={() => buy.mutate(i.id)}>💎 {i.cost}</Button3D>
          </li>
        ))}
      </ul>
    </div>
  );
}
