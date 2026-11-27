# -*- coding: utf-8 -*-
"""
Evaluation and training script for Abq Perfume Store Chatbot.
Computes train_test_split and classification_report with real metrics.
"""
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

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

def evaluate_model():
    sentences = [s for s, _ in TRAINING_DATA]
    labels = [i for _, i in TRAINING_DATA]

    print(f"Total training examples: {len(sentences)}")
    print(f"Number of classes: {len(set(labels))}")

    # Stratified split 80% train, 20% test
    X_train, X_test, y_train, y_test = train_test_split(
        sentences, labels, test_size=0.20, random_state=42, stratify=labels
    )
    print(f"Training split size: {len(X_train)}, Testing split size: {len(X_test)}")

    pipeline = make_pipeline(
        TfidfVectorizer(preprocessor=normalize, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
        MultinomialNB(alpha=0.1)
    )

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    acc = accuracy_score(y_test, y_pred)
    print(f"\nModel Accuracy on Test Set: {acc:.4f} ({acc*100:.2f}%)\n")

    report = classification_report(y_test, y_pred, digits=3, zero_division=0)
    print("=== CLASSIFICATION REPORT ===")
    print(report)

    # Train production pipeline on full dataset
    prod_pipeline = make_pipeline(
        TfidfVectorizer(preprocessor=normalize, analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True),
        MultinomialNB(alpha=0.1)
    )
    prod_pipeline.fit(sentences, labels)

    # Test the required test cases
    test_queries = [
        "مرحبا",
        "وين طلبي؟",
        "بدي أرجع العطر",
        "عندي مشكلة بالدفع",
        "كم سعر عطر الياسمين؟",
        "شو بتنصحني بعطر حلو؟",
        "بدي ألغي طلبي",
        "التوصيل مجاني؟",
        "يعطيكم العافية",
        "شو عاصمة فرنسا؟"
    ]

    CONFIDENCE_THRESHOLD = 0.30

    print("\n=== EVALUATION OF MANDATORY TEST CASES ===")
    print(f"{'الرسالة':<25} | {'النية المتوقعة':<16} | {'النية المتنبأة':<16} | {'الثقة':<8} | {'فوق العتبة؟'}")
    print("-" * 85)

    for q in test_queries:
        norm_q = normalize(q)
        probs = prod_pipeline.predict_proba([norm_q])[0]
        ranked = sorted(zip(prod_pipeline.classes_, probs), key=lambda x: x[1], reverse=True)
        pred_intent, conf = ranked[0]
        is_above = "نعم" if conf >= CONFIDENCE_THRESHOLD else "لا (Fallback)"
        print(f"{q:<25} | {pred_intent:<16} | {conf:.3f} ({conf*100:4.1f}%) | {is_above}")

if __name__ == "__main__":
    evaluate_model()
