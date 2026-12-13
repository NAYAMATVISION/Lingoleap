import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

from app.core.config import settings
from app.schemas.exercise import parse_payload


@dataclass
class Verdict:
    correct: bool
    correct_answer: str
    flag: str | None = None  # "typo" | "accent" | None


_PUNCT = re.compile(r"[^\w\s']", re.UNICODE)


def norm(s: str, keep_accents: bool = True) -> str:
    s = unicodedata.normalize("NFKC", s).casefold().replace("’", "'")
    s = " ".join(_PUNCT.sub(" ", s).split())  # strips punctuation incl. inverted marks
    if not keep_accents:
        s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    return s


def osa(a: str, b: str) -> int:
    """Damerau-Levenshtein (optimal string alignment); a transposition is one edit."""
    la, lb = len(a), len(b)
    d = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        d[i][0] = i
    for j in range(lb + 1):
        d[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[la][lb]


GRADERS: dict[str, Callable] = {}


def grader(*kinds):
    def deco(fn):
        for k in kinds:
            GRADERS[k] = fn
        return fn
    return deco


def grade(ex, answer, vocab: set[str]) -> Verdict:
    p = parse_payload(ex.payload)
    return GRADERS[p.kind](p, answer, vocab)


@grader("choice", "fill_blank")
def grade_choice(p, ans, vocab):
    ok = set(ans if isinstance(ans, list) else [ans]) == set(p.correct_ids)
    text = ", ".join(c.text for c in p.choices if c.id in p.correct_ids)
    return Verdict(ok, text)


@grader("translate_bank")
def grade_bank(p, tokens, vocab):
    given = norm(" ".join(tokens))
    ok = any(given == norm(a) for a in p.accepted)
    return Verdict(ok, p.accepted[0])


@grader("type_answer", "listen_type", "speak")
def grade_typed(p, ans, vocab):
    g, g_flat = norm(ans), norm(ans, keep_accents=False)
    for a in p.accepted:
        if g == norm(a):
            return Verdict(True, a)
    for a in p.accepted:
        if g_flat == norm(a, keep_accents=False):
            return Verdict(True, a, "accent")
    if g not in vocab and g_flat not in vocab:  # collision guard: a real other word is wrong
        for a in p.accepted:
            n = norm(a, keep_accents=False)  # accent-blind so 'adioss' still matches 'adiós'
            tol = 0 if len(n) < 4 else 1 if len(n) < 12 else 2
            if tol and osa(g_flat, n) <= tol:
                return Verdict(True, a, "typo")
    return Verdict(False, p.accepted[0])


@grader("match_pairs")
def grade_match(p, ans, vocab):  # client validates taps; server caps mistakes
    return Verdict(int(ans.get("mistakes", 99) if isinstance(ans, dict) else 99) < settings.match_mistakes_per_heart, "")
