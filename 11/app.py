# Assignment 11: an asynchronous FastAPI web API around the trained LSTM Seq2Seq model
import json

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import BaseModel

from model import FOLDER, clean, load_model

MIN_CONFIDENCE = 0.7   # below this the model is guessing, and we do not guess a religious ruling
FALLBACK = "لم أتعلم إجابة هذا السؤال، ولن أخمّن في حكم شرعي. يُرجى سؤال أهل العلم."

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


def answer_question(question):
    words = clean(question)
    known = [word for word in words if word in model.question_vocab]
    generated = model.generate(question)
    # The weakest word tells us whether the model hesitated anywhere in the sentence
    confidence = min((probability for _, probability in generated), default=0)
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


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(FOLDER / "index.html")
