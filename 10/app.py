# Assignment 10: a FastAPI customer-support bot backed by Elasticsearch
# (follows Chapter 10, Section 7: Code 10.9 and Code 10.10)
import json
import smtplib
from contextlib import asynccontextmanager
from email.message import EmailMessage
from pathlib import Path

from elasticsearch import Elasticsearch
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

FOLDER = Path(__file__).parent
INDEX = "zaytouna_faq"
THRESHOLD = 3.0   # chosen with test_app.py: one shared common word (like "شو") stays below it
FALLBACK = "لم أجد إجابة مؤكدة لسؤالك. جرّب صياغة ثانية، أو تواصل مع موظف خدمة العملاء."

STAFF = "support@zaytouna.example"   # customer service; Mailpit catches the e-mail on this computer

# A long timeout, because Elasticsearch is slow in its first minute after starting
es = Elasticsearch("http://127.0.0.1:9200", request_timeout=120)


# ---------- 1. Index the knowledge base ----------
def build_index():
    faqs = json.loads((FOLDER / "faq.json").read_text(encoding="utf-8"))
    es.indices.delete(index=INDEX, ignore_unavailable=True)
    # The built-in "arabic" analyzer unifies letter forms and removes ال and common endings
    es.indices.create(index=INDEX, mappings={"properties": {
        "question": {"type": "text", "analyzer": "arabic"},
        "answer": {"type": "text"},
    }})
    for i, faq in enumerate(faqs):
        es.index(index=INDEX, id=i, document=faq)
    es.indices.refresh(index=INDEX)   # make the entries searchable right away
    return len(faqs)


# ---------- 2. Search it ----------
def find_answer(question):
    response = es.search(index=INDEX, size=1, query={
        "match": {"question": {"query": question, "fuzziness": "AUTO"}}
    })
    hits = response["hits"]["hits"]
    if not hits:
        return {"answer": FALLBACK, "score": 0, "found": False}
    best = hits[0]
    if best["_score"] < THRESHOLD:
        return {"answer": FALLBACK, "score": best["_score"], "found": False}
    return {"answer": best["_source"]["answer"], "score": best["_score"], "found": True,
            "matched_question": best["_source"]["question"]}


# ---------- 3. Serve it ----------
@asynccontextmanager
async def lifespan(app):
    print("Indexed", build_index(), "FAQ entries")
    yield


app = FastAPI(title="Zaytouna Store Support", lifespan=lifespan)


class SupportIn(BaseModel):
    question: str


class SupportOut(BaseModel):
    answer: str
    score: float
    threshold: float = THRESHOLD
    found: bool
    matched_question: str | None = None


@app.post("/support", response_model=SupportOut)
def support(payload: SupportIn):
    return find_answer(payload.question)


# ---------- 4. Hand the question over to customer service ----------
class ContactIn(BaseModel):
    email: str = Field(pattern=r"^[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$")
    question: str
    score: float = 0


@app.post("/contact")
def contact(payload: ContactIn):
    message = EmailMessage()
    message["Subject"] = "سؤال زبون يحتاج إلى موظف"
    message["From"] = "bot@zaytouna.example"
    message["To"] = STAFF
    message["Reply-To"] = payload.email   # the employee answers the customer directly
    message.set_content(f"السؤال: {payload.question}\n"
                        f"درجة التطابق: {payload.score:.2f}\n"
                        f"بريد الزبون: {payload.email}\n")
    try:
        with smtplib.SMTP("127.0.0.1", 1025, timeout=5) as mailpit:
            mailpit.send_message(message)
    except OSError:
        raise HTTPException(503, "Mailpit is not running")
    return {"sent": True}


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FOLDER / "index.html")
