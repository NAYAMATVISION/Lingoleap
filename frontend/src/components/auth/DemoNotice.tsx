"use client";
import { useEffect, useState } from "react";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ApiError } from "@/lib/api";

type Demo = { enabled: boolean; username?: string; password?: string; repo_url?: string };

/** Shown on /login and /register of the public demo: the shared test account and the free-server warning. */
export function DemoNotice({ next }: { next: () => string }) {
  const [demo, setDemo] = useState<Demo | null>(null), [busy, setBusy] = useState(false), [error, setError] = useState<string | null>(null);
  useEffect(() => { api.get<Demo>("/auth/demo").then(setDemo).catch(() => setDemo(null)); }, []);
  if (!demo?.enabled) return null;

  async function useDemo() {
    setBusy(true); setError(null);
    try {
      await api.post("/auth/login", { username: demo!.username, password: demo!.password });
      window.location.assign(next());
    } catch (err) { setError((err as ApiError).message || "Could not log in."); setBusy(false); }
  }

  return (
    <aside className="card grid gap-3" aria-label="Demo information" style={{ borderColor: "var(--blue)" }}>
      <p className="font-black">Just looking around?</p>
      <p>
        Use the shared test account: username <strong>{demo.username}</strong>, password <strong>{demo.password}</strong>. Or create your own account and try every feature.
        The test account can restart its progress, but its name, email and password are locked.
      </p>
      <Button3D variant="secondary" disabled={busy} onClick={useDemo}>{busy ? "Please wait…" : "Use the demo account"}</Button3D>
      {error && <p role="alert" className="font-extrabold" style={{ color: "var(--red)" }}>{error}</p>}
      <p className="text-sm" style={{ color: "var(--muted)" }}>
        <strong>Heads up:</strong> this demo runs on a free server without a disk. It sleeps when idle (the first load can take up to a minute), and{" "}
        <strong>every account and all progress are erased whenever it restarts</strong>. The demo account is re-created automatically; accounts you create are not.{" "}
        {demo.repo_url ? <>Details are in the <a className="underline" href={demo.repo_url} target="_blank" rel="noreferrer">README</a> (section &ldquo;Demo data&rdquo;).</> : <>Details are in the README (section &ldquo;Demo data&rdquo;).</>}
      </p>
    </aside>
  );
}
