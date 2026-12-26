# Tests the bot with FastAPI's TestClient (Code 10.2 and 10.3).
# Elasticsearch must be running. Usage: python test_app.py
import json
import sys

from fastapi.testclient import TestClient

from app import FOLDER, THRESHOLD, app

sys.stdout.reconfigure(encoding="utf-8")
faqs = json.loads((FOLDER / "faq.json").read_text(encoding="utf-8"))

# A customer's wording -> the number of the FAQ entry it should reach (0 is the first)
IN_SCOPE = {
    "كيف بقدر اشتري من الموقع": 0,
    "قديش التوصيل": 1,
    "كم يوم بدها الطلبية لتوصل": 2,
    "وين طلبي": 3,
    "بقدر ادفع كاش": 4,
    "في عندكم تقسيط": 5,
    "بدي ارجع المنتج": 6,
    "متى بترجعولي فلوسي": 7,
    "بدي ابدل المنتج": 8,
    "بدي الغي طلبي": 9,
    "المنتج وصل مكسور": 10,
    "وصلني منتج غلط": 11,
    "وين بحط كود الخصم": 12,
    "نسيت كلمه المرور": 13,
    "بدي اغير عنوان التوصيل": 14,
    "الزيت اصلي": 15,
    "كيف احفظ الزعتر": 16,
    "التطريز يدوي": 17,
    "في تغليف هدايا": 18,
    "بدي احكي مع موظف": 19,
    "كيف ارجع المنتح": 6,          # typo: المنتح
    "كيف اتتبع الطلبب": 3,         # typo: الطلبب
}
OUT_OF_SCOPE = [
    "كيف اطبخ مقلوبة",
    "شو عاصمة فرنسا",
    "كيف الطقس اليوم",
    "مين فاز بالمباراة",
    "احجز لي تذكرة طيران",
    "كم عمرك",
    "ما هو الذكاء الاصطناعي",
    "بدي اشتري سيارة",
]


def main():
    correct = 0
    with TestClient(app) as client:
        print("\nQuestions the bot should answer:")
        for question, number in IN_SCOPE.items():
            reply = client.post("/support", json={"question": question}).json()
            ok = reply["matched_question"] == faqs[number]["question"]
            correct += ok
            print(f"  {'OK  ' if ok else 'MISS'} {reply['score']:6.2f}  {question}")

        print("\nQuestions it should refuse:")
        for question in OUT_OF_SCOPE:
            reply = client.post("/support", json={"question": question}).json()
            ok = not reply["found"]
            correct += ok
            print(f"  {'OK  ' if ok else 'MISS'} {reply['score']:6.2f}  {question}")

        print("\nInvalid requests are rejected by Pydantic:")
        print("  missing field ->", client.post("/support", json={}).status_code)
        print("  wrong type    ->", client.post("/support", json={"question": 123}).status_code)
        print("  wrong e-mail  ->", client.post("/contact", json={"email": "zainab", "question": "مرحبا"}).status_code)

    print(f"\nThreshold {THRESHOLD}: {correct}/{len(IN_SCOPE) + len(OUT_OF_SCOPE)} correct")


if __name__ == "__main__":
    main()
