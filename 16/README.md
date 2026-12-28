# واجب 16: بوت واتساب لمخبز سمسم

بوت يجيب زبائن «مخبز سمسم» (اسم للتجربة، والأسعار والعنوان أيضاً) على واتساب: ساعات العمل، والموقع، والتوصيل، والأسعار، والدفع وغيرها. الأسئلة في SQLite، والبحث بـ Whoosh، والرد بصيغة TwiML، والخادم على Render.

## المتطلب من الواجب وأين تحقق

| المطلوب | أين هو |
|---|---|
| عشرة أسئلة على الأقل في جدول SQLite | 17 سؤالاً في `faqs.csv`، وتدخل الجدول في `load_faqs` في `faq.py` |
| أفضل تطابق بـ Whoosh كما في القسم 4 | `build_faq_index` و`find_answer` في `faq.py` |
| رد TwiML بـ `MessagingResponse` | `twiml_reply` في `app.py` |
| مسار `/whatsapp-webhook` يقرأ `Body` و`From` | `whatsapp_webhook` في `app.py` |
| GitHub وRender وTwilio Sandbox | الخطوات في الأسفل |

## كيف يعمل

```
الزبون -> واتساب (Meta) -> Twilio -> Render: هذا الكود -> Twilio -> واتساب -> الزبون
```

1. يرسل Twilio الرسالة إلى `/whatsapp-webhook` كحقول نموذج (form)، وليس JSON مثل تيليجرام.
2. `find_answer` تبحث عن أقرب سؤال. إذا كانت النتيجة أقل من `threshold` يعتذر البوت ويقترح أسئلة.
3. `twiml_reply` تضع الجواب في XML اسمه TwiML، وTwilio يوصله إلى الزبون.

**ثلاثة فروق عن كود الشابتر:**

- `normalize` توحّد الكتابة العربية وتحذف «ال»، فتصبح «التوصيل» و«توصيل» كلمة واحدة. وعمود `keywords` فيه كلمات أخرى يستخدمها الناس، مثل «دليفري».
- كلمات السؤال مثل «قديش» و«وين» لا تدخل في البحث. بدون ذلك كان «قديش سعر البيتزا؟» يعيد سعر الخبز.
- `only_twilio` تتحقق من توقيع Twilio، لأن العنوان عام ويستطيع أي شخص أن يرسل إليه.

## التشغيل على الجهاز

على Windows: نقرتان على `run.bat`. أو يدوياً:

```
pip install -r requirements.txt
python -m uvicorn app:app --port 8016
```

الصفحة على http://127.0.0.1:8016 للتجربة بدون واتساب، وتعرض رد الـ TwiML كما يستلمه Twilio.

## النشر على Render

في https://dashboard.render.com اختر New ثم Web Service، ثم المستودع، وهذه الإعدادات:

| الخانة | القيمة |
|---|---|
| Branch | `main` |
| Root Directory | `16` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app:app --host 0.0.0.0 --port $PORT` |
| Compute | `$0 / month` (المجاني) |
| Environment Variables | `TWILIO_AUTH_TOKEN` وقيمته الـ Auth Token من الصفحة الأولى في Twilio Console |

الخطة المجانية تنام عند عدم الاستخدام، وTwilio لا ينتظر أكثر من 15 ثانية. افتح صفحة البوت قبل أول رسالة لتوقظه.

## الربط بواتساب (Twilio Sandbox)

1. افتح حساباً مجانياً في https://www.twilio.com/try-twilio
2. من القائمة: Messaging ثم Try it out ثم Send a WhatsApp message.
3. من هاتفك أرسل على واتساب عبارة `join` مع الكلمتين الظاهرتين في الصفحة إلى رقم الـ Sandbox.
4. في تبويب Sandbox settings، ضع في خانة **When a message comes in** عنوان Render ثم `/whatsapp-webhook`، والطريقة `POST`، واضغط Save.
5. أرسل من هاتفك: «متى بتفتحوا؟»

## الفحص

```
pip install httpx
python test_bot.py
```

45 فحصاً بدون Twilio وبدون إنترنت، بنفس حقول Twilio ونفس توقيعه. النتيجة 45 من 45.

**حدود الحل:** البحث بالكلمات وليس بالمعنى، فكلمة ليست في `faqs.csv` لن تُفهم. الحل إضافتها إلى عمود `keywords`.
