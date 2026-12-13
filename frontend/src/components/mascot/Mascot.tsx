// "Pip" the axolotl: an original mascot drawn for LingoLeap. Moods are picked by lib/encourage.ts.
export type Mood = "happy" | "sad" | "cheer" | "wink" | "sleepy";
const ink = { stroke: "#33232B", strokeWidth: 4, strokeLinecap: "round" as const, fill: "none" };
export function Mascot({ size = 110, mood = "happy", className = "" }: { size?: number; mood?: Mood; className?: string }) {
  const gill = { stroke: "#E0527A", strokeWidth: 8, strokeLinecap: "round" as const, fill: "none" };
  return (
    <svg viewBox="0 0 120 120" width={size} height={size} className={className} role="img" aria-label="Pip the axolotl">
      {/* tail */}
      <path d="M76 100c18 6 32-2 34-18-9 8-20 7-30 2Z" fill="#FF8FAB" />
      {/* gills */}
      <path {...gill} d="M28 38 8 26M26 50 5 49M29 62 11 73M92 38l20-12M94 50l21-1M91 62l18 11" />
      {/* body, belly, feet */}
      <ellipse cx="60" cy="88" rx="26" ry="24" fill="#FFA8BE" />
      <ellipse cx="60" cy="93" rx="15" ry="15" fill="#FFE3E9" />
      <ellipse cx="45" cy="111" rx="11" ry="6" fill="#FF8FAB" />
      <ellipse cx="75" cy="111" rx="11" ry="6" fill="#FF8FAB" />
      {/* head */}
      <ellipse cx="60" cy="50" rx="39" ry="32" fill="#FFA8BE" />
      {mood === "cheer" ? <path {...ink} d="M38 49q7-10 14 0M68 49q7-10 14 0" />
        : mood === "sleepy" ? <path {...ink} d="M38 47h14M68 47h14" />
        : (
          <>
            <circle cx="45" cy="46" r="7" fill="#33232B" />
            <circle cx="47.5" cy="43.5" r="2.5" fill="#fff" />
          </>
        )}
      {mood === "wink" ? <path {...ink} d="M68 47q7-8 14 0" />
        : mood !== "cheer" && mood !== "sleepy" && (
          <>
            <circle cx="75" cy="46" r="7" fill="#33232B" />
            <circle cx="77.5" cy="43.5" r="2.5" fill="#fff" />
          </>
        )}
      <ellipse cx="33" cy="60" rx="6" ry="3.5" fill="#FF7096" />
      <ellipse cx="87" cy="60" rx="6" ry="3.5" fill="#FF7096" />
      {mood === "sad" ? <path d="M50 68q10-9 20 0" fill="none" stroke="#8C2F4B" strokeWidth="3.5" strokeLinecap="round" />
        : mood === "sleepy" ? <path d="M54 64h12" fill="none" stroke="#8C2F4B" strokeWidth="3.5" strokeLinecap="round" />
        : <path d="M49 60q11 15 22 0Z" fill="#8C2F4B" />}
      {mood === "cheer" && <path d="M100 18l3 8 8 3-8 3-3 8-3-8-8-3 8-3ZM16 14l2 5 5 2-5 2-2 5-2-5-5-2 5-2Z" fill="#FFC800" />}
      {mood === "sleepy" && <text x="92" y="22" fontSize="20" fontWeight="900" fill="#1CB0F6">z</text>}
    </svg>
  );
}
