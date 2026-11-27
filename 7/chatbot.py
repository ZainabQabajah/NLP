# -*- coding: utf-8 -*-
"""
Restaurant Chatbot - Assignment #7
-----------------------------------
Implements:
1. Finite State Machine & Slot-Filling for table reservations:
   (Start -> size -> day -> time -> End)
2. RAG (Retrieval-Augmented Generation) & build_query for inquiries
3. Multi-turn dialogue state management across sessions
"""

import json
import os
import random
import re
from datetime import datetime
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).parent
KB_PATH = BASE_DIR / "knowledge_base.json"
RESERVATIONS_PATH = BASE_DIR / "reservations.json"

# Load knowledge base
if KB_PATH.exists():
    with open(KB_PATH, "r", encoding="utf-8") as f:
        KB_DATA = json.load(f)
else:
    KB_DATA = {"restaurant_info": {}, "passages": []}


# -------------------------------------------------------------
# Arabic Text Normalization
# -------------------------------------------------------------
def normalize_arabic(text: str) -> str:
    """Normalize Arabic text for robust intent and slot matching."""
    if not text:
        return ""
    text = text.strip().lower()

    # Convert Eastern Arabic digits (٠١٢٣٤٥٦٧٨٩) to standard digits (0123456789)
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    english_digits = "0123456789"
    text = text.translate(str.maketrans(arabic_digits, english_digits))

    # Remove tashkeel (diacritics)
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)

    # Normalize letter forms: أ, إ, آ, ٱ -> ا | ى -> ي | ة -> ه
    text = re.sub(r"[أإآٱ]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")

    # Remove special punctuation but keep numbers, letters, colon, slash
    text = re.sub(r"[^\w\s\:\/\-\.,]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# -------------------------------------------------------------
# Slot Extraction Helpers (Size, Day, Time)
# -------------------------------------------------------------
ARABIC_NUMBER_WORDS = {
    "واحد": 1, "واحده": 1, "شخص": 1, "فرد": 1,
    "شخصين": 2, "شخصان": 2, "اثنين": 2, "اثنان": 2, "تنين": 2, "فردين": 2,
    "ثلاثه": 3, "تلاته": 3, "ثلاث": 3, "تلات": 3,
    "اربعه": 4, "اربع": 4,
    "خمسه": 5, "خمس": 5,
    "سته": 6, "ست": 6,
    "سبعه": 7, "سبع": 7,
    "ثمانيه": 8, "تمانيه": 8, "ثماني": 8, "ثمان": 8,
    "تسعه": 9, "تسع": 9,
    "عشره": 10, "عشر": 10,
    "احداشر": 11, "احد عشر": 11,
    "اطناشر": 12, "اثنا عشر": 12,
}

DAYS_OF_WEEK = [
    "السبت", "الاحد", "الاثنين", "الثلاثاء", "الاربعاء", "الخميس", "الجمعة", "الجمعه"
]

RELATIVE_DAYS = [
    "اليوم", "الليله", "هالليله", "بكره", "بكرا", "غدا", "غدا", "بعد بكره", "بعد غد", "بعد بكرا"
]


def extract_party_size(text: str):
    """
    Extract party size (number of people) from Arabic text.
    Handles digits (e.g. 4 أشخاص, لـ 5, 2) and words (شخصين, لشخصين, ثلاثة, أربعة).
    """
    norm = normalize_arabic(text)

    # Check for direct word matches with optional prefixes (لـ, بـ, الـ)
    for word, val in ARABIC_NUMBER_WORDS.items():
        pattern = rf"\b(?:ل|ب|ال|لل)?{word}\b"
        if re.search(pattern, norm):
            return val

    # Check for digit expressions (e.g. 4 أشخاص, لـ 4, طاولة ل 5, 4)
    digit_patterns = [
        r"(?:طاول[اه]\s+لـ?|حجز\s+لـ?|عددنا|نحن|مجموع[اه]\s+من|لـ?)\s*(\d{1,2})\s*(?:اشخاص|شخص|افراد|مقاعد)?",
        r"\b(\d{1,2})\s*(?:اشخاص|شخص|افراد|مقاعد)\b",
        r"^(\d{1,2})$"  # user just typed the number alone (e.g. '4')
    ]

    for pat in digit_patterns:
        m = re.search(pat, norm)
        if m:
            val = int(m.group(1))
            if 1 <= val <= 100:  # reasonable party size
                return val

    return None


def extract_day(text: str):
    """
    Extract date/day from Arabic text.
    Handles: اليوم, غداً, بكرة, بعد بكرة, أيام الأسبوع (الجمعة, السبت...), وتواريخ محددة (15/11, 2026-11-20).
    """
    norm = normalize_arabic(text)

    # 1. Relative days (بكرة, بعد غد, اليوم, الليلة)
    if "بعد بكره" in norm or "بعد بكرا" in norm or "بعد غد" in norm:
        return "بعد غد"
    if "بكره" in norm or "بكرا" in norm or "غدا" in norm:
        return "غداً (بكرة)"
    if "اليوم" in norm or "الليله" in norm or "هالليله" in norm:
        return "اليوم"

    # 2. Days of week (يوم الجمعة, السبت, ...)
    for day in DAYS_OF_WEEK:
        norm_day = normalize_arabic(day)
        if re.search(rf"\b(يوم\s+)?{norm_day}\b", norm):
            return f"يوم {day.replace('الجمعه', 'الجمعة')}"

    # 3. Numeric dates (DD/MM or DD-MM or YYYY-MM-DD)
    date_match = re.search(r"\b(\d{1,4}[\/\-]\d{1,2}(?:[\/\-]\d{1,4})?)\b", norm)
    if date_match:
        return date_match.group(1)

    # 4. Explicit date expressions requiring 'تاريخ' or 'الشهر'
    day_month_match = re.search(r"\b(?:تاريخ\s+(\d{1,2})|(\d{1,2})\s*(?:من\s+)?الشهر)\b", norm)
    if day_month_match and "ساعه" not in norm:
        num = day_month_match.group(1) or day_month_match.group(2)
        day_num = int(num)
        if 1 <= day_num <= 31:
            return f"{day_num} من هذا الشهر"

    return None


def extract_time(text: str):
    """
    Extract time from Arabic text.
    Handles:
    - Digits with colons: 7:00, 8:30, 19:30
    - Digits with period indicators: 8 مساء, 2 الظهر, 7 العصر, 1 ظهرا
    - Digits following 'الساعة': الساعة 8, الساعه 7
    - Arabic number words for hours: الساعة السابعة, الساعة تسعة
    """
    norm = normalize_arabic(text)

    # Detect AM/PM/time period
    period = ""
    if any(w in norm for w in ["مساء", "المسا", "بالمسا", "ليلا", "بالليل", "العشاء"]):
        period = "مساءً"
    elif any(w in norm for w in ["ظهرا", "الظهر", "بعد الظهر"]):
        period = "ظهراً"
    elif any(w in norm for w in ["عصرا", "العصر"]):
        period = "عصراً"
    elif any(w in norm for w in ["صباحا", "الصبح", "بالصبح"]):
        period = "صباحاً"

    # 1. HH:MM formatted time (e.g. 7:00, 8:30, 19:00)
    hhmm_match = re.search(r"\b(\d{1,2}):(\d{2})\b", norm)
    if hhmm_match:
        hh = int(hhmm_match.group(1))
        mm = hhmm_match.group(2)
        if hh >= 13:
            return f"{hh - 12}:{mm} مساءً"
        elif hh == 12 and not period:
            period = "ظهراً"
        elif not period:
            period = "مساءً" if 5 <= hh <= 11 else "صباحاً"
        return f"{hh}:{mm} {period}".strip()

    # 2. Pattern: الساعة X أو X مساء/صباحا
    time_digit_match = re.search(r"\b(?:الساع[اه]\s*(\d{1,2})|(\d{1,2})\s*(مساء|المسا|ظهرا|الظهر|عصرا|العصر|صباحا|الصبح|ليلا))\b", norm)
    if time_digit_match:
        val_str = time_digit_match.group(1) or time_digit_match.group(2)
        val = int(val_str)
        matched_period = time_digit_match.group(3)
        if 1 <= val <= 12 or (13 <= val <= 23 and not matched_period):
            if val >= 13:
                return f"الساعة {val - 12}:00 مساءً"
            if not period:
                if matched_period:
                    period = "مساءً" if "مس" in matched_period or "ليل" in matched_period else "ظهراً" if "ظهر" in matched_period else "صباحاً"
                else:
                    period = "مساءً" if 5 <= val <= 11 else "ظهراً" if val in [12, 1, 2, 3, 4] else "مساءً"
            return f"الساعة {val}:00 {period}"

    # 3. Arabic hour names: الساعة السابعة, الساعة الثامنة...
    arabic_hours = {
        "الواحده": "1:00", "الثانيه": "2:00", "الثالثه": "3:00", "الرابعه": "4:00",
        "الخامسه": "5:00", "السادسه": "6:00", "السابعه": "7:00", "الثامنه": "8:00",
        "التاسعه": "9:00", "العاشره": "10:00", "الحاديه عشر": "11:00", "الثانيه عشر": "12:00"
    }
    for word, time_val in arabic_hours.items():
        if word in norm:
            if not period:
                period = "مساءً"
            return f"الساعة {time_val} {period}"

    return None


# -------------------------------------------------------------
# RAG (Retrieval-Augmented Generation) & build_query
# -------------------------------------------------------------
def build_query(history: list, current_query: str) -> str:
    """
    As defined in Slide 11:
    'build_query: Prepends prior context to a follow-up so retrieval stays on topic'
    
    If the user's question is anaphoric, brief, or contains pronouns (e.g. 'كم سعرها؟', 'وهل معها توصيل؟'),
    we prepend keywords from previous user/bot turns to ensure the retrieval query remains grounded.
    """
    clean_query = normalize_arabic(current_query)

    # Indicator words for follow-ups
    follow_up_tokens = ["كم", "سعرها", "سعرهم", "فيها", "معها", "الها", "وهل", "طيب", "طب", "متى", "وينها", "مين", "بكام"]
    is_follow_up = any(re.search(rf"\b{tok}\b", clean_query) for tok in follow_up_tokens) or len(clean_query.split()) <= 3

    if is_follow_up and history:
        # Look at last user turn or last bot topic
        prior_context = []
        for turn in reversed(history[-4:]):
            if turn.get("sender") == "user":
                prior_text = normalize_arabic(turn.get("text", ""))
                # Extract key nouns/topics from prior turn (matching optional 'ال')
                topic_matches = re.finditer(r"\b(?:ال)?(مشاوي|مشوي|منسف|خروف|كباب|برجر|بيتزا|توصيل|دوام|ساعات|اسعار|سعر|حجز|طاوله)\b", prior_text)
                topics = [m.group(1) for m in topic_matches]
                if topics:
                    prior_context.extend(topics)
                    break

        if prior_context:
            augmented = " ".join(dict.fromkeys(prior_context)) + " " + clean_query
            return augmented

    return clean_query


def retrieve_passage(query: str):
    """
    Grounds a reply in a retrieved passage instead of a memorized one (RAG).
    Computes keyword and token overlap scores across the restaurant knowledge base passages.
    """
    norm_query = normalize_arabic(query)
    query_tokens = set(norm_query.split())

    best_passage = None
    best_score = 0

    for passage in KB_DATA.get("passages", []):
        score = 0
        passage_content_norm = normalize_arabic(passage.get("content", ""))
        passage_title_norm = normalize_arabic(passage.get("title", ""))

        # Check explicit keywords
        for kw in passage.get("keywords", []):
            norm_kw = normalize_arabic(kw)
            if norm_kw in norm_query:
                score += 3.0  # high weight for keyword matches

        # Token overlap with title
        for token in query_tokens:
            if len(token) > 2 and token in passage_title_norm:
                score += 2.0
            if len(token) > 2 and token in passage_content_norm:
                score += 0.5

        if score > best_score:
            best_score = score
            best_passage = passage

    if best_score >= 1.5 and best_passage:
        return best_passage
    return None


# -------------------------------------------------------------
# Dialogue State Machine for Reservation Slot Filling
# -------------------------------------------------------------
# States:
# 1. 'IDLE': User is on the welcome menu or asked general FAQ
# 2. 'RESERVING': In active slot filling (checking: size -> day -> time)
# 3. 'CONFIRMED': All 3 slots filled, reservation saved

class RestaurantChatbot:
    """
    Chatbot instance managing session state, slot filling for table reservation,
    and grounded RAG inquiries.
    """

    def __init__(self):
        # We can store sessions in-memory: session_id -> state dict
        self.sessions = {}

    def get_session(self, session_id: str) -> dict:
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "state": "IDLE",  # 'IDLE' or 'RESERVING'
                "slots": {
                    "party_size": None,  # size
                    "day": None,         # day
                    "time": None         # time
                },
                "history": [],
                "created_at": datetime.now().isoformat()
            }
        return self.sessions[session_id]

    def reset_session(self, session_id: str):
        self.sessions[session_id] = {
            "state": "IDLE",
            "slots": {
                "party_size": None,
                "day": None,
                "time": None
            },
            "history": [],
            "created_at": datetime.now().isoformat()
        }

    def process_message(self, session_id: str, user_message: str) -> dict:
        """
        Process a user message and return the bot response with metadata.
        """
        session = self.get_session(session_id)
        norm = normalize_arabic(user_message)

        # Record user message in history
        session["history"].append({"sender": "user", "text": user_message})

        # ---------------------------------------------------------
        # Global Navigation / Escape Commands
        # ---------------------------------------------------------
        if norm in ["الغاء", "الغاء الحجز", "بطلت", "كنسل", "وقف"]:
            session["state"] = "IDLE"
            session["slots"] = {"party_size": None, "day": None, "time": None}
            reply = "تم إلغاء الحجز بنجاح. أهلاً بك دائماً في مطعم القدس!\n\nاختر: 1) حجز طاولة 2) استفسارات عامة"
            session["history"].append({"sender": "bot", "text": reply})
            return {"reply": reply, "state": session["state"], "slots": session["slots"]}

        if norm in ["مساعده", "رجوع", "القائمه", "القائمه الرئيسيه", "البدايه", "مرحبا", "اهلا", "السلام عليكم"]:
            session["state"] = "IDLE"
            reply = (
                "أهلاً بك في مطعم القدس! يسعدنا خدمتك.\n"
                "اختر من القائمة التالية:\n"
                "1) حجز طاولة جديدة\n"
                "2) استفسارات عامة (الأسعار، ساعات الدوام، التوصيل، المنيو)"
            )
            session["history"].append({"sender": "bot", "text": reply})
            return {"reply": reply, "state": session["state"], "slots": session["slots"]}

        # ---------------------------------------------------------
        # STATE 1: IDLE / Menu Choice
        # ---------------------------------------------------------
        if session["state"] == "IDLE":
            # Check if user selected Option 1 or wants to reserve
            reserve_triggers = ["1", "حجز", "احجز", "بدي احجز", "حجز طاوله", "احجزلي", "طاوله"]
            if any(t == norm or t in norm for t in reserve_triggers):
                session["state"] = "RESERVING"
                # If the user typed literally just "1" or "حجز", do not treat "1" as party_size
                if norm in ["1", "حجز", "احجز", "بدي احجز", "حجز طاوله", "الخيار 1", "رقم 1"]:
                    return self._handle_slot_filling(session, "", initial_entry=True)
                else:
                    return self._handle_slot_filling(session, user_message, initial_entry=True)

            # Check if user selected Option 2 (General Inquiries)
            if norm in ["2", "استفسارات", "استفسارات عامه", "معلومات", "اسئله", "الخيار 2", "رقم 2"]:
                reply = (
                    "تفضل، اسألني عن الأسعار أو الدوام أو التوصيل أو قائمة الطعام.\n"
                    "(اسأل سؤالك مباشرة، أو اكتب 1 للحجز، أو مساعدة للرجوع إلى القائمة الرئيسية)"
                )
                session["history"].append({"sender": "bot", "text": reply})
                return {"reply": reply, "state": session["state"], "slots": session["slots"]}

            # Otherwise, test for RAG inquiry on restaurant passages
            return self._handle_inquiry(session, user_message)

        # ---------------------------------------------------------
        # STATE 2: RESERVING (Finite State Machine Slot Filling)
        # Flow: Start -> size -> day -> time -> End
        # ---------------------------------------------------------
        elif session["state"] == "RESERVING":
            return self._handle_slot_filling(session, user_message, initial_entry=False)

        # Fallback
        return {"reply": "عذراً، هل يمكنك إعادة صياغة رسالتك؟", "state": session["state"], "slots": session["slots"]}

    def _handle_slot_filling(self, session: dict, user_message: str, initial_entry: bool = False) -> dict:
        """
        Implements the assignment core requirement:
        'It should collect the party size, date, and time across multiple messages,
        asking for whichever slot is still missing next, and confirm the reservation
        once all three are filled.'
        """
        slots = session["slots"]

        # If user asks an FAQ in the middle of reservation (e.g. 'شو أسعاركم؟')
        # answer it with RAG first, then remind them of the missing slot!
        norm = normalize_arabic(user_message)
        faq_inquiry = False
        faq_answer = ""
        if not initial_entry:
            # Check if this message is purely a question rather than a slot value
            if any(q in norm for q in ["كم سعر", "شو الاسعار", "متى بتفتحوا", "في توصيل", "وين موقعكم", "شو المنيو"]):
                passage = retrieve_passage(user_message)
                if passage:
                    faq_inquiry = True
                    faq_answer = f"📌 {passage['title']}:\n{passage['content']}\n\n"

        # Extract any slots provided in the current message
        extracted_size = extract_party_size(user_message)
        extracted_day = extract_day(user_message)
        extracted_time = extract_time(user_message)

        # Contextual fallback: if we were specifically waiting for time and user sent just a number (e.g. '8')
        if slots["time"] is None and slots["party_size"] is not None and slots["day"] is not None and not extracted_time:
            bare_digit = re.match(r"^(\d{1,2})$", norm)
            if bare_digit:
                h = int(bare_digit.group(1))
                if 1 <= h <= 24:
                    p = "مساءً" if 5 <= h <= 11 or h >= 17 else "ظهراً" if h in [12, 1, 2, 3, 4] else "صباحاً"
                    display_h = h - 12 if h >= 13 else h
                    extracted_time = f"الساعة {display_h}:00 {p}"

        if extracted_size and slots["party_size"] is None:
            slots["party_size"] = extracted_size

        if extracted_day and slots["day"] is None:
            slots["day"] = extracted_day

        if extracted_time and slots["time"] is None:
            slots["time"] = extracted_time

        # If user entered reservation flow for the first time without giving any slots
        if initial_entry and not any([extracted_size, extracted_day, extracted_time]):
            reply = (
                "أهلاً بك في نظام حجز الطاولات بمطعم القدس 🍽️\n\n"
                "سأساعدك في حجز طاولتك خطوة بخطوة.\n"
                "كم عدد الأشخاص المطلوب حجز طاولة لهم؟ (حجم المجموعة)"
            )
            session["history"].append({"sender": "bot", "text": reply})
            return {
                "reply": reply,
                "state": session["state"],
                "slots": slots,
                "missing_slot": "size"
            }

        # Check which slots are still missing in order: size -> day -> time
        if slots["party_size"] is None:
            missing_slot = "size"
            prefix = faq_answer if faq_inquiry else ""
            reply = prefix + "كم عدد الأشخاص المطلوب حجز طاولة لهم؟ (مثلاً: شخصين، 4 أشخاص)"
            session["history"].append({"sender": "bot", "text": reply})
            return {"reply": reply, "state": session["state"], "slots": slots, "missing_slot": missing_slot}

        elif slots["day"] is None:
            missing_slot = "day"
            prefix = faq_answer if faq_inquiry else ""
            size_confirm = f"تم تحديد عدد الأشخاص: ({slots['party_size']} أشخاص).\n" if extracted_size else ""
            reply = prefix + size_confirm + "في أي يوم أو تاريخ ترغب بالحجز؟ (مثلاً: اليوم، غداً، يوم الجمعة)"
            session["history"].append({"sender": "bot", "text": reply})
            return {"reply": reply, "state": session["state"], "slots": slots, "missing_slot": missing_slot}

        elif slots["time"] is None:
            missing_slot = "time"
            prefix = faq_answer if faq_inquiry else ""
            day_confirm = f"تم تحديد اليوم: ({slots['day']}).\n" if extracted_day else ""
            reply = prefix + day_confirm + "في أي ساعة تفضل الحجز؟ (مثلاً: 7:00 مساءً، 8:30 ليلاً)"
            session["history"].append({"sender": "bot", "text": reply})
            return {"reply": reply, "state": session["state"], "slots": slots, "missing_slot": missing_slot}

        else:
            # ALL THREE SLOTS ARE FILLED! (State: End / Confirmed)
            reservation_id = f"QDS-{random.randint(1000, 9999)}"
            confirmation_data = {
                "reservation_id": reservation_id,
                "party_size": slots["party_size"],
                "day": slots["day"],
                "time": slots["time"],
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            # Save reservation
            self._save_reservation(confirmation_data)

            # Build confirmation receipt
            reply = (
                f"🎉 تم تأكيد حجزك بنجاح في مطعم القدس!\n\n"
                f"📋 تفاصيل الحجز:\n"
                f"• رقم الحجز: #{reservation_id}\n"
                f"• عدد الأشخاص: {slots['party_size']} أشخاص\n"
                f"• اليوم / التاريخ: {slots['day']}\n"
                f"• الوقت: {slots['time']}\n\n"
                f"📍 العنوان: مطعم القدس - الشارع الرئيسي (هاتف: 0599123456)\n"
                f"ملاحظة: نحتفظ بالطاولة لمدة 20 دقيقة بعد الموعد المحدد.\n\n"
                f"نتشرف بزيارتكم! (لحجز جديد اكتب 1، أو اكتب مساعدة للرجوع)"
            )

            # Reset state for future messages in this session
            session["state"] = "IDLE"
            session["slots"] = {"party_size": None, "day": None, "time": None}
            session["history"].append({"sender": "bot", "text": reply})

            return {
                "reply": reply,
                "state": "CONFIRMED",
                "confirmation": confirmation_data,
                "slots": slots
            }

    def _handle_inquiry(self, session: dict, user_message: str) -> dict:
        """
        Handles general inquiries using RAG & build_query over knowledge_base.json.
        """
        # Build contextual query
        query = build_query(session["history"], user_message)

        # Retrieve relevant passage
        passage = retrieve_passage(query)

        if passage:
            reply = (
                f"📌 {passage['title']}:\n"
                f"{passage['content']}\n\n"
                f"(للحجز اكتب 1، أو اسأل سؤالاً آخر، أو اكتب مساعدة للرجوع)"
            )
        else:
            reply = (
                "أهلاً بك! يمكنك سؤالي عن أسعار المأكولات والمشاوي، ساعات الدوام، خدمة التوصيل، أو موقع المطعم.\n"
                "كما يمكنك كتابة 1 لحجز طاولة مباشرة."
            )

        session["history"].append({"sender": "bot", "text": reply})
        return {"reply": reply, "state": session["state"], "slots": session["slots"]}

    def _save_reservation(self, res_data: dict):
        """Append reservation to reservations.json."""
        reservations = []
        if RESERVATIONS_PATH.exists():
            try:
                with open(RESERVATIONS_PATH, "r", encoding="utf-8") as f:
                    reservations = json.load(f)
            except Exception:
                reservations = []
        reservations.append(res_data)
        try:
            with open(RESERVATIONS_PATH, "w", encoding="utf-8") as f:
                json.dump(reservations, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving reservation: {e}")


# Global bot instance
bot = RestaurantChatbot()
