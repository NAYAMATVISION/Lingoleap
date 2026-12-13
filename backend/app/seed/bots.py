from random import Random

NAMES = ["Luna", "Mateo", "Zoe", "Hugo", "Iris", "Leo", "Nora", "Omar", "Pia", "Quinn",
         "Rosa", "Sam", "Tara", "Uma", "Vic", "Wen", "Xavi", "Yara", "Zane", "Ana",
         "Beto", "Cleo", "Dani", "Eli", "Fay", "Gus", "Hana", "Ivo", "Jun"]


def bot_specs(n: int = 29) -> list[dict]:
    """Deterministic bots: username, display name and this week's XP."""
    rng = Random(2024)
    return [{"username": f"bot_{i + 1:02d}", "display_name": NAMES[i % len(NAMES)],
             "weekly_xp": rng.randint(20, 400)} for i in range(n)]
