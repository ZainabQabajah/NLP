# -*- coding: utf-8 -*-
import os
import sys
from flask import Flask, render_template, request, jsonify

# Set console encoding for Arabic support
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

app = Flask(__name__)

# Import chatbot logic from app.py or ass5.py without duplicating code
try:
    from app import respond, detect_intent
    print("[INFO] تم استيراد دالة respond بنجاح من app.py")
except ImportError:
    try:
        from ass5 import respond, detect_intent
        print("[INFO] تم استيراد دالة respond بنجاح من ass5.py")
    except ImportError as e:
        print(f"[ERROR] تعذر استيراد دالة respond: {e}")
        def respond(msg):
            return "عذراً، حدث خطأ في ربط الشات بوت بالخادم."
        def detect_intent(msg):
            return "unknown"

@app.route('/')
def home():
    """عرض واجهة المستخدم الخاصة بالشات بوت"""
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """نقطة النهاية (API) لاستقبال رسائل المستخدم وتوليد الردود"""
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({
                'success': False,
                'error': 'صيغة الطلب غير صحيحة، يرجى إرسال بيانات بصيغة JSON.'
            }), 400

        user_message = data.get('message', '')
        if not isinstance(user_message, str):
            return jsonify({
                'success': False,
                'error': 'محتوى الرسالة يجب أن يكون نصاً.'
            }), 400

        user_message = user_message.strip()

        # التحقق من صحة المدخلات
        if not user_message:
            return jsonify({
                'success': False,
                'error': 'الرجاء كتابة رسالة قبل الإرسال.'
            }), 400

        if len(user_message) > 500:
            return jsonify({
                'success': False,
                'error': 'الرسالة طويلة جداً، يرجى كتابة استفسار موجز (أقل من 500 حرف).'
            }), 400

        # استدعاء دالة الشات بوت الأصلية
        reply = respond(user_message)
        
        # استنتاج النية لعرض تفاصيل اختيارية
        try:
            intent = detect_intent(user_message)
        except Exception:
            intent = 'unknown'

        return jsonify({
            'success': True,
            'reply': reply,
            'intent': intent
        })

    except Exception as exc:
        print(f"[ERROR] خطأ أثناء معالجة الرسالة: {exc}")
        return jsonify({
            'success': False,
            'error': 'حدث خطأ في الخادم أثناء معالجة طلبك. الرجاء المحاولة مرة أخرى.'
        }), 500

if __name__ == '__main__':
    print("=" * 60)
    print("🚀 خادم شات بوت جامعة بوليتكنك فلسطين يعمل الآن!")
    print("📍 افتح الرابط في المتصفح: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host='127.0.0.1', port=5000, debug=True)
