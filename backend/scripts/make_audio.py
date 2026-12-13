"""One Spanish clip per word with Microsoft Edge neural voices (no API key, no daily cap).

Run from backend/:   pip install edge-tts   then   python scripts/make_audio.py
Safe to rerun: words already in manifest.json are skipped.
"""
import asyncio
import json
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "frontend/public/audio"
MANIFEST = OUT / "manifest.json"
VOICE = "es-ES-ElviraNeural"  # others: es-ES-AlvaroNeural, es-MX-DaliaNeural


async def main() -> None:
    content = json.loads((ROOT / "backend/app/seed/content/es_en.json").read_text(encoding="utf-8"))
    words = [c["lemma"] for u in content["units"] for s in u["skills"] for c in s["concepts"]]
    OUT.mkdir(parents=True, exist_ok=True)
    done = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    for i, word in enumerate(words):
        if word in done:
            continue
        name = f"{i:03}.mp3"
        try:
            await edge_tts.Communicate(word, VOICE).save(str(OUT / name))
        except Exception as e:  # network hiccup: stop cleanly, rerun continues
            print(f"Stopped at {word!r}: {e}. Run again.")
            return
        done[word] = name
        MANIFEST.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(done)}/{len(words)} {word}")
        await asyncio.sleep(0.5)


if __name__ == "__main__":
    asyncio.run(main())
