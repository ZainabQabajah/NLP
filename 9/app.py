import re
from flask import Flask, request, jsonify, render_template
from sklearn.linear_model import LogisticRegression

app = Flask(__name__)

# ==========================================
# 1. Training Dataset (Exactly 30 examples)
# Columns: Age, Monthly_Income, Years_With_Company,
#          Num_Products, Credit_Score, Support_Calls, Churn
# Churn: 0 = Stay, 1 = Leave
# ==========================================

age = [
    22, 25, 28, 30, 32, 35, 38, 40, 42, 45,
    48, 50, 52, 55, 58, 23, 26, 29, 31, 34,
    37, 41, 44, 47, 51, 54, 57, 60, 33, 46
]

monthly_income = [
    2500, 3000, 3500, 6500, 7000, 7500, 8000, 8500, 9000, 9500,
    4200, 4000, 3200, 2800, 2600, 2900, 3300, 6800, 7200, 7800,
    8200, 8800, 9200, 4100, 3600, 2700, 2500, 9800, 7400, 3900
]

years_with_company = [
    1, 2, 3, 5, 6, 7, 8, 9, 10, 11,
    3, 4, 2, 2, 1, 1, 3, 6, 7, 8,
    9, 10, 12, 4, 2, 3, 1, 14, 6, 3
]

num_products = [
    1, 1, 2, 3, 3, 4, 3, 4, 4, 3,
    2, 2, 1, 1, 1, 1, 2, 3, 3, 4,
    3, 4, 4, 2, 1, 2, 1, 4, 3, 2
]

credit_score = [
    420, 450, 430, 710, 730, 750, 760, 780, 800, 810,
    410, 400, 430, 410, 390, 440, 470, 720, 740, 755,
    770, 790, 805, 420, 425, 405, 395, 820, 735, 435
]

support_calls = [
    6, 5, 5, 1, 0, 1, 0, 1, 0, 1,
    5, 5, 7, 6, 8, 6, 5, 1, 1, 0,
    1, 0, 1, 6, 6, 7, 7, 0, 1, 6
]

# 0 = Stay (15 examples), 1 = Leave (15 examples)
churn = [
    1, 1, 1, 0, 0, 0, 0, 0, 0, 0,
    1, 1, 1, 1, 1, 1, 1, 0, 0, 0,
    0, 0, 0, 1, 1, 1, 1, 0, 0, 1
]

# Combine the 6 feature lists into a list of tuples (Chapter 9 pattern)
X_train = list(zip(
    age,
    monthly_income,
    years_with_company,
    num_products,
    credit_score,
    support_calls,
))
y_train = churn

# Train the Logistic Regression model on the 30 examples
classifier = LogisticRegression(max_iter=1000)
classifier.fit(X_train, y_train)

# Extract learned feature weights from the trained model (Chapter 9, Code 9.4)
weights = classifier.coef_[0]
feature_info = [
    ("Age", "العمر"),
    ("Monthly_Income", "الدخل الشهري"),
    ("Years_With_Company", "سنوات التعامل مع الشركة"),
    ("Num_Products", "عدد المنتجات"),
    ("Credit_Score", "التصنيف الائتماني"),
    ("Support_Calls", "عدد مكالمات الدعم"),
]


def get_feature_weights():
    """Return actual feature weights extracted from classifier.coef_[0]."""
    feature_weights = []
    for (eng_name, ar_name), weight in zip(feature_info, weights):
        w_val = round(float(weight), 4)
        if w_val == 0:
            w_val = 0.0
        if w_val > 0:
            meaning = "يميل نحو المغادرة (Leave)"
        elif w_val < 0:
            meaning = "يميل نحو الاستمرار (Stay)"
        else:
            meaning = "تأثير محايد (قريب من الصفر)"
        feature_weights.append({
            "name_en": eng_name,
            "name_ar": ar_name,
            "weight": w_val,
            "meaning": meaning,
        })
    return feature_weights


# ==========================================
# 2. Helper Functions (Chapters 2, 7, and 9)
# ==========================================

def extract_number(message):
    """Extract the first number (including negative numbers or commas) from a message."""
    cleaned = message.replace(",", "")
    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
    if match:
        return float(match.group(0))
    return None


def validate_range(value, min_val, max_val):
    """Validate that an extracted number is within a reasonable range."""
    return value is not None and min_val <= value <= max_val


def build_summary(context):
    """Build an Arabic summary of all 6 collected customer attributes."""
    income_formatted = f"{int(context['Monthly_Income']):,}"
    return (
        "اكتملت المعلومات، هذا ما جمعته عن العميل:\n"
        f"✓ العمر: {int(context['Age'])} سنة\n"
        f"✓ الدخل الشهري: {income_formatted}\n"
        f"✓ سنوات التعامل مع الشركة: {int(context['Years_With_Company'])} سنوات\n"
        f"✓ عدد المنتجات: {int(context['Num_Products'])}\n"
        f"✓ التصنيف الائتماني: {int(context['Credit_Score'])}\n"
        f"✓ عدد مكالمات الدعم: {int(context['Support_Calls'])}\n\n"
        "هل المعلومات صحيحة؟ اكتب «نعم» لتأكيد القرار، أو عدّل أي معلومة مباشرة "
        "(مثلاً: العمر 35)."
    )


