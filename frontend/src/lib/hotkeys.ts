import { useEffect, useRef } from "react";

/**
 * Key -> handler map ("Enter", "1".."4"). Handlers always see the latest render. Ignored: key repeat, modifier combos,
 * and digits typed into a text field. Enter on a .btn3d / link is left to the browser, so it can't fire twice.
 */
export function useHotkeys(map: Record<string, () => void>, enabled = true) {
  const ref = useRef(map);
  ref.current = map;
  useEffect(() => {
    if (!enabled) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
      const fn = ref.current[e.key];
      if (!fn) return;
      const t = e.target as HTMLElement | null;
      const typing = !!t && (t.tagName === "TEXTAREA" || t.tagName === "INPUT");
      if (typing && e.key !== "Enter") return;
      if (typing && e.shiftKey) return;                       // Shift+Enter = newline
      if (e.key === "Enter" && t?.closest(".btn3d, a, .hint-word")) return;
      e.preventDefault();
      fn();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [enabled]);
}
