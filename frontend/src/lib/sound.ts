// Synthesized sounds (no audio files). Settings come from /me; the lesson player calls configure() once.
let ctx: AudioContext | null = null;
const cfg = { sound: true, haptics: true };
export const configure = (s: { sound_on?: boolean; haptics_on?: boolean } | undefined) => {
  if (s) { cfg.sound = s.sound_on ?? true; cfg.haptics = s.haptics_on ?? true; }
};

function tone(f: number, t: number, d: number, type: OscillatorType = "triangle", g = 0.12) {
  try {
    ctx ??= new AudioContext();
    if (ctx.state === "suspended") void ctx.resume();
    const o = ctx.createOscillator(), v = ctx.createGain(), t0 = ctx.currentTime + t;
    o.type = type; o.frequency.setValueAtTime(f, t0);
    v.gain.setValueAtTime(g, t0); v.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
    o.connect(v).connect(ctx.destination); o.start(t0); o.stop(t0 + d);
  } catch { /* no audio available: stay silent */ }
}
const on = () => cfg.sound;

export const sfx = {
  correct: () => on() && [[659, 0], [880, .09], [1319, .18]].forEach(([f, t]) => tone(f, t, .22)),
  wrong: () => on() && (tone(220, 0, .28, "sawtooth", .08), tone(165, .1, .3, "sawtooth", .08)),
  finish: () => on() && [523, 659, 784, 1047].forEach((f, i) => tone(f, i * .11, .3)),
  tap: () => on() && tone(520, 0, .06, "square", .05),
};
export const haptic = (ms = 12) => { if (cfg.haptics) navigator.vibrate?.(ms); };