def get_rule_based_indicators(context, prediction):
    """Return simple rule-based Arabic indicators for display (separate from the ML model)."""
    indicators = []
    if prediction == 1:
        if context["Credit_Score"] < 550:
            indicators.append("انخفاض التصنيف الائتماني")
        if context["Support_Calls"] >= 4:
            indicators.append("ارتفاع عدد مكالمات الدعم")
        if context["Years_With_Company"] <= 2:
            indicators.append("قِصر مدة التعامل مع الشركة")
        if context["Num_Products"] <= 1:
            indicators.append("امتلاك منتج واحد فقط")
        if not indicators:
            indicators.append("توجد مؤشرات عامة تستدعي المتابعة")
    else:
        if context["Credit_Score"] >= 650:
            indicators.append("ارتفاع التصنيف الائتماني")
        if context["Support_Calls"] <= 2:
            indicators.append("انخفاض عدد مكالمات الدعم")
        if context["Years_With_Company"] >= 4:
            indicators.append("طول مدة التعامل مع الشركة")
        if context["Num_Products"] >= 2:
            indicators.append("استخدام عدة منتجات من الشركة")
        if not indicators:
            indicators.append("توجد مؤشرات عامة مستقرة")
    return indicators[:3]


def predict_churn(context):
    """Use the trained Logistic Regression model to predict Stay or Leave."""
    features = [(
        context["Age"],
        context["Monthly_Income"],
        context["Years_With_Company"],
        context["Num_Products"],
        context["Credit_Score"],
        context["Support_Calls"],
    )]

    # Predict class (0 = Stay, 1 = Leave) and probability of Leave from the model
    prediction = int(classifier.predict(features)[0])
    leave_proba = float(classifier.predict_proba(features)[0][1])

    if prediction == 1:
        arabic_label = "العميل سيغادر الشركة"
        english_label = "Prediction: Leave"
    else:
        arabic_label = "العميل سيستمر مع الشركة"
        english_label = "Prediction: Stay"

    return {
        "prediction": prediction,
        "arabic_label": arabic_label,
        "english_label": english_label,
        "leave_probability": round(leave_proba * 100, 1),
        "reasons": get_rule_based_indicators(context, prediction),
        "feature_weights": get_feature_weights(),
    }


def try_update_field(message, context):
    """Allow the user to edit one field directly in the CONFIRM state."""
    num = extract_number(message)
    if num is None:
        return None, None

    if "عمر" in message or "العمر" in message:
        if validate_range(num, 15, 100):
            context["Age"] = int(num)
            return "العمر", None
        return None, "يرجى إدخال عمر صحيح بين 15 و 100 (مثلاً: العمر 35)."
    elif "دخل" in message or "الدخل" in message:
        if validate_range(num, 0, 1000000):
            context["Monthly_Income"] = int(num)
            return "الدخل الشهري", None
        return None, "يرجى إدخال دخل شهري صحيح (0 أو أكثر، مثلاً: الدخل 4,000)."
    elif "سنوات" in message or "سنة" in message:
        if validate_range(num, 0, 80):
            context["Years_With_Company"] = int(num)
            return "سنوات التعامل مع الشركة", None
        return None, "يرجى إدخال عدد سنوات صحيح بين 0 و 80 (مثلاً: سنوات 4)."
    elif "منتج" in message or "المنتجات" in message:
        if validate_range(num, 1, 20):
            context["Num_Products"] = int(num)
            return "عدد المنتجات", None
        return None, "يرجى إدخال عدد منتجات صحيح بين 1 و 20 (مثلاً: المنتجات 2)."
    elif "ائتمان" in message or "تصنيف" in message:
        if validate_range(num, 300, 850):
            context["Credit_Score"] = int(num)
            return "التصنيف الائتماني", None
        return None, "يرجى إدخال تصنيف ائتماني صحيح بين 300 و 850 (مثلاً: التصنيف 650)."
    elif "دعم" in message or "مكالمات" in message:
        if validate_range(num, 0, 100):
            context["Support_Calls"] = int(num)
            return "عدد مكالمات الدعم", None
        return None, "يرجى إدخال عدد مكالمات دعم صحيح بين 0 و 100 (مثلاً: الدعم 3)."

    return None, None


# ==========================================
# 3. Conversation State Machine (Chapter 7)
# ==========================================

