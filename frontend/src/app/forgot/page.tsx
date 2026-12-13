"use client";
import Link from "next/link";
import { useState } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ApiError } from "@/lib/api";

export default function Page() {
  const [email, setEmail] = useState(""), [sent, setSent] = useState(false);
  const [error, setError] = useState<string | null>(null), [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try { await api.post("/auth/forgot", { email }); setSent(true); }
    catch (err) { setError((err as ApiError).message || "Something went wrong. Try again."); }
    setBusy(false);
  }

  return (
    <main className="mx-auto grid min-h-screen max-w-[420px] content-center gap-4 p-4">
      <div className="text-center"><Mascot size={96} /><h1 className="text-3xl font-black">Forgot your password?</h1></div>
      {sent ? (
        <div className="card grid gap-3" role="status">
          <p className="font-extrabold">Check your inbox.</p>
          <p>If an account uses <strong>{email}</strong>, we sent a link to choose a new password. It works for one hour.</p>
        </div>
      ) : (
        <form onSubmit={submit} className="card grid gap-3" aria-label="Reset password">
          <p>Enter the email you signed up with and we will send you a reset link.</p>
          <input aria-label="Email" type="email" placeholder="Email" autoComplete="email" required className="card !py-2" value={email} onChange={(e) => setEmail(e.target.value)} />
          {error && <p role="alert" className="font-extrabold" style={{ color: "var(--red)" }}>{error}</p>}
          <Button3D type="submit" disabled={busy || !email}>{busy ? "Please wait…" : "Send reset link"}</Button3D>
        </form>
      )}
      <p className="text-center font-bold"><Link className="underline" href="/login">Back to log in</Link></p>
    </main>
  );
}
