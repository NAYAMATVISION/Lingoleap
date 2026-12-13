"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ApiError } from "@/lib/api";
import { useMe } from "@/hooks/useStats";

type Clock = { enabled: true; offset_s: number; now: string; local_date: string };
type Learner = { id: number; username: string; display_name: string };

/** Demo tools: time machine, reset and profile switcher. Renders nothing unless the backend runs with DEV_TOOLS=1. */
export function DevPanel() {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const me = useMe().data;
  const status = useQuery<Clock, ApiError>({ queryKey: ["dev-status"], queryFn: () => api.get<Clock>("/dev/status"), retry: false, staleTime: Infinity });
  const learners = useQuery<Learner[], ApiError>({ queryKey: ["learners"], queryFn: () => api.get<Learner[]>("/session/learners"), enabled: open });

  // Everything on screen depends on the learner or the clock, so refetch all of it after any change.
  const refresh = () => { qc.invalidateQueries(); };
  const run = useMutation<unknown, ApiError, () => Promise<unknown>>({
    mutationFn: (fn) => fn(),
    onSuccess: (_d, _v) => refresh(),
  });
  if (!status.data) return null;

  const days = Math.round(status.data.offset_s / 86400 * 10) / 10;
  const go = (d: number) => run.mutate(() => api.post("/dev/time-travel", { days: d }));
  return (
    <div className="dev-panel">
      {open && (
        <div className="card dev-card" role="dialog" aria-label="Developer tools">
          <p className="font-black">Time machine</p>
          <p className="text-sm" style={{ color: "var(--muted)" }} data-testid="dev-date">
            {status.data.local_date} (+{days} days)
          </p>
          <div className="mt-2 flex gap-2">
            <Button3D variant="secondary" className="flex-1 !px-2 !py-2" disabled={run.isPending} onClick={() => go(1)}>+1 day</Button3D>
            <Button3D variant="secondary" className="flex-1 !px-2 !py-2" disabled={run.isPending} onClick={() => go(3)}>+3 days</Button3D>
          </div>
          <p className="mt-4 font-black">Learner</p>
          <select className="card mt-1 w-full !py-2 font-extrabold" aria-label="Switch learner" value={me?.username ?? ""}
            onChange={(e) => { const username = e.target.value; run.mutate(() => api.post("/session/bootstrap", { username })); }}>
            {(learners.data ?? (me ? [{ id: me.id, username: me.username, display_name: me.display_name }] : [])).map((l) => (
              <option key={l.id} value={l.username}>{l.display_name}</option>
            ))}
          </select>
          <Button3D variant="danger" className="mt-3 w-full !py-2"
            disabled={run.isPending} onClick={() => window.confirm("Reset this learner to brand new?") && run.mutate(() => api.post("/dev/reset"))}>
            Reset learner
          </Button3D>
          {run.error && <p role="alert" className="mt-2 text-sm" style={{ color: "var(--bad-fg)" }}>{run.error.message}</p>}
        </div>
      )}
      <button className="dev-fab" aria-expanded={open} aria-label="Developer tools" onClick={() => setOpen(!open)}>🛠</button>
    </div>
  );
}