def next_state(state, message, context):
    """Move the conversation from one state to the next and return (new_state, reply, result)."""
    text = message.strip()

    if state == "START":
        return "ASK_AGE", (
            "مرحباً بك في مساعد أثير الذكي! سأساعدك في معرفة احتمالية مغادرة العميل للشركة.\n\n"
            "ما هو عمر العميل؟"
        ), None

    if state == "ASK_AGE":
        val = extract_number(text)
        if not validate_range(val, 15, 100):
            return "ASK_AGE", "قيمة غير صالحة: يرجى إدخال عمر صحيح بين 15 و 100 (مثلاً: 30).", None
        context["Age"] = int(val)
        return "ASK_INCOME", "ما هو الدخل الشهري؟", None

    if state == "ASK_INCOME":
        val = extract_number(text)
        if not validate_range(val, 0, 1000000):
            return "ASK_INCOME", "قيمة غير صالحة: يرجى إدخال دخل شهري صحيح غير سالب (مثلاً: 4000 أو 4,000).", None
        context["Monthly_Income"] = int(val)
        return "ASK_YEARS", "كم عدد سنوات التعامل مع الشركة؟", None

    if state == "ASK_YEARS":
        val = extract_number(text)
        if not validate_range(val, 0, 80):
            return "ASK_YEARS", "قيمة غير صالحة: يرجى إدخال عدد سنوات صحيح بين 0 و 80 (مثلاً: 4).", None
        context["Years_With_Company"] = int(val)
        return "ASK_PRODUCTS", "ما هو عدد المنتجات التي يستخدمها العميل؟", None

    if state == "ASK_PRODUCTS":
        val = extract_number(text)
        if not validate_range(val, 1, 20):
            return "ASK_PRODUCTS", "قيمة غير صالحة: يرجى إدخال عدد منتجات صحيح بين 1 و 20 (مثلاً: 2).", None
        context["Num_Products"] = int(val)
        return "ASK_CREDIT", "ما هو التصنيف الائتماني للعميل (من 300 إلى 850)؟", None

    if state == "ASK_CREDIT":
        val = extract_number(text)
        if not validate_range(val, 300, 850):
            return "ASK_CREDIT", "قيمة غير صالحة: يرجى إدخال تصنيف ائتماني صحيح بين 300 و 850 (مثلاً: 650).", None
        context["Credit_Score"] = int(val)
        return "ASK_CALLS", "كم عدد مكالمات الدعم الفني؟", None

    if state == "ASK_CALLS":
        val = extract_number(text)
        if not validate_range(val, 0, 100):
            return "ASK_CALLS", "قيمة غير صالحة: يرجى إدخال عدد مكالمات دعم صحيح بين 0 و 100 (مثلاً: 5).", None
        context["Support_Calls"] = int(val)
        return "CONFIRM", build_summary(context), None

    if state == "CONFIRM":
        if any(word in text.lower() for word in ["نعم", "موافق", "صحيح", "yes", "ok"]):
            result = predict_churn(context)
            return "DONE", "تم تحليل بيانات العميل بنجاح! إليك نتيجة التنبؤ:", result

        if any(word in text.lower() for word in ["لا", "إعادة", "جديد", "no"]):
            context.clear()
            return "ASK_AGE", "حسناً، لنبدأ من جديد.\n\nما هو عمر العميل؟", None

        updated, error_msg = try_update_field(text, context)
        if error_msg:
            return "CONFIRM", error_msg, None
        if updated:
            return "CONFIRM", f"تم تحديث ({updated}).\n\n" + build_summary(context), None

        return "CONFIRM", (
            "اكتب «نعم» لتأكيد التنبؤ، أو اكتب «لا» للبدء من جديد، "
            "أو عدّل أي معلومة (مثلاً: العمر 35)."
        ), None

    if state == "DONE":
        if any(word in text.lower() for word in ["نعم", "جديد", "أخرى", "ثاني", "yes"]):
            context.clear()
            return "ASK_AGE", "بالتأكيد! لنفحص عميلاً جديداً.\n\nما هو عمر العميل؟", None
        if any(word in text.lower() for word in ["لا", "شكراً", "شكرا", "no"]):
            return "DONE", "شكراً لاستخدامك مساعد أثير الذكي! يمكنك البدء من جديد في أي وقت.", None

        return "DONE", "هل تود فحص عميل آخر؟ اكتب «نعم» للبدء من جديد.", None

    context.clear()
    return "ASK_AGE", "لنبدأ من جديد. ما هو عمر العميل؟", None


# ==========================================
# 4. Flask Routes (Chapters 4, 5, and 7)
# ==========================================

@app.route("/", methods=["GET"])
def index():
    """Render the main Arabic chatbot web page."""
    return render_template("index.html")


@app.route("/converse", methods=["POST"])
def converse():
    """Stateless conversation endpoint receiving state, context, and message."""
    data = request.get_json() or {}
    state = data.get("state", "START")
    context = data.get("context", {})
    message = data.get("message", "")

    new_state, reply, result = next_state(state, message, context)
    return jsonify({
        "state": new_state,
        "reply": reply,
        "context": context,
        "result": result,
    })


if __name__ == "__main__":
    app.run(debug=True)
