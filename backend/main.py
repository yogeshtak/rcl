import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv(Path(__file__).parent / ".env")

from database import init_db
import auth
import chat

app = FastAPI(title="RCL Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)


@app.on_event("startup")
def startup():
    init_db()
    from agent.observability import setup_langfuse
    setup_langfuse()


@app.get("/health")
def health():
    return {"status": "ok"}
