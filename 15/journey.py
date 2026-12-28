# The state machine of the recitation bot (Code 15.5 to 15.7), with a clock and a count of the mistakes
import json
import time
from enum import Enum
from pathlib import Path

SURAHS = json.loads((Path(__file__).parent / "surahs.json").read_text(encoding="utf-8"))


class State(Enum):
    IDLE = "idle"
    READING = "reading"


class Event(Enum):
    START = "start"
    CORRECT = "correct"
    WRONG = "wrong"


users = {}


def get_user(user_id):
    if user_id not in users:
        users[user_id] = {"state": State.IDLE, "surah": None, "step": 0}
    return users[user_id]


def transition(user, event, payload=None):
    if event == Event.START:   # also in the middle of a surah: the learner may change their mind
        surah = payload.get("surah")
        if surah not in SURAHS:
            return {"status": "error"}
        user.update(state=State.READING, surah=surah, step=0, mistakes=0, started=time.monotonic())
        return {"status": "started", "ayah_number": 1, "total": len(SURAHS[surah])}

    if user["state"] != State.READING:
        return {"status": "error"}

    if event == Event.WRONG:   # the learner keeps their place and tries the same verse again
        user["mistakes"] += 1
        return {"status": "wrong", "ayah_number": user["step"] + 1}

    user["step"] += 1
    if user["step"] == len(SURAHS[user["surah"]]):
        user["state"] = State.IDLE
        seconds = round(time.monotonic() - user["started"])
        return {"status": "win", "surah": user["surah"], "seconds": seconds, "mistakes": user["mistakes"]}
    return {"status": "ok", "ayah_number": user["step"] + 1}
