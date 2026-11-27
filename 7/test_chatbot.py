# -*- coding: utf-8 -*-
"""
Test Suite for Restaurant Chatbot (Assignment #7)
"""

import sys
from pathlib import Path

# Add possible site-packages if needed
extra_paths = [
    r"C:\Users\PC\Downloads\ppu_exchange_chatbot\.venv\Lib\site-packages",
    str(Path(__file__).parent / ".venv" / "Lib" / "site-packages"),
]
for p in extra_paths:
    if p not in sys.path and Path(p).exists():
        sys.path.insert(0, p)

from chatbot import (
    RestaurantChatbot,
    extract_party_size,
    extract_day,
    extract_time,
    build_query,
    retrieve_passage,
    normalize_arabic
)

def test_slot_extractions():
    print("=== Testing Slot Extractions ===")
    
    # 1. Party Size
    assert extract_party_size("بدي طاولة ل 4 اشخاص") == 4
    assert extract_party_size("طاولة لشخصين لو سمحت") == 2
    assert extract_party_size("نحن 5 افراد") == 5
    assert extract_party_size("3") == 3
    assert extract_party_size("شخص واحد") == 1
    assert extract_party_size("ستة") == 6
    print("✓ Party Size extractions passed!")

    # 2. Day / Date
    assert "غداً" in extract_day("بكرة ان شاء الله") or "بكرة" in extract_day("بكرة ان شاء الله")
    assert extract_day("اليوم المساء") == "اليوم"
    assert extract_day("يوم الجمعة") == "يوم الجمعة"
    assert extract_day("السبت") == "يوم السبت"
    assert extract_day("تاريخ 20/11") == "20/11"
    print("✓ Day extractions passed!")

    # 3. Time
    assert "7:00" in extract_time("الساعة 7 مساء")
    assert "مساءً" in extract_time("الساعة 8 بالمسا")
    assert "8:30" in extract_time("8:30")
    assert "1:00" in extract_time("الساعة 1 ظهرا")
    print("✓ Time extractions passed!")


def test_standard_reservation_flow():
    print("\n=== Testing Standard Step-by-Step Flow (Start -> size -> day -> time -> End) ===")
    bot = RestaurantChatbot()
    sid = "test_user_step_by_step"

    # Turn 1: Select reservation
    res1 = bot.process_message(sid, "1")
    print("User: 1")
    print("Bot:", res1["reply"].split("\n")[0])
    assert res1["state"] == "RESERVING"
    assert res1["missing_slot"] == "size"

    # Turn 2: Provide size
    res2 = bot.process_message(sid, "4 أشخاص")
    print("User: 4 أشخاص")
    print("Bot:", res2["reply"].split("\n")[0])
    assert res2["slots"]["party_size"] == 4
    assert res2["missing_slot"] == "day"

    # Turn 3: Provide day
    res3 = bot.process_message(sid, "غداً")
    print("User: غداً")
    print("Bot:", res3["reply"].split("\n")[0])
    assert res3["slots"]["day"] is not None
    assert res3["missing_slot"] == "time"

    # Turn 4: Provide time
    res4 = bot.process_message(sid, "الساعة 8:00 مساءً")
    print("User: الساعة 8:00 مساءً")
    print("Bot:", res4["reply"].split("\n")[0])
    assert res4["state"] == "CONFIRMED"
    assert "تم تأكيد حجزك" in res4["reply"]
    print("✓ Step-by-step reservation passed!")


def test_multi_slot_utterance():
    print("\n=== Testing Multi-Slot Single Utterance ===")
    bot = RestaurantChatbot()
    sid = "test_user_all_in_one"

    # User gives all three slots at once!
    res = bot.process_message(sid, "بدي أحجز طاولة لـ 5 أشخاص يوم الجمعة الساعة 7:30 مساءً")
    print("User: بدي أحجز طاولة لـ 5 أشخاص يوم الجمعة الساعة 7:30 مساءً")
    print("Bot:\n", res["reply"])
    assert res["state"] == "CONFIRMED"
    assert res["confirmation"]["party_size"] == 5
    assert "الجمعة" in res["confirmation"]["day"]
    assert "7:30" in res["confirmation"]["time"]
    print("✓ Multi-slot single utterance confirmed immediately!")


def test_rag_and_build_query():
    print("\n=== Testing RAG & build_query ===")
    bot = RestaurantChatbot()
    sid = "test_user_rag"

    # Turn 1: General question
    res1 = bot.process_message(sid, "شو أسعار المشاوي عندكم؟")
    print("User: شو أسعار المشاوي عندكم؟")
    print("Bot:", res1["reply"][:100] + "...")
    assert "المشاوي" in res1["reply"]

    # Turn 2: Follow-up relying on build_query
    # "وهل معها توصيل؟" -> build_query prepends "مشاوي"
    augmented = build_query(bot.get_session(sid)["history"], "وهل معها توصيل؟")
    print(f"Original query: 'وهل معها توصيل؟' -> build_query: '{augmented}'")
    assert "مشاوي" in augmented

    passage = retrieve_passage(augmented)
    assert passage is not None
    print(f"Retrieved passage: {passage['title']}")
    print("✓ RAG and build_query passed!")


if __name__ == "__main__":
    test_slot_extractions()
    test_standard_reservation_flow()
    test_multi_slot_utterance()
    test_rag_and_build_query()
    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY! 🎉")
