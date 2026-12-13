import type { HintWord } from "@/lib/api";

/** Accent- and case-blind key, so "Adios" finds "adiós". */
export const hintKey = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();

export type Piece = { text: string; hint?: HintWord };
const MAX_WORDS = 3;   // longest vocabulary phrase, e.g. "por favor", "buenos días"
const edges = /^[^\p{L}]+|[^\p{L}]+$/gu;

/** Splits text into plain pieces and pieces that match course vocabulary (longest phrase first). */
export function tokenize(text: string, hints: Map<string, HintWord>): Piece[] {
  const parts = text.split(/(\s+)/);           // words and the whitespace between them, both kept
  const out: Piece[] = [];
  for (let i = 0; i < parts.length;) {
    if (/^\s*$/.test(parts[i])) { out.push({ text: parts[i] }); i++; continue; }
    let hit: { len: number; hint: HintWord } | null = null;
    for (let n = MAX_WORDS; n >= 1 && !hit; n--) {
      const len = 2 * n - 1;                    // n words plus the n-1 gaps between them
      if (i + len > parts.length) continue;
      const slice = parts.slice(i, i + len).join("");
      const h = hints.get(hintKey(slice.replace(edges, "")));
      if (h) hit = { len, hint: h };
    }
    if (hit) { out.push({ text: parts.slice(i, i + hit.len).join(""), hint: hit.hint }); i += hit.len; }
    else { out.push({ text: parts[i] }); i++; }
  }
  return out;
}
