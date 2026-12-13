"""AI tutor: explain a wrong answer. Cached, rate-limited, with fallback."""
import hashlib
import time

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import NotFound, RateLimited
from app.models import Exercise, TutorCache
from app.schemas.exercise import parse_payload

# Rate limit: max 10 requests per minute per user
_RATE_LIMIT = 10
_RATE_WINDOW = 60  # seconds
_request_times: dict[int, list[float]] = {}


def _rate_limit(user_id: int) -> None:
    """Check and update rate limit. Raises RateLimited if limited."""
    now = time.time()
    times = _request_times.get(user_id, [])
    times = [t for t in times if now - t < _RATE_WINDOW]
    if len(times) >= _RATE_LIMIT:
        raise RateLimited("Rate limit exceeded")
    times.append(now)
    _request_times[user_id] = times


def _cache_key(exercise_id: int, wrong_answer: str) -> str:
    """Generate SHA1 cache key from exercise_id and normalized wrong answer."""
    normalized = wrong_answer.strip().lower()
    raw = f"{exercise_id}|{normalized}"
    return hashlib.sha1(raw.encode()).hexdigest()


def _fallback_explanation() -> str:
    """Fixed fallback text when AI is unavailable."""
    return (
        "The correct answer will become clearer with more practice. "
        "Try again and you'll get it right."
    )


def _extract_exercise_info(ex: Exercise) -> tuple[str, str]:
    """Extract the exercise prompt and correct answer from an Exercise."""
    p = parse_payload(ex.payload)
    # Get the prompt/text shown to the user
    prompt = ""
    correct_answer = ""
    if p.kind == "choice":
        prompt = p.prompt
        # Get the text of the correct choice
        correct_choice = next(c for c in p.choices if c.id in p.correct_ids)
        correct_answer = correct_choice.text
    elif p.kind == "translate_bank":
        prompt = p.source_text
        correct_answer = p.accepted[0]
    elif p.kind == "match_pairs":
        # For match_pairs, show the pairs
        prompt = "Match the pairs"
        correct_answer = "; ".join(f"{a} = {b}" for a, b in p.pairs)
    elif p.kind == "fill_blank":
        prompt = f"{p.before} ____ {p.after}"
        correct_choice = next(c for c in p.choices if c.id in p.correct_ids)
        correct_answer = correct_choice.text
    elif p.kind in ("type_answer", "listen_type", "speak"):
        prompt = p.prompt
        correct_answer = p.accepted[0]
    else:
        prompt = str(p)
        correct_answer = str(getattr(p, 'accepted', [''])[0])
    return prompt, correct_answer


def _call_llm(prompt: str, correct_answer: str, wrong_answer: str) -> str:
    """Call OpenAI-compatible API to get an explanation."""
    system_prompt = (
        "You are a language tutor. Explain why the learner's answer was wrong "
        "and what the correct answer is. Keep it to exactly 2 sentences."
    )
    user_prompt = (
        f"Exercise: {prompt}\n"
        f"Correct answer: {correct_answer}\n"
        f"Learner's answer: {wrong_answer}\n"
        f"Give a 2-sentence explanation."
    )
    
    with httpx.Client(timeout=8.0) as client:
        resp = client.post(
            settings.llm_base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json={"model": settings.llm_model, "max_tokens": 1024,
                  "messages": [{"role": "system", "content": system_prompt},
                               {"role": "user", "content": user_prompt}]},
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()


def explain(db: Session, user_id: int, exercise_id: int, wrong_answer: str) -> str:
    """Get an explanation for a wrong answer, using cache or AI with fallback."""
    # Rate limit
    _rate_limit(user_id)
    
    # Check exercise exists
    ex = db.get(Exercise, exercise_id)
    if ex is None:
        raise NotFound("Exercise not found")
    
    # Check cache
    key = _cache_key(exercise_id, wrong_answer)
    cached = db.get(TutorCache, key)
    if cached:
        return cached.text
    
    # Extract exercise info for prompt
    prompt, correct_answer = _extract_exercise_info(ex)
    
    # No API key -> use fallback (don't cache)
    if not settings.llm_api_key:
        return _fallback_explanation()
    
    # Call model API
    try:
        text = _call_llm(prompt, correct_answer, wrong_answer)
        # Cache successful AI response
        db.add(TutorCache(key=key, text=text))
        db.flush()
        return text
    except Exception:
        # On any error, return fallback WITHOUT caching
        return _fallback_explanation()