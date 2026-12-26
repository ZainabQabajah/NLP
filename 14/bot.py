# The conversation: a hand-written state machine, like next_state in Code 14.4.
# Each step takes the patient's message and returns the next state and the reply.
import re
import secrets
from datetime import datetime, timedelta

import db
import mailer

BOOK, MINE, CANCEL = "حجز موعد", "مواعيدي", "إلغاء موعد"
MENU = [BOOK, MINE, CANCEL]
YES, NO = "نعم، ألغِ الموعد", "لا"

DAY_NAMES = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
TIMES = ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30"]
EMAIL = re.compile(r"[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")


# ---------- what the patient can choose from: the button's text -> its value ----------
def next_days(count=6):
    """The coming days without Friday, for example {"الاثنين 28/12": "2026-12-28"}."""
    days, day = {}, datetime.now()
    while len(days) < count:
        day += timedelta(days=1)
        if day.weekday() != 4:
            days[f"{DAY_NAMES[day.weekday()]} {day:%d/%m}"] = f"{day:%Y-%m-%d}"
    return days


def free_times(doctor_id, day):
    booked = db.get_booked_slots(doctor_id)
    return {time: time for time in TIMES if f"{day} {time}" not in booked}


def show_slot(slot):
    day = datetime.strptime(slot, "%Y-%m-%d %H:%M")
    return f"{DAY_NAMES[day.weekday()]} {day:%d/%m} الساعة {day:%H:%M}"


# ---------- the steps ----------
def ask(state, reply, context, options=()):
    """Moves to a state. If it has options, the patient has to pick one of them."""
    context["options"] = dict(options)
    return state, reply


def ask_day(context):
    return ask("DAY", "اختر اليوم:", context, next_days())


def ask_time(context, note=""):
    times = free_times(context["doctor_id"], context["day"])
    if not times:
        return ask("DAY", note + "لا يوجد وقت متاح في هذا اليوم. اختر يوماً آخر:", context, next_days())
    return ask("TIME", note + "الأوقات المتاحة:", context, times)


def next_state(state, message, context):
    # The menu works from any step
    if message in MENU:
        context.clear()
        context["flow"] = message
        if message == BOOK:
            return ask("DEPARTMENT", "اختر القسم:", context, db.get_departments())
        return ask("EMAIL", "اكتب البريد الإلكتروني الذي حجزت به:", context)

    # A step with buttons accepts only one of them
    options = context.get("options")
    if options:
        if message not in options:
            return ask(state, "اختر من الأزرار من فضلك:", context, options)
        choice = options[message]

    if state == "DEPARTMENT":
        return ask("DOCTOR", "اختر الطبيب:", context, db.get_doctors(choice))

    if state == "DOCTOR":
        context["doctor"], context["doctor_id"] = message, choice
        return ask_day(context)

    if state == "DAY":
        context["day"] = choice
        return ask_time(context)

    if state == "TIME":
        context["slot"] = f"{context['day']} {choice}"
        return ask("NAME", f"{show_slot(context['slot'])}. اكتب اسم المريض:", context)

    if state == "NAME":
        if len(message) < 3:
            return ask("NAME", "اكتب الاسم كاملاً من فضلك:", context)
        context["name"] = message
        return ask("EMAIL", "اكتب بريدك الإلكتروني لنرسل لك رمز التحقق:", context)

    if state == "EMAIL":
        if not EMAIL.fullmatch(message):
            return ask("EMAIL", "البريد غير صحيح. اكتبه مثل name@example.com", context)
        context["email"] = message.lower()
        context["code"] = f"{secrets.randbelow(1_000_000):06d}"
        context["expires"] = datetime.now() + timedelta(minutes=10)
        context["tries"] = 3
        if not mailer.send_code(context["email"], context["code"]):
            return ask("EMAIL", "لم يُرسل الرمز. تأكد أن Mailpit يعمل ثم اكتب بريدك مرة ثانية.", context)
        return ask("CODE", "أرسلنا رمزاً من 6 أرقام إلى بريدك. اكتبه هنا:", context)

    if state == "CODE":
        if datetime.now() > context["expires"]:
            return ask("MENU", "انتهت صلاحية الرمز. ابدأ من جديد من القائمة.", context)
        if message != context["code"]:
            context["tries"] -= 1
            if context["tries"] == 0:
                return ask("MENU", "الرمز خطأ ثلاث مرات. ابدأ من جديد من القائمة.", context)
            return ask("CODE", f"الرمز غير صحيح. بقي لك {context['tries']} من المحاولات.", context)
        return finish_booking(context) if context["flow"] == BOOK else show_upcoming(context)

    if state == "PICK":
        context["appointment_id"] = choice
        return ask("CONFIRM", f"هل تريد {message}؟", context, {YES: True, NO: False})

    if state == "CONFIRM":
        if not choice:
            return ask("MENU", "لم نُلغِ شيئاً، وموعدك كما هو.", context)
        db.cancel_appointment(context["appointment_id"], context["email"])
        return ask("DONE", f"ألغينا الموعد رقم {context['appointment_id']}.", context)

    return ask("MENU", "أهلاً بك في مستشفى الياسمين. اختر الخدمة من القائمة.", context)


def finish_booking(context):
    # Saved only here, after the last step
    number = db.save_appointment(context["doctor_id"], context["slot"], context["name"], context["email"])
    if number is None:   # another patient took the same time while this one was typing
        return ask_time(context, "هذا الوقت حُجز قبل لحظات. ")
    return ask("DONE", f"تم الحجز. رقم موعدك {number}\n"
                       f"{context['doctor']}، {show_slot(context['slot'])}\n"
                       f"المريض: {context['name']}", context)


def show_upcoming(context):
    rows = db.get_upcoming(context["email"], f"{datetime.now():%Y-%m-%d %H:%M}")
    if not rows:
        return ask("DONE", "لا توجد مواعيد قادمة على هذا البريد.", context)
    text = "مواعيدك القادمة:\n" + "\n".join(
        f"رقم {id}: {name}، {department}، {doctor}، {show_slot(slot)}"
        for id, department, doctor, slot, name in rows)
    if context["flow"] == MINE:
        return ask("DONE", text, context)
    return ask("PICK", text + "\nأي موعد تريد إلغاءه؟", context,
               {f"إلغاء الموعد رقم {row[0]}": row[0] for row in rows})
