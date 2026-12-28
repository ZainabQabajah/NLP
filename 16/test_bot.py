# Tests the bot without Twilio and without the internet: the requests have the same form fields and
# the same signature that Twilio sends. Usage: python test_bot.py
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator

import faq

sys.stdout.reconfigure(encoding="utf-8")
folder = tempfile.TemporaryDirectory()
faq.DB_PATH = Path(folder.name) / "test.db"

import app as bot   # after DB_PATH, because the table is filled when the app starts

client = TestClient(bot.app)
rows = faq.get_faqs()
passed = failed = 0


def check(name, ok):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print("PASS" if ok else "FAIL", name)


def send(text, **headers):
    return client.post("/whatsapp-webhook", data={"Body": text, "From": "whatsapp:+970500000000"}, headers=headers)


def answer(text):
    return ElementTree.fromstring(send(text).content).find("Message").text


bot.print = lambda *args, **kwargs: None   # without the log of every message
bot.AUTH_TOKEN = ""   # the signature has its own checks below

# ---------- SQLite ----------
check(f"at least ten FAQ entries ({len(rows)})", len(rows) >= 10)
faq.load_faqs()
check("loading again does not repeat the entries", len(faq.get_faqs()) == len(rows))

# ---------- TwiML ----------
reply = send("متى تفتحون؟")
check("the reply is XML", reply.status_code == 200 and reply.headers["content-type"].startswith("application/xml"))
check("the reply is <Response><Message>", reply.text.startswith("<?xml") and ElementTree.fromstring(reply.content).tag == "Response")

# ---------- finding the answer ----------
for question, _, expected in rows:
    check("its own question: " + question, answer(question) == expected)

for text, question in {
    "شو دوامكم يوم الجمعة": "ما هي ساعات العمل؟",
    "وين موقعكم": "أين يقع المخبز؟",
    "قديش التوصيل": "هل يوجد توصيل؟",
    "بكم ربطة الخبز": "كم سعر الخبز؟",
    "قديش منقوشة الجبنة": "كم سعر المناقيش؟",
    "شو الأسعار": "ما هي أسعاركم؟",
    "بتعملوا قالب كيك لحفلة": "كيف أطلب كعكة عيد ميلاد؟",
    "ابني عنده حساسية قمح": "هل لديكم خبز بدون جلوتين؟",
    "بقدر أدفع فيزا؟": "ما هي طرق الدفع؟",
    "بدي ألغي طلبي": "هل يمكن إلغاء الطلب أو تعديله؟",
    "في شغل عندكم؟": "هل عندكم وظائف؟",
    "السَّلامُ عَلَيْكُم": "مرحبا",
}.items():
    check(f"in other words: {text}", answer(text) == next(row[2] for row in rows if row[0] == question))

for text in ("كيف الطقس اليوم؟", "قديش سعر البيتزا؟", "بدي أحجز رحلة طيران", "وين الجامعة", "hello", "؟؟؟ *", ""):
    check(f"no answer: {text or '(a photo, with an empty Body)'}", answer(text) == bot.FALLBACK)

# ---------- the signature ----------
bot.AUTH_TOKEN, bot.PUBLIC_URL = "a-token-for-the-test", "https://example.onrender.com"
fields = {"Body": "متى تفتحون؟", "From": "whatsapp:+970500000000"}
signature = RequestValidator(bot.AUTH_TOKEN).compute_signature(bot.PUBLIC_URL + "/whatsapp-webhook", fields)
check("signed by Twilio", send(fields["Body"], **{"X-Twilio-Signature": signature}).status_code == 200)
check("not signed", send(fields["Body"]).status_code == 403)
check("the text was changed after signing", send("نص آخر", **{"X-Twilio-Signature": signature}).status_code == 403)

check("the page", client.get("/").status_code == 200)
check("the page's chat gives the same TwiML", client.post("/chat", data={"Body": "متى تفتحون؟"}).text == reply.text)

print(f"\n{passed} passed, {failed} failed")
sys.exit(failed > 0)
