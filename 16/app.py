# Assignment 16: a WhatsApp FAQ bot for a bakery, through Twilio and deployed on Render
# (follows Chapter 16: SQLite + Whoosh behind a FastAPI /whatsapp-webhook that answers in TwiML)
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, Response
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

from faq import build_faq_index, find_answer, get_faqs, load_faqs

FOLDER = Path(__file__).parent
sys.stdout.reconfigure(encoding="utf-8")   # Windows cannot always print an Arabic message without it
FALLBACK = ("عذراً، لم أجد جواباً لسؤالك.\n"
            "جرّب مثلاً: متى تفتحون؟ أو: كم رسوم التوصيل؟ أو: ما هي أسعاركم؟")

# The token is a secret: it comes from .env on this computer and from the
# Environment Variables page on Render, never from the code
load_dotenv(FOLDER / ".env")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
PUBLIC_URL = (os.getenv("RENDER_EXTERNAL_URL") or os.getenv("PUBLIC_URL", "")).strip().rstrip("/")

load_faqs()
faq_index = build_faq_index(get_faqs())
app = FastAPI(title="Simsim Bakery WhatsApp Bot")


def twiml_reply(text):
    reply = MessagingResponse()
    reply.message(find_answer(text, faq_index) or FALLBACK)
    return Response(content=str(reply), media_type="application/xml")


async def only_twilio(request: Request):
    """The address is public, so anyone could post to it. Twilio signs its requests with the auth token."""
    if AUTH_TOKEN:
        signature = request.headers.get("X-Twilio-Signature", "")
        form = dict(await request.form())
        if not RequestValidator(AUTH_TOKEN).validate(PUBLIC_URL + "/whatsapp-webhook", form, signature):
            raise HTTPException(403, "Not signed by Twilio")


# Body has a default because a photo or a voice message arrives with an empty Body
@app.post("/whatsapp-webhook")
async def whatsapp_webhook(request: Request, Body: str = Form(""), From: str = Form(...)):
    await only_twilio(request)
    print("WhatsApp message, ends with", From[-3:], "->", Body[:80], flush=True)
    return twiml_reply(Body)


# The web page gets the same TwiML, to try the bot without WhatsApp
@app.post("/chat")
def web_chat(Body: str = Form("")):
    return twiml_reply(Body)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FOLDER / "index.html")
