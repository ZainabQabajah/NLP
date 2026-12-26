# Assignment 11: an asynchronous FastAPI web API around the trained LSTM Seq2Seq model
import json

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel

from model import FOLDER, clean, load_model

MIN_CONFIDENCE = 0.7   # below this the model is guessing, and we do not guess a religious ruling
FALLBACK = "لم أتعلم إجابة هذا السؤال، ولن أخمّن في حكم شرعي. يُرجى سؤال أهل العلم."

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
QWEN = "qwen2.5:1.5b"          # ready-made model, used only for comparison

app = FastAPI(title="Salah Seq2Seq Bot")
model = load_model()

# The model writes the answer, but its source is looked up in the dataset, so no reference is ever made up
data = json.loads((FOLDER / "dataset.json").read_text(encoding="utf-8"))
SOURCES = {row["answer"]: row["source"] for row in data}


class QuestionIn(BaseModel):
    question: str


class Word(BaseModel):
    word: str
    probability: float


class AnswerOut(BaseModel):
    answer: str
    source: str
    answered: bool
    confidence: float
    words: list[Word]


class QwenOut(BaseModel):
    answer: str


def answer_question(question):
    words = clean(question)
    if not words:
        return {
            "answer": FALLBACK,
            "source": "",
            "answered": False,
            "confidence": 0.0,
            "words": [],
        }
    known = [word for word in words if word in model.question_vocab]
    generated = model.generate(question)
    # The weakest word tells us whether the model hesitated anywhere in the sentence
    confidence = min((probability for _, probability in generated), default=0.0)
    answered = len(known) * 2 > len(words) and confidence >= MIN_CONFIDENCE
    answer = " ".join(word for word, _ in generated) if answered else FALLBACK
    return {
        "answer": answer,
        "source": SOURCES.get(answer, ""),
        "answered": answered,
        "confidence": confidence,
        "words": [{"word": word, "probability": probability} for word, probability in generated],
    }


@app.post("/ask", response_model=AnswerOut)
async def ask(payload: QuestionIn):
    # Generating is heavy work, so it runs in a separate thread:
    # the server stays free to receive other questions while it waits.
    return await run_in_threadpool(answer_question, payload.question)


# ---------- Comparison only: the same question to a ready-made model ----------
@app.post("/qwen", response_model=QwenOut)
async def ask_qwen(payload: QuestionIn):
    """Qwen was not trained on our rulings, so it may invent. Its answer never replaces ours."""
    question = payload.question.strip()
    if not question:
        raise HTTPException(400, "Question cannot be empty")
    body = {
        "model": QWEN,
        "messages": [
            {"role": "system", "content": "أنت مساعد في أحكام الصلاة. أجب بالعربية بجملة واحدة قصيرة."},
            {"role": "user", "content": question},
        ],
        "options": {"temperature": 0, "num_predict": 120},   # most likely words, short answer
        "keep_alive": "30m",
        "stream": False,
    }
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(OLLAMA_URL, json=body)
            response.raise_for_status()
            data = response.json()
            answer = data["message"]["content"]
    except httpx.HTTPError:
        raise HTTPException(503, "Qwen is not running")
    except (ValueError, KeyError, TypeError):
        raise HTTPException(502, "Invalid response from Qwen")
    return {"answer": answer}


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(FOLDER / "index.html")
