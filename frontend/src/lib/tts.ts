// Browser speech: SpeechSynthesis to talk, SpeechRecognition to listen. Both may be missing.
export const ttsSupported = () => typeof window !== "undefined" && "speechSynthesis" in window;
// Pre-made clips (backend/scripts/make_audio.py) are used when present; otherwise the browser voice.
let clips: Promise<Record<string, string>> | null = null;
let playing: HTMLAudioElement | null = null;
export const say = async (text: string, lang = "es-ES", rate = 1) => {
  stopSaying();
  clips ??= fetch("/audio/manifest.json").then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
  const file = (await clips)?.[text];
  if (file) {
    playing = new Audio(`/audio/${file}`);
    playing.playbackRate = rate;
    try { await playing.play(); return; } catch { /* blocked or broken: fall back */ }
  }
  if (!ttsSupported()) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text); u.lang = lang; u.rate = rate;
  speechSynthesis.speak(u);
};
export const stopSaying = () => { playing?.pause(); if (ttsSupported()) speechSynthesis.cancel(); };

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export const recognitionCtor = (): any =>
  typeof window === "undefined" ? null : (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition ?? null;
export const recognitionSupported = () => recognitionCtor() != null;
