"use client";
import { useEffect, useState } from "react";

/** Registers the service worker (production only) and shows a banner while the device has no connection. */
export function PwaSupport() {
  const [online, setOnline] = useState(true);
  useEffect(() => {
    if (process.env.NODE_ENV === "production" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});   // the app works fine without it
    }
    const sync = () => setOnline(navigator.onLine);
    sync();
    window.addEventListener("online", sync); window.addEventListener("offline", sync);
    return () => { window.removeEventListener("online", sync); window.removeEventListener("offline", sync); };
  }, []);
  if (online) return null;
  return <div role="alert" className="offline-bar">You are offline. Answers are checked on the server, so reconnect to continue.</div>;
}

type InstallEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };

/** "Install app" button for Settings. Shown only when the browser offers installation. */
export function InstallApp() {
  const [evt, setEvt] = useState<InstallEvent | null>(null);
  const [done, setDone] = useState(false);
  useEffect(() => {
    const onPrompt = (e: Event) => { e.preventDefault(); setEvt(e as InstallEvent); };
    const onInstalled = () => { setDone(true); setEvt(null); };
    window.addEventListener("beforeinstallprompt", onPrompt); window.addEventListener("appinstalled", onInstalled);
    return () => { window.removeEventListener("beforeinstallprompt", onPrompt); window.removeEventListener("appinstalled", onInstalled); };
  }, []);
  if (done) return <p className="card" role="status">LingoLeap is installed.</p>;
  if (!evt) return null;
  return (
    <div className="card flex items-center justify-between gap-4">
      <span className="font-black">Install LingoLeap on this device</span>
      <button type="button" className="btn3d" onClick={() => { void evt.prompt().then(() => evt.userChoice).then(() => setEvt(null)); }}>Install</button>
    </div>
  );
}
