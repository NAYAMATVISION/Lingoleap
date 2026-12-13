"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PathCanvas } from "@/components/path/PathCanvas";
import { Mascot } from "@/components/mascot/Mascot";
import { useToast } from "@/components/gamification/Toasts";
import { Button3D } from "@/components/ui/Button3D";
import { useMe, usePath, useStats } from "@/hooks/useStats";
import { api, type ApiError, type ShopData } from "@/lib/api";
import { onPath } from "@/lib/encourage";

/** Mascot speech bubble that reacts to the learner's situation, with a streak-repair offer when it applies. */
function MascotBanner() {
  const qc = useQueryClient();
  const toast = useToast();
  const stats = useStats().data;
  const [dismissed, setDismissed] = useState(false);
  const lost = stats?.streak.state === "lost";
  const shop = useQuery<ShopData, ApiError>({ queryKey: ["shop"], queryFn: () => api.get<ShopData>("/shop"), enabled: lost, retry: false });
  const repair = shop.data?.items.find((i) => i.id === "streak_repair");
  const buy = useMutation<unknown, ApiError>({
    mutationFn: () => api.post("/shop/purchase", { item: "streak_repair" }),
    onSuccess: () => { toast("Streak repaired!"); ["stats", "shop", "profile"].forEach((k) => qc.invalidateQueries({ queryKey: [k] })); },
    onError: (e) => toast(e.message),
  });
  if (!stats || dismissed) return null;
  const e = onPath(stats);
  return (
    <div className="card mt-4 flex items-center gap-3" role="status">
      <Mascot size={64} mood={e.mood} />
      <div className="min-w-0 flex-1">
        <p className="font-extrabold">{e.line}</p>
        {lost && repair?.available && (
          <Button3D className="mt-2" disabled={buy.isPending || stats.gems < repair.cost} onClick={() => buy.mutate()}>
            Repair streak · 💎 {repair.cost}
          </Button3D>
        )}
      </div>
      <button type="button" className="text-sm font-extrabold" style={{ color: "var(--blue)" }} onClick={() => setDismissed(true)} aria-label="Dismiss message">Dismiss</button>
    </div>
  );
}

export default function Learn() {
  const me = useMe();
  const path = usePath();
  const error = me.error ?? path.error;

  if (path.data) {
    return (
      <>
        <MascotBanner />
        <PathCanvas units={path.data.units} />
      </>
    );
  }
  if (error) {
    return (
      <div className="card mt-8 text-center" role="alert">
        <p className="mb-4">We couldn't load your path. {error.message}</p>
        <Button3D onClick={() => (me.error ? me.refetch() : path.refetch())}>Try again</Button3D>
      </div>
    );
  }
  return <p className="mt-8 text-center" role="status">Loading your path…</p>;
}
