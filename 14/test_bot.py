# Tests the bot on a temporary database, so hospital.db is not touched. The e-mail is replaced
# with a stand-in that remembers the code, so Mailpit is not needed. Usage: python test_bot.py
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

import bot
import db
import mailer
from app import app, sessions

sys.stdout.reconfigure(encoding="utf-8")
folder = tempfile.TemporaryDirectory()
db.DB_PATH = Path(folder.name) / "test.db"

mailbox = {}
mailpit_running = True


def fake_send_code(email, code):
    if mailpit_running:
        mailbox[email] = code
    return mailpit_running


mailer.send_code = fake_send_code
passed = failed = 0


def check(name, ok):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print("PASS" if ok else "FAIL", name)


with TestClient(app) as client:
    def say(chat_id, *messages):
        """Sends the messages one after another and returns the last reply."""
        for message in messages:
            data = client.post("/chat", json={"chat_id": chat_id, "message": message}).json()
        return data

    def verify(chat_id, email):
        say(chat_id, email)
        return say(chat_id, mailbox[email])

    days = list(bot.next_days())
    check("six days to choose from, no Friday", len(days) == 6 and not any("الجمعة" in day for day in days))

    # ---------- booking ----------
    check("the menu", say("a", "مرحبا")["buttons"] == bot.MENU)
    check("departments come from the database", say("a", bot.BOOK)["buttons"] == ["الباطنية", "الأطفال", "العيون", "الأسنان"])
    check("a department that does not exist", say("a", "الجراحة")["state"] == "DEPARTMENT")
    check("only the doctors of this department", say("a", "الباطنية")["buttons"] == ["د. سامر عواد", "د. ليلى حداد"])
    say("a", "د. سامر عواد", days[0])
    check("the state is TIME, then NAME", say("a", "09:30")["state"] == "NAME")
    check("a name is required", say("a", "م")["state"] == "NAME")
    say("a", "منى أحمد")
    check("a wrong e-mail is refused", say("a", "mona@")["state"] == "EMAIL")
    check("the code is sent", say("a", "Mona@Example.com")["state"] == "CODE" and "mona@example.com" in mailbox)
    check("nothing is saved before the code", db.run("SELECT COUNT(*) FROM appointments") == [(0,)])
    wrong = "000000" if mailbox["mona@example.com"] != "000000" else "111111"
    check("a wrong code is refused", "2 من المحاولات" in say("a", wrong)["reply"])
    done = say("a", mailbox["mona@example.com"])
    check("booked, with a number", done["state"] == "DONE" and "رقم موعدك 1" in done["reply"])
    check("the Arabic name is in the table", db.run("SELECT patient_name, status FROM appointments") == [("منى أحمد", "confirmed")])

    # ---------- two patients, the same time ----------
    say("b", bot.BOOK, "الباطنية", "د. سامر عواد")
    check("the booked time is not offered", "09:30" not in say("b", days[0])["buttons"])
    for chat in ("b", "c"):   # both see 10:00 free, and both choose it
        say(chat, bot.BOOK, "الباطنية", "د. سامر عواد", days[0], "10:00", "مريض آخر", f"{chat}@example.com")
    check("the first one gets it", say("b", mailbox["b@example.com"])["state"] == "DONE")
    late = say("c", mailbox["c@example.com"])
    check("the second one is asked for another time", late["state"] == "TIME" and "10:00" not in late["buttons"])
    try:
        db.run("INSERT INTO appointments (doctor_id, slot, patient_name, email) "
               "SELECT doctor_id, slot, 'x', 'x@example.com' FROM appointments WHERE id = 1")
        check("the database refuses a duplicate", False)
    except sqlite3.IntegrityError as error:
        check(f"the database refuses a duplicate ({error})", True)

    # ---------- my appointments ----------
    db.run("INSERT INTO appointments (doctor_id, slot, patient_name, email) "
           "VALUES (3, '2020-01-01 09:00', 'منى أحمد', 'mona@example.com')")
    say("d", bot.MINE)
    mine = verify("d", "mona@example.com")["reply"]
    check("shows the coming appointment", "رقم 1" in mine and "الباطنية" in mine and "09:30" in mine)
    check("not the past one, and not other patients'", "01/01" not in mine and "مريض آخر" not in mine)
    say("d", bot.MINE)
    check("an e-mail without appointments", "لا توجد" in verify("d", "nobody@example.com")["reply"])

    # ---------- cancelling ----------
    say("e", bot.CANCEL)
    check("asks which appointment", verify("e", "mona@example.com")["buttons"] == ["إلغاء الموعد رقم 1"])
    check("somebody else's appointment is refused", say("e", "إلغاء الموعد رقم 2")["state"] == "PICK")
    check("asks to confirm", say("e", "إلغاء الموعد رقم 1")["state"] == "CONFIRM")
    say("e", bot.NO)
    check("'no' cancels nothing", db.run("SELECT status FROM appointments WHERE id = 1") == [("confirmed",)])
    say("e", bot.CANCEL)
    verify("e", "mona@example.com")
    say("e", "إلغاء الموعد رقم 1", bot.YES)
    check("'yes' cancels it", db.run("SELECT status FROM appointments WHERE id = 1") == [("cancelled",)])
    check("its time is free again", "09:30" in say("f", bot.BOOK, "الباطنية", "د. سامر عواد", days[0])["buttons"])

    # ---------- the code ----------
    say("g", bot.MINE, "mona@example.com")
    wrong = "000000" if mailbox["mona@example.com"] != "000000" else "111111"
    check("three wrong codes end the attempt", say("g", wrong, wrong, wrong)["state"] == "MENU")
    check("then even the right code does not work", say("g", mailbox["mona@example.com"])["state"] == "MENU")
    say("g", bot.MINE, "mona@example.com")
    sessions["g"][1]["expires"] = datetime.now() - timedelta(seconds=1)
    check("an old code does not work", "انتهت" in say("g", mailbox["mona@example.com"])["reply"])
    mailpit_running = False
    check("Mailpit is closed: a clear message", "Mailpit" in say("g", bot.MINE, "mona@example.com")["reply"])

    # ---------- storage ----------
    check("SQL injection is only text", say("h", bot.BOOK, "'; DROP TABLE appointments; --")["state"] == "DEPARTMENT")
    before = db.run("SELECT * FROM appointments")
    db.init_db()
    check("starting again keeps the appointments", db.run("SELECT * FROM appointments") == before and len(before) == 3)
    check("an empty request gets 422", client.post("/chat", json={}).status_code == 422)
    check("the page opens", client.get("/").status_code == 200)

folder.cleanup()
print(f"\n{passed} passed, {failed} failed")
sys.exit(failed > 0)
