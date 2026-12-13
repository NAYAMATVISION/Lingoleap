"""Turns hand-written vocabulary into complete lessons. Pure Python: no DB, no pydantic."""
from dataclasses import dataclass

ARTICLES = {"el", "la", "los", "las", "un", "una"}
RECIPE = ["choice", "choice", "match_pairs", "translate_bank", "fill_blank",
          "choice", "translate_bank", "type_answer", "match_pairs", "translate_bank"]  # warm-up -> hard


@dataclass
class C:
    lemma: str
    translation: str
    pos: str | None = None


@dataclass
class SkillContent:
    concepts: list[C]
    sentences: list[tuple[str, str]]  # (English, Spanish), no punctuation


def key(c: C) -> str:
    return c.lemma.split()[-1].lower()


def pick_sentence_with(c, sentences, rng):
    k = key(c)
    hits = [s for s in sentences if k in [t.lower() for t in s[1].split()]]
    return rng.choice(hits or sentences)


def vocab_tokens(pool, exclude) -> list[str]:
    ex = {t.lower() for t in exclude}
    return sorted({w.lower() for c in pool for w in c.lemma.split()} - ex)


def concepts_in(tgt: str, pool) -> list[str]:
    words = {t.lower() for t in tgt.split()}
    return [c.lemma for c in pool if key(c) in words]


def variants(tgt: str) -> list[str]:
    out = []
    for v in (tgt, tgt.lower(), tgt[:1].upper() + tgt[1:].lower()):
        if v not in out:
            out.append(v)
    return out


def accepted_for(c: C) -> list[str]:
    parts = c.lemma.split()
    out = [c.lemma]
    if len(parts) > 1 and parts[0].lower() in ARTICLES:
        out.append(" ".join(parts[1:]))
    return out


def make_choice(c, pool, sentences, level, rng):
    wrong = rng.sample([x for x in pool if x.lemma != c.lemma], 3 if level > 1 else 2)
    opts = [c] + wrong
    rng.shuffle(opts)
    ch = [{"id": "abcd"[i], "text": o.lemma} for i, o in enumerate(opts)]
    return {"payload": {"kind": "choice", "prompt": f'Which one of these is "{c.translation}"?',
                        "choices": ch, "correct_ids": [x["id"] for x in ch if x["text"] == c.lemma]},
            "concepts": [c.lemma], "difficulty": level,
            "explanation": f'"{c.lemma}" means "{c.translation}".'}


def make_bank(c, pool, sentences, level, rng):
    src, tgt = pick_sentence_with(c, sentences, rng)
    toks = tgt.split()
    bank = toks + rng.sample(vocab_tokens(pool, toks), 3)
    return {"payload": {"kind": "translate_bank", "source_text": src, "source_lang": "en",
                        "target_lang": "es", "bank": bank, "accepted": variants(tgt)},
            "concepts": concepts_in(tgt, pool), "difficulty": level}


def make_pairs(c, pool, sentences, level, rng):
    five = rng.sample(pool, 5)
    return {"payload": {"kind": "match_pairs", "pairs": [[x.translation, x.lemma] for x in five]},
            "concepts": [x.lemma for x in five], "difficulty": level}


def make_fill(c, pool, sentences, level, rng):
    src, tgt = pick_sentence_with(c, sentences, rng)
    words = tgt.split()
    idx = next((i for i, w in enumerate(words) if w.lower() == key(c)), len(words) - 1)
    ans = words[idx]
    fix = (lambda w: w.capitalize()) if idx == 0 else (lambda w: w)
    opts = [ans] + [fix(w) for w in rng.sample(vocab_tokens(pool, [ans]), 2)]
    rng.shuffle(opts)
    ch = [{"id": "abcd"[i], "text": o} for i, o in enumerate(opts)]
    before = " ".join(words[:idx]) + (" " if idx else "")
    after = (" " if idx < len(words) - 1 else "") + " ".join(words[idx + 1:])
    return {"payload": {"kind": "fill_blank", "before": before, "after": after, "choices": ch,
                        "correct_ids": [x["id"] for x in ch if x["text"] == ans], "hint": src},
            "concepts": concepts_in(tgt, pool), "difficulty": level}


def make_type(c, pool, sentences, level, rng):
    return {"payload": {"kind": "type_answer", "prompt": f'Type "{c.translation}" in Spanish',
                        "accepted": accepted_for(c)},
            "concepts": [c.lemma], "difficulty": level}


def make_listen(c, pool, sentences, level, rng):
    return {"payload": {"kind": "listen_type", "prompt": "Type what you hear",
                        "accepted": accepted_for(c), "audio_text": c.lemma},
            "concepts": [c.lemma], "difficulty": level}


def make_speak(c, pool, sentences, level, rng):
    return {"payload": {"kind": "speak", "prompt": f'Say "{c.translation}" in Spanish',
                        "accepted": accepted_for(c), "audio_text": c.lemma},
            "concepts": [c.lemma], "difficulty": level}


MAKERS = {"speak": make_speak, "choice": make_choice, "translate_bank": make_bank, "match_pairs": make_pairs,
          "fill_blank": make_fill, "type_answer": make_type, "listen_type": make_listen}


def lesson_exercises(skill, level, k, rng) -> list[dict]:
    concepts, sentences = skill.concepts, skill.sentences
    n = len(concepts)
    start = (k * 3) % n  # sliding window so lessons differ
    focus = [concepts[(start + i) % n] for i in range(4)]
    recipe = list(RECIPE)
    if level >= 2:
        recipe[0] = "listen_type"
        recipe[7] = "speak"
    if level >= 3:
        recipe[1], recipe[5] = "type_answer", "type_answer"
    out = []
    for pos, kind in enumerate(recipe, 1):
        c = focus[pos % len(focus)]
        out.append(MAKERS[kind](c, concepts, sentences, level, rng) | {"position": pos, "kind": kind})
    return out
