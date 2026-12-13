"use client";
import Link from "next/link";
import { useState } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ApiError } from "@/lib/api";

export default function Page() {
  const [password, setPassword] = useState(""), [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null), [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const token = new URLSearchParams(window.location.search).get("token") ?? "";
    setBusy(true); setError(null);
    try { await api.post("/auth/reset", { token, new_password: password }); setDone(true); }
    catch (err) { setError((err as ApiError).message || "Something went wrong. Try again."); }
    setBusy(false);
  }

  return (
    <main className="mx-auto grid min-h-screen max-w-[420px] content-center gap-4 p-4">
      <div className="text-center"><Mascot size={96} /><h1 className="text-3xl font-black">Choose a new password</h1></div>
      {done ? (
        <div className="card grid gap-3" role="status">
          <p className="font-extrabold">Password changed.</p>
          <Link className="btn3d block text-center" href="/login">Log in</Link>
        </div>
      ) : (
        <form onSubmit={submit} className="card grid gap-3" aria-label="New password">
          <input aria-label="New password" type="password" placeholder="New password (8+ characters)" autoComplete="new-password" required className="card !py-2" value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <p role="alert" className="font-extrabold" style={{ color: "var(--red)" }}>{error}</p>}
          <Button3D type="submit" disabled={busy || password.length < 8}>{busy ? "Please wait…" : "Change password"}</Button3D>
          <Link className="text-center text-sm font-bold underline" href="/forgot">Need a new link?</Link>
        </form>
      )}
    </main>
  );
}
