
from app.models import Exercise
from app.services import grading
from app.services.grading import grade, norm, osa

VOCAB = {"gato", "pato", "casa"}


def ex(payload):
    return Exercise(payload=payload)


def typed(accepted, kind="type_answer"):
    return ex({"kind": kind, "prompt": "p", "accepted": accepted})


def test_norm():
    assert norm("¿Dónde  está?") == "dónde está"
    assert norm("Dónde", keep_accents=False) == "donde"
    assert norm("It’s") == "it's"


def test_osa():
    assert osa("", "abc") == 3
    assert osa("ab", "ba") == 1
    assert osa("kitten", "sitting") == 3


def test_typed_exact_accent_typo_reject():
    e = typed(["adiós", "hasta luego"])
    assert grade(e, "Adiós.", VOCAB).flag is None
    v = grade(e, "adios", VOCAB)
    assert v.correct and v.flag == "accent"
    v = grade(e, "adioss", VOCAB)
    assert v.correct and v.flag == "typo"
    assert not grade(e, "hola", VOCAB).correct


def test_short_words_no_typo_tolerance():
    assert not grade(typed(["sol"]), "sal", set()).correct


def test_collision_guard():
    e = typed(["gato"])
    assert not grade(e, "pato", VOCAB).correct
    assert grade(e, "gatp", VOCAB).flag == "typo"


def test_speak_and_listen_use_typed():
    assert grade(typed(["hola"], "listen_type"), "hola", VOCAB).correct
    assert grade(typed(["hola"], "speak"), "hola", VOCAB).correct


def test_choice_and_fill_blank():
    ch = [{"id": "a", "text": "uno"}, {"id": "b", "text": "dos"}]
    e = ex({"kind": "choice", "prompt": "p", "choices": ch, "correct_ids": ["b"]})
    assert grade(e, "b", VOCAB).correct
    v = grade(e, "a", VOCAB)
    assert not v.correct and v.correct_answer == "dos"
    f = ex({"kind": "fill_blank", "before": "x", "after": "y", "choices": ch, "correct_ids": ["a"]})
    assert grade(f, ["a"], VOCAB).correct


def test_translate_bank():
    e = ex({"kind": "translate_bank", "source_text": "s", "source_lang": "en", "target_lang": "es",
            "bank": ["la", "casa", "el"], "accepted": ["la casa"]})
    assert grade(e, ["La", "casa"], VOCAB).correct
    assert not grade(e, ["casa", "la"], VOCAB).correct


def test_match_pairs_threshold():
    e = ex({"kind": "match_pairs", "pairs": [["a", "b"]]})
    assert grade(e, {"mistakes": 2}, VOCAB).correct
    assert not grade(e, {"mistakes": 3}, VOCAB).correct
    assert not grade(e, {}, VOCAB).correct


def test_every_seed_kind_has_grader():
    for k in ("choice", "fill_blank", "translate_bank", "type_answer", "listen_type", "speak", "match_pairs"):
        assert k in grading.GRADERS
