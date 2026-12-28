# واجب 13: Telegram-Render، بوت خدمة عملاء على تيليجرام

بوت لمتجر «زيتونة» يرد على أسئلة الزبائن داخل تيليجرام: حالة الطلب، والشكاوى، وساعات العمل، ومعها التوصيل والإرجاع والدفع. الكود على GitHub، وRender يشغّله على عنوان عام يستطيع تيليجرام الوصول إليه.

## المتطلب من الواجب وأين تحقق

| المطلوب | أين هو |
|---|---|
| حالة الطلب | `order_status` في `bot_logic.py`، والطلبات التجريبية من 1001 إلى 1004 |
| الشكاوى | `waiting_for_complaint` في `respond`: يطلب التفاصيل ثم يعطي رقماً للشكوى |
| ساعات العمل | `business_hours`، وتقول أيضاً هل المتجر مفتوح الآن |
| نمط الـ webhook من الشابتر | `extract_message` و`send_telegram_reply` والمسار `/webhook` في `app.py` |
| Git وGitHub | هذا المستودع، و`.gitignore` يمنع رفع ملف `.env` |
| عنوان عام على Render | الخطوات في الأسفل |

## كيف يعمل

1. يكتب الزبون رسالة، فيرسلها تيليجرام إلى `/webhook` على شكل JSON اسمه update.
2. `extract_message` تأخذ منه رقم المحادثة والنص.
3. `respond` تجد نية الزبون من الكلمات وتبني الرد. هي لا تعرف شيئاً عن تيليجرام.
4. `send_telegram_reply` ترسل الرد إلى تيليجرام.

الصفحة الرئيسية `/` فيها نفس البوت، وتعرض الـ update والرد. تنفع للتجربة بدون تيليجرام.

## التشغيل على الجهاز

على Windows: نقرتان على `run.bat`. أو يدوياً:

```
pip install -r requirements.txt
python -m uvicorn app:app --port 8013
```

الصفحة على http://127.0.0.1:8013

## النشر على Render

1. في تيليجرام: افتح `@BotFather`، وأرسل `/newbot`، ثم اختر اسماً ومعرّفاً ينتهي بـ `bot`. سيعطيك الـ token.
2. في https://dashboard.render.com اختر New ثم Web Service، واربط حساب GitHub، واختر المستودع.
3. الإعدادات:

   | الخانة | القيمة |
   |---|---|
   | Branch | `main` |
   | Root Directory | `13` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `uvicorn app:app --host 0.0.0.0 --port $PORT` |
   | Compute | `$0 / month` (المجاني) |
   | Environment Variables | `TELEGRAM_TOKEN` وقيمته الـ token |

4. اضغط Deploy web service. عند التشغيل يسجّل البوت عنوانه عند تيليجرام وحده (`setWebhook`)، لأن Render يعطيه العنوان في `RENDER_EXTERNAL_URL`.

الخطة المجانية تنام عند عدم الاستخدام، فقد يتأخر أول رد نحو دقيقة.

## (اختياري) تجربة تيليجرام من الجهاز عبر ngrok

انسخ `.env.example` إلى `.env` وضع الـ token فيه، وشغّل الخادم، ثم:

```
ngrok http 8013
python set_webhook.py https://your-address.ngrok-free.dev
```

البوت الواحد يرتبط بعنوان واحد فقط: إما ngrok أو Render. للرجوع إلى Render أعد النشر من Manual Deploy.

## الفحص

```
pip install httpx
python test_bot.py
```

37 فحصاً بدون token حقيقي وبدون إنترنت، لأن `requests.post` مستبدلة ببديل وهمي كما في الشابتر. النتيجة 37 من 37.

**حدود الحل:** الفهم بالكلمات المفتاحية وليس بالمعنى. والشكاوى في الذاكرة وتُطبع في سجل الخادم، فإعادة التشغيل تمسحها. التخزين الدائم هو موضوع واجب 14.
