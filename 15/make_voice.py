# Run once: makes the bot's voice with edge-tts. The files are already in the voice folder.
# The bot speaks only its own words. It never reads the verses, because a synthetic voice breaks the tajweed.
import asyncio
from pathlib import Path

import edge_tts

PHRASES = {
    "started": "تفضل، اقرأ الآية الأولى.",
    "ok": "أحسنت. الآية التالية.",
    "wrong": "حاول مرة أخرى.",
    "win": "ما شاء الله! أتممت السورة.",
}


async def main():
    folder = Path(__file__).parent / "voice"
    folder.mkdir(exist_ok=True)
    for name, text in PHRASES.items():
        await edge_tts.Communicate(text, "ar-SA-HamedNeural").save(folder / f"{name}.mp3")


asyncio.run(main())
