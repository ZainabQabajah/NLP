# Tests the bot on a temporary database, so itqan.db is not touched. Usage: python test_itqan.py
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

import db
import journey
from app import app
from journey import SURAHS
from recitation import compare, words_of

sys.stdout.reconfigure(encoding="utf-8")
folder = tempfile.TemporaryDirectory()
db.DB_PATH = Path(folder.name) / "test.db"
passed = failed = 0


def check(name, ok):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print("PASS" if ok else "FAIL", name)


def recite(surah, number, heard):
    """Is this accepted as verse `number` of the surah?"""
    verses = SURAHS[surah]
    return compare(verses[number - 1], heard, words_of(" ".join(verses)))[0]


# ---------- comparing a recitation ----------
check("eight surahs, 37 verses", (len(SURAHS), sum(map(len, SURAHS.values()))) == (8, 37))
check("every verse without tashkeel is accepted",
      all(recite(s, i, " ".join(words_of(v))) for s, vs in SURAHS.items() for i, v in enumerate(vs, 1)))
check("no verse is accepted in place of a different one",
      not any(recite(s, i, w) for s, vs in SURAHS.items() for i, v in enumerate(vs, 1)
              for ws in SURAHS.values() for w in ws if words_of(" ".join(words_of(v))) != words_of(w)
              and " ".join(words_of(v)) not in " ".join(words_of(w))))

# what Google really wrote when it heard these verses
check("ملكي الناس", recite("الناس", 2, "ملكي الناس"))
check("الهي الناس", recite("الناس", 3, "الهي الناس"))
check("من الجنه والناس", recite("الناس", 6, "من الجنه والناس"))
check("a word split in two: فصل لي ربك وانحر", recite("الكوثر", 2, "فصل لي ربك وانحر"))
check("the basmala before the first verse", recite("الإخلاص", 1, "بسم الله الرحمن الرحيم قل هو الله احد"))
check("the pause sign is not a word", recite("النصر", 3, "فسبح بحمد ربك واستغفره انه كان توابا"))

check("a missing word", not recite("الكوثر", 2, "فصل لربك"))
check("a wrong word", not recite("الفلق", 1, "قل اعوذ برب الناس"))
check("two words swapped", not recite("الكافرون", 3, "ولا انتم ما اعبد عابدون"))
check("عابدون instead of تعبدون", not recite("الكافرون", 2, "لا اعبد ما عابدون"))
check("عابد instead of أعبد", not recite("الكافرون", 2, "لا عابد ما تعبدون"))
check("يلد instead of يولد", not recite("الإخلاص", 3, "لم يلد ولم يلد"))
check("يعبد instead of نعبد", not recite("الفاتحة", 5, "اياك يعبد واياك نستعين"))
check("a word added inside the verse", not recite("الإخلاص", 2, "الله هو الصمد"))
check("silence, and another language", not recite("العصر", 1, "") and not recite("العصر", 1, "hello"))

verses = SURAHS["الكوثر"]
_, marked = compare(verses[1], "فصل لربك", words_of(" ".join(verses)))
check("only the missing word is marked", [word["ok"] for word in marked] == [True, True, False])
check("the marked words are written with tashkeel", " ".join(word["word"] for word in marked) == verses[1])

# ---------- the endpoints ----------
clock = 100.0
journey.time.monotonic = lambda: clock

with TestClient(app) as client:
    def start(learner, surah):
        return client.post("/start", json={"learner": learner, "surah": surah}).json()

    def say(learner, text):
        return client.post("/check", json={"learner": learner, "text": text}).json()

    def done(learner):
        rows = client.get("/journey", params={"learner": learner}).json()
        return {row["surah"]: row["done"] for row in rows if row["done"]}

    check("checking before choosing a surah", say("a", "والعصر")["status"] == "error")
    check("a surah that is not in the list", start("a", "البقرة")["status"] == "error")
    check("start", start("a", "الكوثر") == {"status": "started", "ayah_number": 1, "total": 3})
    first = say("a", "انا اعطيناك الكوثر")
    check("a correct verse moves on", (first["status"], first["ayah_number"]) == ("ok", 2))
    second = say("a", "فصل لربك")
    check("a wrong verse keeps the place", (second["status"], second["ayah_number"]) == ("wrong", 2))
    start("b", "الإخلاص")
    check("learners do not mix", say("b", "قل هو الله احد")["ayah_number"] == 2)
    check("nothing is recorded before the end", done("a") == {})
    say("a", "فصل لربك وانحر")
    clock += 42
    last = say("a", "ان شانئك هو الابتر")
    check("the last verse is a win", (last["status"], last["seconds"], last["mistakes"]) == ("win", 42, 1))
    check("the surah is recorded with its time", (done("a")["الكوثر"]["times"], done("a")["الكوثر"]["last"]) == (1, 42))
    check("the other learner has no record", done("b") == {})
    check("after a win the bot waits for a new surah", say("a", "والعصر")["status"] == "error")

    for seconds in (20, 30):
        start("a", "الكوثر")
        say("a", verses[0]), say("a", verses[1])
        clock += seconds
        say("a", verses[2])
    record = done("a")["الكوثر"]
    check("three times: the best and the last", (record["times"], record["best"], record["last"]) == (3, 20, 30))
    start("a", "العصر"), say("a", "والعصر")
    check("changing the surah starts from verse 1", start("a", "الناس")["ayah_number"] == 1)
    check("the page and the voice", client.get("/").status_code == 200
          and all(client.get(f"/voice/{name}.mp3").status_code == 200 for name in ("started", "ok", "wrong", "win")))

with TestClient(app) as client:   # the server starts again
    journey.users.clear()
    rows = client.get("/journey", params={"learner": "a"}).json()
    check("the record survives a restart", [row["surah"] for row in rows if row["done"]] == ["الكوثر"])

print(f"\n{passed} passed, {failed} failed")
sys.exit(failed > 0)
