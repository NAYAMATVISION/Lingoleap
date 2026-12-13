"use client";
import { useMemo, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button3D } from "@/components/ui/Button3D";
import { useToast } from "@/components/gamification/Toasts";
import { api, type ApiError, type Me } from "@/lib/api";
import { useMe } from "@/hooks/useStats";
import { COUNTRIES, timeZones } from "@/lib/countries";
import { InstallApp } from "@/components/ui/PwaSupport";

function Account({ me }: { me: Me }) {
  const toast = useToast();
  const qc = useQueryClient();
  const [cur, setCur] = useState(""), [next, setNext] = useState("");
  const [name, setName] = useState(me.display_name), [username, setUsername] = useState(me.username);
  const [email, setEmail] = useState(me.email ?? ""), [country, setCountry] = useState(me.country ?? ""), [tz, setTz] = useState(me.timezone);
  const [emailPw, setEmailPw] = useState(""), [danger, setDanger] = useState(""), [dangerPw, setDangerPw] = useState("");
  const logout = useMutation<unknown, ApiError>({
    mutationFn: () => api.post("/auth/logout"),
    onSettled: () => window.location.assign("/login"),   // full reload: no data of this account stays in memory
  });
  const change = useMutation<unknown, ApiError>({
    mutationFn: () => api.post("/auth/password", { current_password: cur, new_password: next }),
    onSuccess: () => { setCur(""); setNext(""); toast("Password changed"); },
    onError: (e) => toast(e.message),
  });
  const profile = useMutation<Me, ApiError>({
    mutationFn: () => api.patch<Me>("/me/account", {
      display_name: name, username, country, timezone: tz,
      ...(email.trim().toLowerCase() !== (me.email ?? "") ? { email, current_password: emailPw } : {}),
    }),
    onSuccess: (m) => { qc.setQueryData(["me"], m); qc.invalidateQueries({ queryKey: ["stats"] }); setEmailPw(""); toast("Profile saved"); },
    onError: (e) => toast(e.message),
  });
  const restart = useMutation<unknown, ApiError>({
    mutationFn: () => api.post("/me/restart", { password: dangerPw }),
    onSuccess: () => window.location.assign("/learn"),
    onError: (e) => toast(e.message),
  });
  const remove = useMutation<unknown, ApiError>({
    mutationFn: () => api.del("/me", { password: dangerPw }),
    onSuccess: () => window.location.assign("/register"),
    onError: (e) => toast(e.message),
  });
  const emailChanged = email.trim().toLowerCase() !== (me.email ?? "");
  const zones = useMemo(() => timeZones(), []);
  const hasAccount = me.email !== null;   // seeded learners (maya...) have no password, so no account to edit
  const editable = hasAccount && !me.is_demo;   // the shared demo login is locked
  return (
    <section aria-label="Account" className="grid gap-3">
      <h2 className="mt-4 text-xl font-black">Account</h2>
      <div className="card flex items-center justify-between gap-4">
        <span>Signed in as <strong>@{me.username}</strong></span>
        <Button3D variant="secondary" disabled={logout.isPending} onClick={() => logout.mutate()}>Log out</Button3D>
      </div>
      {hasAccount && me.is_demo && (
        <p className="card" role="note">This is the shared demo account, so its name, email and password are locked. You can restart its progress below, or <a className="underline font-bold" href="/register" onClick={(e) => { e.preventDefault(); api.post("/auth/logout").finally(() => window.location.assign("/register")); }}>create your own account</a> to try everything.</p>
      )}
      {editable && (<>
        <form className="card grid gap-3" aria-label="Profile" onSubmit={(e) => { e.preventDefault(); profile.mutate(); }}>
          <p className="font-black">Profile</p>
          <input aria-label="Display name" placeholder="Display name" maxLength={40} className="card !py-2" value={name} onChange={(e) => setName(e.target.value)} />
          <input aria-label="Username" placeholder="Username" autoCapitalize="none" spellCheck={false} className="card !py-2" value={username} onChange={(e) => setUsername(e.target.value)} />
          <input aria-label="Email" type="email" placeholder="Email" autoComplete="email" className="card !py-2" value={email} onChange={(e) => setEmail(e.target.value)} />
          {emailChanged && <input aria-label="Current password (to change email)" type="password" placeholder="Current password (needed to change email)" autoComplete="current-password" className="card !py-2" value={emailPw} onChange={(e) => setEmailPw(e.target.value)} />}
          <select aria-label="Country" className="card !py-2" value={country} onChange={(e) => setCountry(e.target.value)}>
            <option value="">Country (not set)</option>
            {COUNTRIES.map(([c, n]) => <option key={c} value={c}>{n}</option>)}
          </select>
          <select aria-label="Time zone" className="card !py-2" value={tz} onChange={(e) => setTz(e.target.value)}>
            {(zones.includes(tz) ? zones : [tz, ...zones]).map((z) => <option key={z} value={z}>{z}</option>)}
          </select>
          <p className="text-sm" style={{ color: "var(--muted)" }}>Your time zone decides when your day (and streak) ends.</p>
          <Button3D type="submit" disabled={profile.isPending || !name.trim() || !username || !email || (emailChanged && !emailPw)}>Save profile</Button3D>
        </form>
        <form className="card grid gap-3" onSubmit={(e) => { e.preventDefault(); change.mutate(); }}>
          <p className="font-black">Change password</p>
          <input type="password" autoComplete="current-password" aria-label="Current password" placeholder="Current password" className="card !py-2" value={cur} onChange={(e) => setCur(e.target.value)} />
          <input type="password" autoComplete="new-password" aria-label="New password" placeholder="New password (8+ characters)" className="card !py-2" value={next} onChange={(e) => setNext(e.target.value)} />
          <Button3D type="submit" disabled={change.isPending || !cur || next.length < 8}>Change password</Button3D>
        </form>
      </>)}
      {hasAccount && (
      <div className="card grid gap-3" role="group" aria-label="Danger zone" style={{ borderColor: "var(--red)" }}>
          <p className="font-black" style={{ color: "var(--red)" }}>Danger zone</p>
          <p className="text-sm" style={{ color: "var(--muted)" }}>Both actions need your password. They cannot be undone.</p>
          <input type="password" autoComplete="current-password" aria-label="Password to confirm" placeholder="Your password" className="card !py-2" value={dangerPw} onChange={(e) => setDangerPw(e.target.value)} />
          <Button3D variant="danger" disabled={!dangerPw || restart.isPending}
            onClick={() => window.confirm("Restart from zero? XP, streak, gems, hearts and all lesson progress are erased. Your login stays.") && restart.mutate()}>
            Restart my progress
          </Button3D>
          {!me.is_demo && (<>
          <input aria-label="Type DELETE to delete your account" placeholder="Type DELETE to enable account deletion" className="card !py-2" value={danger} onChange={(e) => setDanger(e.target.value)} />
          <Button3D variant="danger" disabled={!dangerPw || danger !== "DELETE" || remove.isPending}
            onClick={() => window.confirm("Delete your account and all of its data forever?") && remove.mutate()}>
            Delete my account
          </Button3D>
          </>)}
        </div>
      )}
    </section>
  );
}

