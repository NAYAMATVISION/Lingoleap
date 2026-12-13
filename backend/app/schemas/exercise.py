from random import Random
from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter


class Choice(BaseModel):
    id: str
    text: str
    image: str | None = None


class ChoicePayload(BaseModel):
    kind: Literal["choice"]
    prompt: str
    choices: list[Choice]
    correct_ids: list[str]


class TranslateBankPayload(BaseModel):
    kind: Literal["translate_bank"]
    source_text: str
    source_lang: str
    target_lang: str
    bank: list[str]          # correct tokens + distractors, shuffled at serve time
    accepted: list[str]      # full accepted sentences


class MatchPairsPayload(BaseModel):
    kind: Literal["match_pairs"]
    pairs: list[tuple[str, str]]   # (native, target)


class FillBlankPayload(BaseModel):
    kind: Literal["fill_blank"]
    before: str
    after: str               # sentence = before + ____ + after
    choices: list[Choice]
    correct_ids: list[str]
    hint: str | None = None  # English meaning of the whole sentence


class TypeAnswerPayload(BaseModel):
    kind: Literal["type_answer", "listen_type"]
    prompt: str
    accepted: list[str]
    audio_text: str | None = None


class SpeakPayload(BaseModel):
    kind: Literal["speak"]
    prompt: str
    accepted: list[str]
    audio_text: str | None = None


ExercisePayload = Annotated[
    ChoicePayload | TranslateBankPayload | MatchPairsPayload | FillBlankPayload
    | TypeAnswerPayload | SpeakPayload,
    Field(discriminator="kind"),
]
ExerciseAdapter = TypeAdapter(ExercisePayload)


def parse_payload(data: dict):
    return ExerciseAdapter.validate_python(data)


def to_public(p, rng: Random) -> dict:
    """Strip solutions before anything leaves the server."""
    d = p.model_dump()
    for secret in ("correct_ids", "accepted"):
        d.pop(secret, None)
    if p.kind == "translate_bank":
        rng.shuffle(d["bank"])
    if p.kind == "match_pairs":
        left = [a for a, _ in p.pairs]
        right = [b for _, b in p.pairs]
        rng.shuffle(left)
        rng.shuffle(right)
        # pairs stay visible: it is vocabulary the learner sees anyway (dossier 7.3 trust note)
        d = {"kind": "match_pairs", "left": left, "right": right, "pairs": [list(x) for x in p.pairs]}
    return d
