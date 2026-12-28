# Assignment 15 (Itqan: My Journey with the Quran): checks a recitation verse by verse
# (follows Chapter 15: the /start and /check endpoints around the state machine)
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import db
from journey import SURAHS, Event, State, get_user, transition
from recitation import compare, words_of

FOLDER = Path(__file__).parent


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield


app = FastAPI(title="Itqan", lifespan=lifespan)
app.mount("/voice", StaticFiles(directory=FOLDER / "voice"))


class StartIn(BaseModel):
    learner: str   # a random id the page keeps, because many learners can share one IP address
    surah: str


class CheckIn(BaseModel):
    learner: str
    text: str      # what the speech recognizer heard, or what the learner typed


@app.post("/start")
def start(data: StartIn):
    return transition(get_user(data.learner), Event.START, {"surah": data.surah})


@app.post("/check")
def check(data: CheckIn):
    user = get_user(data.learner)
    if user["state"] != State.READING:
        return {"status": "error"}
    verses = SURAHS[user["surah"]]
    correct, words = compare(verses[user["step"]], data.text, words_of(" ".join(verses)))
    result = transition(user, Event.CORRECT if correct else Event.WRONG)
    if result["status"] == "win":
        db.save_completion(data.learner, result["surah"], result["seconds"], result["mistakes"])
    return result | {"words": words}


@app.get("/journey")
def journey(learner: str):
    done = db.get_journey(learner)
    return [{"surah": surah, "ayahs": len(verses), "done": done.get(surah)} for surah, verses in SURAHS.items()]


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FOLDER / "index.html")
