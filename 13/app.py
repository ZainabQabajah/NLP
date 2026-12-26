# Assignment 13 (Telegram-Render): a customer service bot on Telegram, deployed on Render
# (follows Chapter 13: extract_message, send_telegram_reply and the /webhook route)
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import requests
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse

from bot_logic import BUTTONS, respond

FOLDER = Path(__file__).parent
TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/{method}"
sys.stdout.reconfigure(encoding="utf-8")   # Windows cannot always print an Arabic complaint without it

# The token is a secret: it comes from .env on this computer and from the
# Environment Variables page on Render, never from the code
load_dotenv(FOLDER / ".env")
BOT_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()


# ---------- 1. Read an incoming update (Code 13.2) ----------
def extract_message(update):
    message = update["message"]
    chat_id = message["chat"]["id"]
    text = message.get("text", "")   # a photo or a sticker has no text
    return chat_id, text


# ---------- 2. Call Telegram (Code 13.3) ----------
def call_telegram(token, method, payload):
    url = TELEGRAM_API_URL.format(token=token, method=method)
    try:
        result = requests.post(url, json=payload, timeout=15).json()
        if not result.get("ok"):
            print(method, "refused:", result.get("description"), flush=True)
        return result
    except requests.RequestException as error:
        # Only the type of the error: its full text contains the URL, and the token with it
        print(method, "failed:", type(error).__name__, flush=True)


def send_telegram_reply(token, chat_id, text):
    keyboard = {"keyboard": [[button] for button in BUTTONS], "resize_keyboard": True}
    return call_telegram(token, "sendMessage",
                         {"chat_id": chat_id, "text": text, "reply_markup": keyboard})


def set_webhook(public_url):
    webhook = public_url.rstrip("/") + "/webhook"
    print("Registering the webhook:", webhook, flush=True)
    return call_telegram(BOT_TOKEN, "setWebhook", {"url": webhook})


# ---------- 3. The server ----------
@asynccontextmanager
async def lifespan(app):
    # Render tells the app its public address, so the bot registers itself after every deploy
    public_url = os.getenv("RENDER_EXTERNAL_URL")
    if BOT_TOKEN and public_url:
        set_webhook(public_url)
    yield


app = FastAPI(title="Telegram-Render", lifespan=lifespan)


@app.post("/webhook")
def telegram_webhook(update: dict):
    if "message" in update:   # Telegram also reports other events, such as an edited message
        chat_id, text = extract_message(update)
        send_telegram_reply(BOT_TOKEN, chat_id, respond(chat_id, text))
    return {"ok": True}


# The web page sends the same kind of update, but gets the reply back instead of Telegram
@app.post("/chat")
def web_chat(update: dict):
    chat_id, text = extract_message(update)
    return {"chat_id": chat_id, "text": respond(f"web-{chat_id}", text)}


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FOLDER / "index.html")
