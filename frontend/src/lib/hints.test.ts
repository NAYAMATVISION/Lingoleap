import { describe, expect, it } from "vitest";
import { hintKey, tokenize } from "./hints";

const word = (lemma: string, translation: string) => [hintKey(lemma), { lemma, translation, pos: null }] as const;
const hints = new Map([word("hola", "hello"), word("buenos días", "good morning"), word("adiós", "goodbye")]);

describe("tap-to-translate tokenizer", () => {
  it("is accent and case blind", () => { expect(hintKey("Adiós")).toBe("adios"); });
  it("matches single words and keeps punctuation", () => {
    const p = tokenize("Hola, amigo", hints);
    expect(p.find((x) => x.hint)?.text).toBe("Hola,");
    expect(p.map((x) => x.text).join("")).toBe("Hola, amigo");
  });
  it("prefers the longest phrase", () => {
    const p = tokenize("buenos días", hints).filter((x) => x.hint);
    expect(p).toHaveLength(1);
    expect(p[0].hint?.translation).toBe("good morning");
  });
  it("leaves unknown words plain and never loses text", () => {
    const text = "Yo adiós  tú";
    const p = tokenize(text, hints);
    expect(p.map((x) => x.text).join("")).toBe(text);
    expect(p.filter((x) => x.hint).map((x) => x.text)).toEqual(["adiós"]);
  });
});
