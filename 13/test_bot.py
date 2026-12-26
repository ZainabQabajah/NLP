# Tests the bot without a real token and without the network:
# requests.post is replaced with a stand-in (Code 13.4 and 13.6). Usage: python test_bot.py
import os
import sys
from datetime import datetime
from unittest.mock import patch

os.environ["TELEGRAM_TOKEN"] = "FAKE_TOKEN"
os.environ.pop("RENDER_EXTERNAL_URL", None)

import requests
from fastapi.testclient import TestClient

sys.stdout.reconfigure(encoding="cp1252")   # the worst case on Windows: app.py has to fix it by itself
import app as server
from bot_logic import MENU, business_hours, respond

passed = failed = 0


def check(name, ok):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print("PASS" if ok else "FAIL", name)


check("Arabic can be printed on Windows", sys.stdout.encoding == "utf-8")

# ---------- the brain: a message -> a piece of the expected reply ----------
for text, expected in {
    "/start": "أهلاً بك", "مرحبا": "أهلاً بك", "السلام عليكم": "أهلاً بك",
    "حالة الطلب": "اكتب رقم الطلب", "وين طلبي": "اكتب رقم الطلب",
    "1001": "قيد التجهيز", "وين طلبي 1002": "خرج مع المندوب", "١٠٠٣": "تم تسليمه",
    "طلب 9999": "لم أجد", "ساعات العمل": "الجمعة عطلة", "متى بتفتحوا": "الجمعة عطلة",
    "قديش التوصيل": "20 شيكل", "بدي أرجع الطلب": "14 يوماً", "بقدر أدفع فيزا": "بالبطاقة",
    "شكراً": "العفو", "كيف أطبخ مقلوبة": "لم أفهم", "": "المكتوبة فقط",
}.items():
    check(f"{text!r} -> {expected}", expected in respond("t", text))

check("complaint asks for the details", "تفاصيل" in respond("a", "بدي أقدم شكوى"))
check("another chat is not affected", "خرج" in respond("b", "1002"))
check("complaint is saved with a number", "برقم 5001" in respond("a", "الطلب 1002 وصل مكسور"))
check("the next message is a normal one", "خرج" in respond("a", "1002"))
respond("a", "تقديم شكوى")
check("a menu button cancels the complaint", "الجمعة" in respond("a", "ساعات العمل"))
respond("a", "تقديم شكوى")
check("so does the word قائمة", respond("a", "قائمة") == MENU)
check("open on Sunday 10:00", "متواجدون الآن" in business_hours(datetime(2026, 12, 27, 10)))
check("closed on Sunday 17:00", "مغلقون الآن" in business_hours(datetime(2026, 12, 27, 17)))
check("closed on Friday 10:00", "مغلقون الآن" in business_hours(datetime(2026, 12, 25, 10)))

# ---------- the webhook ----------
update = {"update_id": 123456, "message": {"message_id": 1, "text": "طلب 1002",
          "chat": {"id": 987654321, "type": "private"}, "from": {"id": 111, "first_name": "Sam"}}}
client = TestClient(server.app)

with patch("requests.post") as post:
    response = client.post("/webhook", json=update)
    url, payload = post.call_args.args[0], post.call_args.kwargs["json"]
check("the webhook answers ok", response.json() == {"ok": True})
check("the reply goes to sendMessage", url == "https://api.telegram.org/botFAKE_TOKEN/sendMessage")
check("to the right chat, with the right text", payload["chat_id"] == 987654321 and "1002" in payload["text"])

with patch("requests.post") as post:
    client.post("/webhook", json={"update_id": 2, "edited_message": update["message"]})
    check("an edited message is ignored", not post.called)
    client.post("/webhook", json={"update_id": 3, "message": {"chat": {"id": 5}, "photo": []}})
    check("a photo gets a polite reply", "المكتوبة فقط" in post.call_args.kwargs["json"]["text"])

with patch("requests.post", side_effect=requests.ConnectionError("botFAKE_TOKEN")), patch("builtins.print") as log:
    response = client.post("/webhook", json=update)
check("no network: the server survives", response.status_code == 200)
check("and the token is not printed", "FAKE_TOKEN" not in str(log.call_args_list))

os.environ["RENDER_EXTERNAL_URL"] = "https://telegram-render.onrender.com"
with patch("requests.post") as post, TestClient(server.app):
    pass
check("on Render the bot registers its own webhook",
      post.call_args.args[0].endswith("/setWebhook")
      and post.call_args.kwargs["json"] == {"url": "https://telegram-render.onrender.com/webhook"})

check("the web page uses the same brain", "خرج" in client.post("/chat", json=update).json()["text"])
check("the page opens", client.get("/").status_code == 200)

print(f"\n{passed} passed, {failed} failed")
sys.exit(failed > 0)
