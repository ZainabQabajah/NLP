# The brain of the bot: it turns a customer's text into a reply.
# It knows nothing about Telegram, so the web page and Telegram share it.
import re
from datetime import datetime
from zoneinfo import ZoneInfo

ORDER, COMPLAINT, HOURS = "حالة الطلب", "تقديم شكوى", "ساعات العمل"
BUTTONS = [ORDER, COMPLAINT, HOURS]

MENU = ("أهلاً بك في خدمة عملاء زيتونة. أقدر أساعدك في:\n"
        "• حالة الطلب: اكتب رقم طلبك، مثل 1002\n"
        "• تقديم شكوى\n"
        "• ساعات العمل، والتوصيل، والإرجاع، والدفع")

ORDERS = {   # sample orders
    1001: "قيد التجهيز، ويخرج مع المندوب خلال يوم عمل.",
    1002: "خرج مع المندوب، ويصلك خلال يومين.",
    1003: "تم تسليمه. نتمنى أن يكون قد أعجبك.",
    1004: "ملغى بناءً على طلبك.",
}

# Word stems -> what the customer wants. The first match wins, so the order matters:
# "بدي أرجع الطلب" is about returning, not about the order's status
INTENTS = [
    ("complaint", ["شكو", "شكاو", "اشتك", "مشكل"]),
    ("returns", ["ارجاع", "ارجع", "استرداد", "تبديل", "ابدل"]),
    ("delivery", ["توصيل", "شحن"]),
    ("payment", ["دفع", "فيزا", "كاش"]),
    ("hours", ["ساعات", "دوام", "تفتح", "فاتح", "مفتوح", "بتسكر"]),
    ("order", ["طلب"]),
    ("thanks", ["شكرا", "يسلمو", "يعطيك"]),
    ("menu", ["/start", "قائمه", "الغاء", "مرحبا", "سلام", "اهلا", "هلا", "صباح", "مساء"]),
]

REPLIES = {
    "returns": "يمكنك إرجاع المنتج خلال 14 يوماً من الاستلام إذا كان مغلقاً وبحالته الأصلية.",
    "delivery": "التوصيل 20 شيكل داخل الضفة و30 شيكل للقدس والداخل، ومجاني للطلبات فوق 250 شيكل. "
                "يصل الطلب خلال يومين إلى أربعة أيام عمل.",
    "payment": "يمكنك الدفع نقداً عند الاستلام أو بالبطاقة البنكية.",
    "order": "اكتب رقم الطلب المكوّن من 4 أرقام، مثل 1002.",
    "thanks": "العفو. هل تحتاج شيئاً آخر؟",
    "menu": MENU,
}

waiting_for_complaint = set()   # chats whose next message is the text of a complaint
complaints = []                 # kept in memory only: a restart empties it


def normalize(text):
    text = re.sub(r"[\u064B-\u0652]", "", text.lower())   # remove the diacritics
    return text.translate(str.maketrans("أإآىة", "ااايه"))


def find_intent(text):
    text = normalize(text)
    for intent, stems in INTENTS:
        if any(stem in text for stem in stems):
            return intent
    return None


def order_status(number):
    if number in ORDERS:
        return f"الطلب رقم {number}: {ORDERS[number]}"
    return f"لم أجد طلباً برقم {number}. تأكد من الرقم في رسالة تأكيد الطلب."


def business_hours(now=None):
    now = now or datetime.now(ZoneInfo("Asia/Hebron"))   # Render's servers are not in our time zone
    is_open = now.weekday() != 4 and 9 <= now.hour < 17  # 4 is Friday
    return ("من السبت إلى الخميس، من 9 صباحاً حتى 5 مساءً. الجمعة عطلة.\n"
            + ("نحن متواجدون الآن." if is_open else "نحن مغلقون الآن."))


def respond(chat_id, text):
    text = text.strip()
    if not text:
        return "أفهم الرسائل المكتوبة فقط. اكتب سؤالك من فضلك."

    # This chat was asked for its complaint. A menu button means the customer changed their mind
    if chat_id in waiting_for_complaint:
        waiting_for_complaint.discard(chat_id)
        if text not in [*BUTTONS, "قائمة", "إلغاء"] and not text.startswith("/"):
            complaints.append(text)
            number = 5000 + len(complaints)
            print(f"Complaint {number}: {text}", flush=True)   # the staff read it in the server log
            return f"سجّلنا شكواك برقم {number}، وسيتواصل معك فريقنا خلال يوم عمل. نعتذر عن الإزعاج."

    intent = find_intent(text)
    if intent == "complaint":
        waiting_for_complaint.add(chat_id)
        return "نأسف لذلك. اكتب تفاصيل الشكوى في رسالة واحدة، ومعها رقم الطلب إن وُجد."
    number = re.search(r"\b\d{4}\b", text)
    if number and intent in ("order", None):
        return order_status(int(number.group()))
    if intent == "hours":
        return business_hours()
    return REPLIES.get(intent, "لم أفهم سؤالك.\n" + MENU)
