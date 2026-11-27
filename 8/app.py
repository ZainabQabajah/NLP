# -*- coding: utf-8 -*-
"""
عبق للعطور - بوت خدمة العملاء
Flask + Naive Bayes (MultinomialNB)

التشغيل:
    pip install flask scikit-learn
    python app.py
ثم افتح http://127.0.0.1:5000
"""
import re
from flask import Flask, jsonify, render_template, request, session
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

app = Flask(__name__)
app.secret_key = "abaq-demo-secret-change-me"

# ==========================================================
# 1) تطبيع النص العربي
# ==========================================================
ARABIC_DIACRITICS = re.compile(r"[\u064B-\u0652\u0670\u0640]")
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

def normalize(text):
    if not text or not isinstance(text, str):
        return ""
    text = text.lower().translate(ARABIC_DIGITS)
    text = ARABIC_DIACRITICS.sub("", text)
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"[ىي]", "ي", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"[ؤئ]", "ء", text)
    text = re.sub(r"(.)\1{2,}", r"\1", text)          # هههههه -> ه
    text = re.sub(r"[^\w\s]", " ", text)              # حذف علامات الترقيم
    return re.sub(r"\s+", " ", text).strip()

# ==========================================================
# 2) بيانات التدريب: (الجملة، النية)
# ==========================================================
TRAINING_DATA = [
    # --- 1. تحية (greeting) ---
    ("مرحبا", "greeting"),
    ("السلام عليكم", "greeting"),
    ("اهلا", "greeting"),
    ("اهلين", "greeting"),
    ("هلا", "greeting"),
    ("صباح الخير", "greeting"),
    ("مساء الخير", "greeting"),
    ("مرحبا عندي سؤال", "greeting"),
    ("اهلين ممكن مساعدة", "greeting"),
    ("السلام عليكم ورحمة الله", "greeting"),
    ("هلا والله", "greeting"),
    ("مرحبا كيفك", "greeting"),
    ("hello", "greeting"),
    ("hi", "greeting"),
    ("يعطيكم العافية", "greeting"),
    ("يعطيك العافية", "greeting"),
    ("يسعد صباحك", "greeting"),
    ("يسعد مساكم", "greeting"),
    ("السلام عليكم ورحمة الله وبركاته", "greeting"),
    ("مرحبا بدي استفسر", "greeting"),
    ("أهلين كيف حالكم", "greeting"),
    ("تحياتي لكم", "greeting"),
    ("مرحبا يا عبق", "greeting"),
    ("صباح الورد والياسمين", "greeting"),

    # --- 2. حالة الطلب (order_status) ---
    ("وين طلبي", "order_status"),
    ("بدي اعرف وين وصل طلبي", "order_status"),
    ("متى رح يوصل الطلب", "order_status"),
    ("طلبي ما وصل لسا", "order_status"),
    ("حالة الطلب", "order_status"),
    ("بدي اتبع الطلب", "order_status"),
    ("تتبع الشحنة", "order_status"),
    ("الطلب متاخر", "order_status"),
    ("صار لي اسبوع بستنى الطلب", "order_status"),
    ("هل تم شحن طلبي", "order_status"),
    ("طلبت عطر وما وصلني", "order_status"),
    ("وين صارت الطلبية", "order_status"),
    ("ما في اي تحديث على طلبي", "order_status"),
    ("ايمتى بيوصل العطر", "order_status"),
    ("وين طلبيتي", "order_status"),
    ("وين صار الطرد", "order_status"),
    ("بدي اشوف شحنتي وين وصلت", "order_status"),
    ("شو صار بطلبيتي", "order_status"),
    ("تأخرت الطلبية كثير", "order_status"),
    ("كيف بعرف حالة الطلب", "order_status"),
    ("بدي اتبع طلبيتي برقم الشحنة", "order_status"),
    ("استعلام عن حالة الطلب", "order_status"),
    ("شو صار بشحنتي", "order_status"),

    # --- 3. شكوى (complaint) ---
    ("عندي شكوى", "complaint"),
    ("العطر وصل مكسور", "complaint"),
    ("وصلني عطر غير اللي طلبته", "complaint"),
    ("الخدمة سيئة جدا", "complaint"),
    ("انا مش راضي عن الطلب", "complaint"),
    ("الريحة مش زي الوصف", "complaint"),
    ("العبوة كانت مفتوحة", "complaint"),
    ("المندوب كان قليل ذوق", "complaint"),
    ("العطر ريحته بتروح بسرعة", "complaint"),
    ("بدي اقدم شكوى", "complaint"),
    ("تجربة سيئة معكم", "complaint"),
    ("الزجاجة مكسورة والعطر مكبوب", "complaint"),
    ("انا زعلان من الخدمة", "complaint"),
    ("العلبة تالفة ومفتوحة", "complaint"),
    ("العطر مو اصلي وفاشل", "complaint"),
    ("معاملة المندوب سيئة للغاية", "complaint"),
    ("عندي مشكلة وشكوى عاجلة", "complaint"),
    ("التغليف سيء ووصل مسرب", "complaint"),
    ("تجربة الشراء سيئة ومش راضي", "complaint"),
    ("الريحة مو ثابتة وخفيفة جدا", "complaint"),
    ("عندي شكوى بخصوص سوء المعاملة", "complaint"),
    ("وصلني منتج تالف ومكسور", "complaint"),
    ("الخدمة عندكم سيئة ولن اطلب مجددا", "complaint"),

    # --- 4. إرجاع واسترداد (return_refund) ---
    ("بدي ارجع العطر", "return_refund"),
    ("كيف ارجع المنتج", "return_refund"),
    ("بدي استرد مصاري", "return_refund"),
    ("بدي ارجع الطلب واخذ فلوسي", "return_refund"),
    ("ما عجبني العطر وبدي ابدله", "return_refund"),
    ("كيف ارجع العطر واسترجع المبلغ", "return_refund"),
    ("بدي استرجاع المبلغ لحسابي", "return_refund"),
    ("شو سياسة الاسترجاع عندكم", "return_refund"),
    ("هل بقدر ارجع المنتج بعد الاستلام", "return_refund"),
    ("بدي ابدل عطر ليل العود بنسمة ياسمين", "return_refund"),
    ("بدي ارجع العطر لانه مو مناسبني", "return_refund"),
    ("كم يوم مسموح للترجيع", "return_refund"),
    ("كيف اعمل طلب استرجاع", "return_refund"),
    ("بدي ارجع الطلبية واسترد كاش", "return_refund"),
    ("بدي استبدل المنتج", "return_refund"),
    ("هل استرجاع العطور متاح", "return_refund"),
    ("طريقة ترجيع المنتج", "return_refund"),
    ("ارجاع البضاعة واسترداد المبلغ", "return_refund"),
    ("بدي ارجع الطلب واسترد فلوسي", "return_refund"),
    ("كيف ارجع عطر اشتريته من عندكم", "return_refund"),

    # --- 5. التوصيل (shipping_info) ---
    ("قديش التوصيل", "shipping_info"),
    ("كم سعر الشحن", "shipping_info"),
    ("التوصيل مجاني", "shipping_info"),
    ("في توصيل للضفة", "shipping_info"),
    ("كم بكلف التوصيل للقدس", "shipping_info"),
    ("بتوصلوا لمناطق الداخل", "shipping_info"),
    ("كم يوم بده التوصيل ليوصل", "shipping_info"),
    ("هل بتشحنوا خارج فلسطين", "shipping_info"),
    ("كم تكلفة التوصيل لرام الله", "shipping_info"),
    ("بتوصلوا على الخليل ونابلس", "shipping_info"),
    ("هل التوصيل مجاني للطلبات الكبيرة", "shipping_info"),
    ("كم مدة الشحن عندكم", "shipping_info"),
    ("لوين بتوصلوا وشو اسعار الشحن", "shipping_info"),
    ("بتشحنوا برا البلد", "shipping_info"),
    ("كم اجار التوصيل", "shipping_info"),
    ("بتوصلوا لبيت لحم وجنين", "shipping_info"),
    ("شروط الشحن المجاني", "shipping_info"),
    ("مدة التوصيل داخل الضفة", "shipping_info"),
    ("كم بياخذ وقت الشحن", "shipping_info"),
    ("تفاصيل التوصيل والاسعار", "shipping_info"),
    ("التوصيل مجاني عندكم للطلبات", "shipping_info"),

    # --- 6. إلغاء الطلب (cancel_order) ---
    ("بدي الغي طلبي", "cancel_order"),
    ("الغاء الطلب", "cancel_order"),
    ("بدي الغي الطلبية", "cancel_order"),
    ("ما بدي الطلب بطلت", "cancel_order"),
    ("بقدر الغي طلبي قبل ما ينشحن", "cancel_order"),
    ("الغولي الطلب لو سمحتوا", "cancel_order"),
    ("كيف الغي طلب طلبته بالغلط", "cancel_order"),
    ("غيرت رايي وبدي الغي الطلب", "cancel_order"),
    ("مش حابب اكمل الطلب الغيه", "cancel_order"),
    ("بطلت اشتري بدي الغاء الطلب", "cancel_order"),
    ("بدي اوقف الطلبية فورا", "cancel_order"),
    ("طلب الغاء الشحنة", "cancel_order"),
    ("هل استطيع الغاء طلبيتي", "cancel_order"),
    ("الغاء الشراء واسترداد الطلب", "cancel_order"),
    ("الغي طلب عطر ليل العود", "cancel_order"),
    ("اريد الغاء الطلب حالا", "cancel_order"),
    ("بدي اكنسل الطلب", "cancel_order"),
    ("كنسل طلبيتي لو سمحت", "cancel_order"),
    ("بدي الغي طلبي فورا", "cancel_order"),
    ("الغاء الاوردر", "cancel_order"),

    # --- 7. مشاكل الدفع (payment_issue) ---
    ("عندي مشكلة بالدفع", "payment_issue"),
    ("الفيزا انخصم منها مرتين", "payment_issue"),
    ("مش راضي يدفع بالبطاقة", "payment_issue"),
    ("عملية الدفع فشلت", "payment_issue"),
    ("بقدر ادفع عند الاستلام", "payment_issue"),
    ("سحبتوا المصاري وما طلع تأكيد طلب", "payment_issue"),
    ("شو طرق الدفع المتوفرة", "payment_issue"),
    ("خصمتوا المبلغ وما اجتني رسالة", "payment_issue"),
    ("الموقع مو راضي يقبل الماستركارد", "payment_issue"),
    ("البطاقة البنكية رفضت الدفع", "payment_issue"),
    ("الدفع الالكتروني معلق", "payment_issue"),
    ("في دفع كاش عند الباب", "payment_issue"),
    ("الدفع مو زابط معي", "payment_issue"),
    ("تم سحب المبلغ بدون تأكيد الشراء", "payment_issue"),
    ("هل تقبلون بطاقات الفيزا", "payment_issue"),
    ("مشكلة بالبطاقة الائتمانية", "payment_issue"),
    ("طريقة الدفع كاش", "payment_issue"),
    ("خطأ في بوابة الدفع", "payment_issue"),
    ("فشلت عملية الدفع بالفيزا", "payment_issue"),
    ("الموقع خصم من حسابي مرتين", "payment_issue"),

    # --- 8. اقتراح عطر (recommendation) ---
    ("شو بتنصحني بعطر حلو", "recommendation"),
    ("اقترح علي عطر فخم", "recommendation"),
    ("بدي عطر رجالي للمناسبات", "recommendation"),
    ("بدي عطر نسائي هادي وناعم", "recommendation"),
    ("شو احلى عطر عندكم", "recommendation"),
    ("اعطيني اقتراح لعطر صيفي خفيف", "recommendation"),
    ("بدي عطر للمساء والسهرات", "recommendation"),
    ("شو افضل عطر شتوي دافي", "recommendation"),
    ("بدي اشتري هدية لامي شو بتنصحني", "recommendation"),
    ("بتنصحني بعطر عود ولا زهري", "recommendation"),
    ("شو اكثر عطر ببيع عندكم", "recommendation"),
    ("اقترح علي شي ريحته فواحة وثابتة", "recommendation"),
    ("بدي عطر ريحته منعشة للصيف", "recommendation"),
    ("شو تنصحني اشتري هدية لزوجتي", "recommendation"),
    ("عطر شبابي حلو وخفيف للدوام", "recommendation"),
    ("بدي عطر بريحة الورد والياسمين", "recommendation"),
    ("اقترح لي عطر خشبي فخم", "recommendation"),
    ("شو احسن عطر عندكم للمناسبات", "recommendation"),
    ("بدي عطر يناسب العيد والاعراس", "recommendation"),
    ("شو بتنصحوني بعطر ثابت وفواح", "recommendation"),

    # --- 9. معلومات المنتج والأسعار (product_info) ---
    ("كم سعر عطر الياسمين", "product_info"),
    ("شو اسعار العطور عندكم", "product_info"),
    ("كم سعر ليل العود", "product_info"),
    ("قديش حجم زجاجة العطر", "product_info"),
    ("كم ملي حجم العبوة", "product_info"),
    ("شو تركيز العطور عندكم", "product_info"),
    ("كم ساعة بدوم العطر", "product_info"),
    ("شو مكونات عطر صندل الصحراء", "product_info"),
    ("في عندكم عينات للتجربة", "product_info"),
    ("كم سعر عطر رذاذ المتوسط", "product_info"),
    ("شو تفاصيل عطر نسمة ياسمين", "product_info"),
    ("العطور عندكم اصلية وثابتة", "product_info"),
    ("كم سعر عينة العطر", "product_info"),
    ("شو مواصفات عطر ليل العود", "product_info"),
    ("قديش حجم العلبة بالمللي", "product_info"),
    ("بكم عطر صندل الصحراء", "product_info"),
    ("شو قاعدة عطر الياسمين", "product_info"),
    ("كم ثبات عطر رذاذ المتوسط", "product_info"),
    ("اسعار العينات كام", "product_info"),
    ("معلومات عن مكونات العطور", "product_info"),
    ("كم سعر العطر عندكم", "product_info"),
    ("بكم زجاجة العطر 100 مل", "product_info"),

    # --- 10. وداع وشكر (goodbye) ---
    ("شكرا", "goodbye"),
    ("مع السلامة", "goodbye"),
    ("يسلمو كتير", "goodbye"),
    ("شكرا الك ما قصرت", "goodbye"),
    ("باي", "goodbye"),
    ("بشوفكم على خير", "goodbye"),
    ("في امان الله", "goodbye"),
    ("شكرا جزيلا لمساعدتك", "goodbye"),
    ("تسلم غلبتك معي", "goodbye"),
    ("تشرفنا بمعرفتكم", "goodbye"),
    ("الف شكر باي", "goodbye"),
    ("يسلمو ايديك مع السلامة", "goodbye"),
    ("يعطيك الصحة باي", "goodbye"),
    ("شكرا جزيلا لك", "goodbye"),
    ("الى اللقاء", "goodbye"),
    ("شكرا على الخدمة الرائعة", "goodbye"),
    ("يسلموا", "goodbye"),
    ("مشكورين ويعطيكم العافية باي", "goodbye"),
    ("شكرا مع السلامة", "goodbye"),

    # --- 11. خارج النطاق (out_of_scope) ---
    ("حللي مسألة رياضيات", "out_of_scope"),
    ("شو رايك بالسياسة", "out_of_scope"),
    ("بدك تتجوزني", "out_of_scope"),
    ("وين احسن مطعم", "out_of_scope"),
    ("اكتبي قصيدة", "out_of_scope"),
    ("سعر الدولار اليوم", "out_of_scope"),
    ("شو عاصمة فرنسا", "out_of_scope"),
    ("مين رئيس امريكا", "out_of_scope"),
    ("كيف الجو اليوم برا", "out_of_scope"),
    ("احكيلي نكتة تضحك", "out_of_scope"),
    ("كم الساعة هلأ", "out_of_scope"),
    ("شو بتعرف عن الذكاء الاصطناعي", "out_of_scope"),
    ("اعطيني وصفة كيكة الشوكولاتة", "out_of_scope"),
    ("مين فاز بمباراة امبارح", "out_of_scope"),
    ("لخصلي كتاب تاريخ", "out_of_scope"),
    ("كم عدد سكان العالم", "out_of_scope"),
    ("برمجلي موقع انترنت", "out_of_scope"),
    ("من اخترع الكهرباء", "out_of_scope"),
    ("كيف اصلح سيارتي", "out_of_scope"),
    ("شو طبختك المفضلة", "out_of_scope"),
    ("ما هي عاصمة ايطاليا", "out_of_scope"),
    ("كم سعر الذهب اليوم", "out_of_scope"),

    # --- 12. طلب التحدث مع موظف (human_agent) ---
    ("بدي احكي مع موظف", "human_agent"),
    ("حولني لخدمة العملاء", "human_agent"),
    ("بدي انسان حقيقي يرد علي", "human_agent"),
    ("بدي احكي مع بني آدم", "human_agent"),
    ("ما بدي بوت حولني على الدعم", "human_agent"),
    ("في حدا من خدمة الزبائن موجود", "human_agent"),
    ("بدي رقم موظف المبيعات", "human_agent"),
    ("تواصل مع شخص حقيقي", "human_agent"),
    ("حولني للمشرف او خدمة العملاء", "human_agent"),
    ("بدي اتكلم مع ممثل خدمة عملاء", "human_agent"),
    ("اريد التحدث مع خدمة الزبائن", "human_agent"),
    ("حول المكالمة لموظف", "human_agent"),
    ("بدي اكلم شخص بشري", "human_agent"),
    ("ممكن موظف يتواصل معي", "human_agent"),
    ("بدي الدعم الفني البشري", "human_agent"),
    ("حولني للانسان المسؤول", "human_agent"),
    ("بدي ممثل مبيعات يكلمني", "human_agent"),
]

