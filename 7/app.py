# -*- coding: utf-8 -*-
"""
Al-Quds Restaurant Chatbot - Flask Web Application
Assignment #7 - Natural Language Processing
Runs on http://127.0.0.1:5000
"""

import os
import sys
import json
from pathlib import Path

# Ensure dependencies from local or venv environments can be loaded
BASE_DIR = Path(__file__).parent
extra_site_packages = [
    r"C:\Users\PC\Downloads\ppu_exchange_chatbot\.venv\Lib\site-packages",
    str(BASE_DIR / ".venv" / "Lib" / "site-packages"),
]
for p in extra_site_packages:
    if p not in sys.path and Path(p).exists():
        sys.path.insert(0, p)

from flask import Flask, render_template, request, jsonify, session
from chatbot import bot, KB_DATA, RESERVATIONS_PATH

app = Flask(__name__)
app.secret_key = "restaurant_alquds_secret_key_assignment7"


@app.route("/")
def index():
    """Render the main Al-Quds Restaurant landing page with the chatbot widget."""
    return render_template("index.html", restaurant=KB_DATA.get("restaurant_info", {}))


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Chat API endpoint.
    Expects JSON: { "message": str, "session_id": str (optional) }
    """
    data = request.get_json(force=True, silent=True) or {}
    user_message = data.get("message", "").strip()
    session_id = data.get("session_id")

    if not session_id:
        # Fall back to flask cookie session or default
        if "user_id" not in session:
            session["user_id"] = os.urandom(8).hex()
        session_id = session["user_id"]

    if not user_message:
        return jsonify({
            "reply": "الرجاء كتابة رسالة صالحة.",
            "state": "IDLE"
        })

    response = bot.process_message(session_id, user_message)
    return jsonify(response)


@app.route("/api/reset", methods=["POST"])
def reset():
    """Reset the current conversation session."""
    data = request.get_json(force=True, silent=True) or {}
    session_id = data.get("session_id") or session.get("user_id", "default")
    bot.reset_session(session_id)
    return jsonify({
        "status": "success",
        "message": "تمت إعادة تعيين الجلسة بنجاح.",
        "reply": "أهلاً بك مجدداً في مطعم القدس!\nاختر: 1) حجز طاولة 2) استفسارات عامة"
    })


@app.route("/api/reservations", methods=["GET"])
def get_reservations():
    """Return all confirmed reservations."""
    if RESERVATIONS_PATH.exists():
        try:
            with open(RESERVATIONS_PATH, "r", encoding="utf-8") as f:
                res = json.load(f)
            return jsonify({"reservations": res})
        except Exception:
            return jsonify({"reservations": []})
    return jsonify({"reservations": []})


@app.route("/api/info", methods=["GET"])
def get_info():
    """Return restaurant metadata and knowledge base summary."""
    return jsonify({
        "restaurant_info": KB_DATA.get("restaurant_info", {}),
        "passages_count": len(KB_DATA.get("passages", []))
    })


if __name__ == "__main__":
    print("=" * 65)
    print("  مساعد مطعم القدس - حجز طاولات واستفسارات (Assignment #7)")
    print("  Server running at: http://127.0.0.1:5000")
    print("=" * 65)
    app.run(host="127.0.0.1", port=5000, debug=True)
