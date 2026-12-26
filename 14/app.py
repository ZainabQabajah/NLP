# Assignment 14: a hospital chatbot connected to a database
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

import db
from bot import MENU, next_state

sessions = {}   # chat_id -> the step this chat has reached, and what was collected so far


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    print("Database ready:", db.DB_PATH.name)
    yield


app = FastAPI(title="Yasmin Hospital Bot", lifespan=lifespan)


class ChatIn(BaseModel):
    chat_id: str
    message: str


class ChatOut(BaseModel):
    reply: str
    state: str
    buttons: list[str]


@app.post("/chat", response_model=ChatOut)
def chat(payload: ChatIn):
    state, context = sessions.get(payload.chat_id, ("MENU", {}))
    state, reply = next_state(state, payload.message.strip(), context)
    sessions[payload.chat_id] = (state, context)
    return ChatOut(reply=reply, state=state, buttons=list(context["options"]) or MENU)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).parent / "index.html")
