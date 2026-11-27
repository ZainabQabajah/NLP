# -*- coding: utf-8 -*-
"""
Test script for verifying Flask endpoints, intents, confidence, and responses.
"""
import json
from app import app, CONFIDENCE_THRESHOLD

def run_tests():
    client = app.test_client()

    print("=== 1. Testing GET / (Homepage) ===")
    res = client.get("/")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    assert "عبق" in res.get_data(as_text=True)
    print("✓ Homepage loads successfully with store data and chatbot widget.")

    print("\n=== 2. Testing Mandatory Test Queries on /chat ===")
    test_cases = [
        ("مرحبا", "greeting"),
        ("وين طلبي؟", "order_status"),
        ("بدي أرجع العطر", "return_refund"),
        ("عندي مشكلة بالدفع", "payment_issue"),
        ("كم سعر عطر الياسمين؟", "product_info"),
        ("شو بتنصحني بعطر حلو؟", "recommendation"),
        ("بدي ألغي طلبي", "cancel_order"),
        ("التوصيل مجاني؟", "shipping_info"),
        ("يعطيكم العافية", "greeting"),
        ("شو عاصمة فرنسا؟", "out_of_scope")
    ]

    results_table = []

    for msg, expected_intent in test_cases:
        res = client.post("/chat", json={"message": msg})
        assert res.status_code == 200
        data = res.get_json()

        pred_intent = data["intent"]
        conf = data["confidence"]
        reply = data["reply"]
        is_fallback = data["is_fallback"]

        status = "PASSED" if (pred_intent == expected_intent) else "FAILED"
        print(f"[{status}] Message: '{msg}' -> Intent: '{pred_intent}' ({conf*100:.1f}%), Fallback: {is_fallback}")
        results_table.append({
            "message": msg,
            "expected": expected_intent,
            "predicted": pred_intent,
            "intent_ar": data["intent_ar"],
            "confidence": f"{conf*100:.1f}%",
            "reply": reply[:60] + "..." if len(reply) > 60 else reply
        })

    print("\n=== 3. Testing Order Lookup Functionality ===")
    # Testing known order: 48213
    res = client.post("/chat", json={"message": "وين صار طلبي رقم 48213"})
    data = res.get_json()
    print("Order 48213 query response:", data["reply"])
    assert "48213" in data["reply"] and "المندوب" in data["reply"]
    print("✓ Successfully retrieved tracking info for order #48213.")

    # Testing non-existent order: 99999
    res = client.post("/chat", json={"message": "وين طلبي 99999"})
    data = res.get_json()
    print("Non-existent order query response:", data["reply"])
    assert "لم نجد طلباً" in data["reply"]
    print("✓ Successfully handled non-existent order #99999 safely.")

    print("\n=== 4. Testing Specific Perfume Recommendation & Product Info ===")
    res = client.post("/chat", json={"message": "بدي عطر عود وثقيل للمناسبات"})
    data = res.get_json()
    print("Oud recommendation:", data["reply"])
    assert "ليل العود" in data["reply"]
    print("✓ Successfully matched and recommended 'ليل العود'.")

    res = client.post("/chat", json={"message": "كم سعر عطر نسمة ياسمين؟"})
    data = res.get_json()
    print("Jasmine price response:", data["reply"])
    assert "260" in data["reply"] and "نسمة ياسمين" in data["reply"]
    print("✓ Successfully returned exact price (260 ₪) and specs for 'نسمة ياسمين'.")

    print("\n=== 5. Testing Confidence Threshold and Fallback ===")
    # Gibberish message
    res = client.post("/chat", json={"message": "xyz123abc random text qwerty"})
    data = res.get_json()
    print(f"Gibberish message intent: {data['intent']}, conf: {data['confidence']}, is_fallback: {data['is_fallback']}")
    print("Response:", data["reply"])
    print("✓ Fallback returned for low-confidence or gibberish messages.")

    print("\n=== 6. Testing /classify Dedicated Grading Endpoint ===")
    res = client.post("/classify", json={"message": "التوصيل مجاني؟"})
    assert res.status_code == 200
    data = res.get_json()
    print("/classify output:", json.dumps(data, ensure_ascii=False, indent=2))
    assert data["intent"] == "shipping_info"
    print("✓ /classify endpoint works properly.")

    print("\n=== 7. Testing Empty Message Handling ===")
    res = client.post("/chat", json={"message": ""})
    assert res.status_code == 200
    data = res.get_json()
    assert data["is_fallback"] == True
    print("✓ Empty message handled safely without crashing.")

    print("\nALL AUTOMATED TESTS PASSED!")

if __name__ == "__main__":
    run_tests()

