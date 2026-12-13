"use client";
import Link from "next/link";
import { useState } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import { Button3D } from "@/components/ui/Button3D";
import { api, type ApiError } from "@/lib/api";
import { COUNTRIES } from "@/lib/countries";
import { DemoNotice } from "./DemoNotice";

/** Only same-site paths: stops "?next=https://evil.example" from becoming an open redirect. */
function safeNext(): string {
  const n = new URLSearchParams(window.location.search).get("next");
  return n && n.startsWith("/") && !n.startsWith("//") && !n.startsWith("/\\") ? n : "/learn";
}

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const reg = mode === "register";
  const [username, setUsername] = useState(""), [password, setPassword] = useState(""), [name, setName] = useState("");
  const [email, setEmail] = useState(""), [country, setCountry] = useState("");
  const [error, setError] = useState<string | null>(null), [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      if (reg) await api.post("/auth/register", { username, password, email, country: country || undefined, display_name: name || undefined, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone });
      else await api.post("/auth/login", { username, password });
      window.location.assign(safeNext());   // full load: clean cache, fresh theme and stats for this account
    } catch (err) {
      setError((err as ApiError).message || "Something went wrong. Try again.");
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto grid min-h-screen max-w-[420px] content-center gap-4 p-4">
      <div className="text-center"><Mascot size={96} /><h1 className="text-3xl font-black">{reg ? "Create your profile" : "Welcome back"}</h1></div>
      <form onSubmit={submit} className="card grid gap-3" aria-label={reg ? "Sign up" : "Log in"}>
        {reg && <input aria-label="Display name" placeholder="Your name (optional)" maxLength={40} autoComplete="name" className="card !py-2" value={name} onChange={(e) => setName(e.target.value)} />}
        <input aria-label={reg ? "Username" : "Username or email"} placeholder={reg ? "Username" : "Username or email"} autoComplete="username" autoCapitalize="none" spellCheck={false} required className="card !py-2" value={username} onChange={(e) => setUsername(e.target.value)} />
        {reg && <input aria-label="Email" type="email" placeholder="Email (used to reset your password)" autoComplete="email" required className="card !py-2" value={email} onChange={(e) => setEmail(e.target.value)} />}
        {reg && (
          <select aria-label="Country" className="card !py-2" value={country} onChange={(e) => setCountry(e.target.value)}>
            <option value="">Country (optional)</option>
            {COUNTRIES.map(([c, n]) => <option key={c} value={c}>{n}</option>)}
          </select>
        )}
        <input aria-label="Password" type="password" placeholder={reg ? "Password (8+ characters)" : "Password"} autoComplete={reg ? "new-password" : "current-password"} required className="card !py-2" value={password} onChange={(e) => setPassword(e.target.value)} />
        {reg && <p className="text-sm" style={{ color: "var(--muted)" }}>Username: 3–20 letters, numbers or underscores. We only use your email to reset your password.</p>}
        {error && <p role="alert" className="font-extrabold" style={{ color: "var(--red)" }}>{error}</p>}
        <Button3D type="submit" disabled={busy || !username || !password || (reg && !email)}>{busy ? "Please wait…" : reg ? "Create account" : "Log in"}</Button3D>
        {!reg && <Link className="text-center text-sm font-bold underline" href="/forgot">Forgot your password?</Link>}
      </form>
      <DemoNotice next={safeNext} />
      <p className="text-center font-bold">
        {reg ? <>Already learning? <Link className="underline" href="/login">Log in</Link></> : <>New here? <Link className="underline" href="/register">Create a profile</Link></>}
      </p>
    </main>
  );
}