type Patch = Partial<Me["settings"]> & { daily_goal_xp?: number };
const Row = ({ label, children }: { label: string; children: React.ReactNode }) => (
  <div className="card flex items-center justify-between gap-4"><span className="font-black">{label}</span>{children}</div>
);

export default function Page() {
  const qc = useQueryClient();
  const toast = useToast();
  const me = useMe();
  const save = useMutation<Me, ApiError, Patch>({
    mutationFn: (p) => api.patch<Me>("/me/settings", p),
    onSuccess: (m) => { qc.setQueryData(["me"], m); qc.invalidateQueries({ queryKey: ["stats"] }); toast("Saved"); },
    onError: (e) => toast(e.message),
  });
  if (!me.data) return <p className="card mt-8 text-center">{me.isError ? "Can't load your settings." : "Loading…"}</p>;
  const m = me.data, s = m.settings;
  const toggle = (label: string, key: "sound_on" | "haptics_on" | "reduce_motion" | "speaking_on") => (
    <Row label={label}>
      <input type="checkbox" role="switch" className="h-6 w-6" aria-label={label} checked={s[key]} disabled={save.isPending} onChange={(e) => save.mutate({ [key]: e.target.checked } as Patch)} />
    </Row>
  );
  return (
    <div className="mx-auto grid max-w-[600px] gap-3 py-4">
      <h1 className="text-3xl font-black">Settings</h1>
      <Row label="Daily goal">
        <select aria-label="Daily goal" className="card !py-2 font-extrabold" value={m.daily_goal_xp} disabled={save.isPending}
          onChange={(e) => save.mutate({ daily_goal_xp: Number(e.target.value) })}>
          {[10, 20, 30, 50].map((g) => <option key={g} value={g}>{g} XP</option>)}
        </select>
      </Row>
      <Row label="Theme">
        <select aria-label="Theme" className="card !py-2 font-extrabold" value={s.theme} disabled={save.isPending} onChange={(e) => save.mutate({ theme: e.target.value })}>
          <option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option>
        </select>
      </Row>
      {toggle("Sound effects", "sound_on")}
      {toggle("Haptics", "haptics_on")}
      {toggle("Reduce motion", "reduce_motion")}
      {toggle("Speaking exercises", "speaking_on")}
      <Account key={m.username + m.email} me={m} />
      <InstallApp />
      <h2 className="mt-4 text-xl font-black">Coming soon</h2>
      <div className="grid gap-3 sm:grid-cols-3">
        {[["⭐", "Super"], ["👫", "Friends"], ["🌍", "More languages"]].map(([i, t]) => (
          <div key={t} className="card text-center" style={{ opacity: 0.8 }}><p aria-hidden className="text-3xl">{i}</p><p className="font-black">{t}</p><p className="text-sm" style={{ color: "var(--muted)" }}>Coming soon</p></div>
        ))}
      </div>
    </div>
  );
}