# ==========================================================
# 3) تدريب نموذج Naive Bayes
# ==========================================================
sentences = [s for s, _ in TRAINING_DATA]
labels = [i for _, i in TRAINING_DATA]

# تقييم النموذج باستخدام train_test_split و classification_report
try:
    X_train, X_test, y_train, y_test = train_test_split(
        sentences, labels, test_size=0.20, random_state=42, stratify=labels
    )
    eval_model = make_pipeline(
        TfidfVectorizer(preprocessor=normalize, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
        MultinomialNB(alpha=0.1),
    )
    eval_model.fit(X_train, y_train)
    y_pred = eval_model.predict(X_test)
    print("\n" + "=" * 55)
    print("تقرير تصنيف النموذج (Classification Report):")
    print("=" * 55)
    print(classification_report(y_test, y_pred, digits=3, zero_division=0))
    print("=" * 55 + "\n")
except Exception as e:
    print(f"Evaluation note: {e}")

# تدريب النموذج على كامل البيانات لخدمة الزوار بأعلى دقة
# المقاطع الحرفية (char n-grams) أفضل للعامية العربية لأنها تتحمل
# الأخطاء الإملائية والسوابق مثل (ال، و، ب) دون حاجة لتجذيع الكلمات
model = make_pipeline(
    TfidfVectorizer(preprocessor=normalize, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
    MultinomialNB(alpha=0.1),
)
model.fit(sentences, labels)

CONFIDENCE_THRESHOLD = 0.30  # أقل من هذا = البوت غير واثق فيرد رداً احتياطياً

def classify(message):
    norm_msg = normalize(message)
    if not norm_msg:
        return "out_of_scope", 0.0, []
    probs = model.predict_proba([norm_msg])[0]
    ranked = sorted(zip(model.classes_, probs), key=lambda x: x[1], reverse=True)
    best_intent, confidence = ranked[0]
    return best_intent, float(confidence), ranked

# ==========================================================
# 4) بيانات المتجر والردود
# ==========================================================
PERFUMES = {
    "oud": {
        "name": "ليل العود",
        "family": "شرقي، عود",
        "top": "زعفران، هيل",
        "heart": "ورد طائفي",
        "base": "عود، عنبر",
        "price": 340,
        "wear": "10-12 ساعة",
        "pitch": "دافي وعميق للمساء والمناسبات",
    },
    "floral": {
        "name": "نسمة ياسمين",
        "family": "زهري",
        "top": "زهر البرتقال",
        "heart": "ياسمين، فل",
        "base": "مسك أبيض",
        "price": 260,
        "wear": "6-8 ساعات",
        "pitch": "ناعم ومشرق، هدية آمنة لمن تحب الزهور",
    },
    "woody": {
        "name": "صندل الصحراء",
        "family": "خشبي",
        "top": "برغموت",
        "heart": "صندل، أرز",
        "base": "فانيلا، عنبر",
        "price": 290,
        "wear": "8-10 ساعات",
        "pitch": "خشبي متوازن يناسب الرجال والنساء",
    },
    "fresh": {
        "name": "رذاذ المتوسط",
        "family": "منعش",
        "top": "ليمون، نعناع",
        "heart": "ملح البحر، مريمية",
        "base": "أرز أبيض",
        "price": 220,
        "wear": "4-6 ساعات",
        "pitch": "خفيف ومنعش للصيف والعمل",
    },
}

FAMILY_WORDS = {
    "oud": ["شرقي", "عود", "بخور", "زعفران", "ثقيل", "مسا"],
    "floral": ["زهري", "ورد", "ياسمين", "ناعم", "نسائي", "زهور"],
    "woody": ["خشبي", "صندل", "دافي", "دافئ", "عنبر", "فانيلا", "رجالي"],
    "fresh": ["منعش", "صيف", "خفيف", "بحر", "حمضي", "شغل", "رياض"],
}

FAMILY_CHIPS = ["شرقي وعود", "زهري", "خشبي", "منعش"]

# طلبات تجريبية للتجربة
SAMPLE_ORDERS = {
    "48213": {"state": "shipped", "text": "خرجت مع المندوب قبل 3 ساعات، ومتوقع تسليمها اليوم بين 4 و6 مساءً."},
    "51007": {"state": "processing", "text": "قيد التجهيز في مستودعنا، وستُشحن خلال 24 ساعة."},
    "39950": {"state": "delivered", "text": "وصلت يوم 30 أكتوبر وتم استلامها."},
}

REPLIES = {
    "greeting": (
        "أهلاً بك في عبق! أنا المساعد الآلي. أستطيع مساعدتك في تتبع طلبك، والإرجاع، والتوصيل، والدفع، أو اقتراح عطر يناسبك."
    ),
    "order_status": (
        "بكل سرور. ما رقم طلبك؟ تجده في رسالة تأكيد الطلب (مثلاً 48213)."
    ),
    "complaint": (
        "نأسف جداً لما حصل، هذه ليست التجربة التي نريدها لك. سجلت شكواك، وسيتواصل معك أحد موظفينا خلال 24 ساعة. إن أرسلت رقم الطلب أرفقه بالشكوى."
    ),
    "return_refund": (
        "يمكنك إرجاع العطر خلال 14 يوماً من الاستلام بشرط أن تكون العبوة مغلقة بختمها. من صفحة «طلباتي» اختر «إرجاع منتج» وسيمر المندوب لاستلامه.\nالمبلغ يعود إلى وسيلة الدفع الأصلية خلال 5-7 أيام عمل."
    ),
    "shipping_info": (
        "التوصيل مجاني للطلبات فوق 200 ₪. حالياً لا نشحن خارج فلسطين.\nالتوصيل داخل الضفة 20 ₪ خلال 2-3 أيام عمل، وإلى القدس والداخل 30 ₪ خلال 2-4 أيام."
    ),
    "cancel_order": (
        "يمكن إلغاء الطلب ما دام لم يُشحن بعد. أرسل لي رقم الطلب وأتحقق لك."
    ),
    "payment_issue": (
        "نقبل الدفع عند الاستلام وبطاقات فيزا وماستركارد.\nإن خُصم المبلغ مرتين أو كان خاطئاً، أرسل رقم الطلب وسيفحصه قسم المحاسبة خلال يومي عمل."
    ),
    "recommendation": (
        "يسعدني ذلك! أي طابع تفضل؟"
    ),
    "product_info": (
        "جميع عطورنا أصلية من إنتاج عبق، بتركيز ماء العطر 20% وعبوة 100 مل. يدوم العطر من 4 إلى 12 ساعة حسب نوعه.\nتتوفر عينة 2 مل من كل عطر بـ 10 ₪."
    ),
    "human_agent": (
        "حاضر، سأحولك إلى أحد موظفي خدمة العملاء. مدة الانتظار عادة أقل من 5 دقائق خلال ساعات العمل (السبت-الخميس، 9-6)."
    ),
    "goodbye": (
        "العفو! يسعدنا خدمتك دائماً. يومك معطر."
    ),
    "out_of_scope": (
        "أنا المساعد الآلي لمتجر عبق للعطور فقط 🌸. يمكنني مساعدتك في كل ما يتعلق بعطورنا، الأسعار، التوصيل، وحالة طلباتك. هل لديك استفسار يخص متجرنا؟"
    ),
}

FALLBACK = "عذراً، لم أفهم طلبك تماماً. أستطيع المساعدة في: حالة الطلب، الإرجاع، التوصيل، الإلغاء، الدفع، الشكاوى، أو اقتراح عطر. هل يمكنك إعادة صياغة سؤالك؟"
HANDOFF = "ما زلت غير متأكد مما تحتاجه، لذلك حوّلت محادثتك إلى أحد موظفي خدمة العملاء، وسيرد عليك قريباً."
NEEDS_ORDER = {"order_status", "complaint", "cancel_order", "payment_issue"}

INTENT_AR = {
    "greeting": "تحية",
    "order_status": "حالة الطلب",
    "complaint": "شكوى",
    "return_refund": "إرجاع واسترداد",
    "shipping_info": "التوصيل",
    "cancel_order": "إلغاء الطلب",
    "payment_issue": "الدفع",
    "recommendation": "اقتراح عطر",
    "product_info": "معلومات المنتج",
    "human_agent": "موظف",
    "goodbye": "وداع",
    "out_of_scope": "خارج النطاق",
}

# ==========================================================
# 5) منطق توليد الردود والتعامل مع السياق
# ==========================================================
def generate_reply(raw_message, intent, confidence, ranked):
    norm_msg = normalize(raw_message)
    fallback_count = session.get("fallback_count", 0)

    # 1. فحص عتبة الثقة (Confidence Threshold)
    if confidence < CONFIDENCE_THRESHOLD:
        fallback_count += 1
        session["fallback_count"] = fallback_count
        if fallback_count >= 2:
            session["fallback_count"] = 0
            return HANDOFF, [], True
        return FALLBACK, [], True

    # تصفير عداد الإخفاق عند التعرف الموثوق
    session["fallback_count"] = 0

    # 2. الاستفسار خارج النطاق (out_of_scope)
    if intent == "out_of_scope":
        return REPLIES["out_of_scope"], [], False

    # 3. معالجة أرقام الطلبات عند توفرها (Order Lookup)
    order_match = re.search(r"\b(\d{5})\b", raw_message)
    if order_match:
        order_num = order_match.group(1)
        if order_num in SAMPLE_ORDERS:
            order_info = SAMPLE_ORDERS[order_num]
            if intent == "cancel_order":
                if order_info["state"] == "delivered":
                    return f"طلبك رقم #{order_num} تم تسليمه بالفعل ولا يمكن إلغاؤه، لكن يمكنك طلب إرجاعه خلال 14 يوماً وفق سياسة الإرجاع.", [], False
                elif order_info["state"] == "shipped":
                    return f"طلبك رقم #{order_num} خرج مع المندوب وفي طريقه إليك. يمكنك رفض الاستلام عند وصوله ليتم إلغاؤه وإعادته للمتجر.", [], False
                else:
                    return f"تم تسجيل طلب إلغاء لطلبك رقم #{order_num} بنجاح قبل بدء الشحن.", [], False
            else:
                return f"حالة طلبك رقم #{order_num}: {order_info['text']}", [], False
        else:
            if intent in ["order_status", "cancel_order"]:
                return f"لم نجد طلباً مسجلاً برقم #{order_num}. يرجى التأكد من كتابة الرقم المكون من 5 أرقام كما في رسالة التأكيد (مثلاً 48213).", [], False

    # 4. اقتراح العطور حسب الطابع (recommendation)
    if intent == "recommendation":
        matched_perfumes = []
        for p_key, p_data in PERFUMES.items():
            words = FAMILY_WORDS.get(p_key, [])
            if any(w in norm_msg for w in words):
                matched_perfumes.append(p_data)
        if matched_perfumes:
            reply_lines = ["بناءً على طلبك، نقترح عليك من مجموعتنا:"]
            for p in matched_perfumes:
                reply_lines.append(f"✨ {p['name']} ({p['family']}) - {p['price']} ₪\n{p['pitch']}\nالمكونات: قمة العطر ({p['top']})، القلب ({p['heart']})، القاعدة ({p['base']}).")
            return "\n\n".join(reply_lines), FAMILY_CHIPS, False
        return REPLIES["recommendation"], FAMILY_CHIPS, False

    # 5. معلومات المنتج والأسعار للعطور المحددة (product_info)
    if intent == "product_info":
        for p_key, p_data in PERFUMES.items():
            keywords = [p_data["name"].lower(), p_key] + FAMILY_WORDS.get(p_key, [])
            if any(normalize(kw) in norm_msg for kw in keywords if len(kw) > 2):
                desc = (
                    f"عطر {p_data['name']} ({p_data['family']}):\n"
                    f"• السعر: {p_data['price']} ₪ (حجم العبوة: 100 مل)\n"
                    f"• الثبات والتركيز: تركيز ماء عطر (Eau de Parfum)، يدوم {p_data['wear']}.\n"
                    f"• النوتات العطرية: {p_data['top']} / {p_data['heart']} / {p_data['base']}.\n"
                    f"• الطابع: {p_data['pitch']}."
                )
                return desc, [], False
        return REPLIES["product_info"], [], False

    # 6. باقي الردود المباشرة
    reply = REPLIES.get(intent, FALLBACK)
    chips = FAMILY_CHIPS if intent == "recommendation" else []
    return reply, chips, False

# ==========================================================
# 6) نقاط نهاية Flask (Endpoints)
# ==========================================================
@app.route("/")
def index():
    return render_template("index.html", perfumes=PERFUMES, chips=FAMILY_CHIPS)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({
            "reply": "يرجى كتابة رسالة لنتمكن من مساعدتك.",
            "intent": "out_of_scope",
            "intent_ar": "غير محدد",
            "confidence": 0.0,
            "confidence_pct": 0,
            "next_intent": "",
            "next_intent_ar": "",
            "next_confidence_pct": 0,
            "chips": [],
            "is_fallback": True
        })

    best_intent, confidence, ranked = classify(message)
    reply, chips, is_fallback = generate_reply(message, best_intent, confidence, ranked)

    next_intent = ranked[1][0] if len(ranked) > 1 else ""
    next_conf = ranked[1][1] if len(ranked) > 1 else 0.0

    return jsonify({
        "reply": reply,
        "intent": best_intent,
        "intent_ar": INTENT_AR.get(best_intent, best_intent),
        "confidence": round(confidence, 4),
        "confidence_pct": int(round(confidence * 100)),
        "next_intent": next_intent,
        "next_intent_ar": INTENT_AR.get(next_intent, next_intent),
        "next_confidence_pct": int(round(next_conf * 100)),
        "chips": chips,
        "is_fallback": is_fallback
    })

@app.route("/classify", methods=["POST"])
def classify_endpoint():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"error": "Empty message"}), 400

    best_intent, confidence, ranked = classify(message)
    reply, _, is_fallback = generate_reply(message, best_intent, confidence, ranked)

    return jsonify({
        "message": message,
        "intent": best_intent,
        "intent_ar": INTENT_AR.get(best_intent, best_intent),
        "confidence": round(confidence, 4),
        "confidence_percentage": f"{confidence * 100:.1f}%",
        "reply": reply,
        "is_fallback": is_fallback
    })

@app.route("/reset", methods=["POST"])
def reset_session():
    session.clear()
    return jsonify({"status": "success", "message": "تم تصفير الجلسة بنجاح"})

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)

