"""Minimal server to serve the frontend quickly (full API: main.py)."""

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

load_dotenv()

app = FastAPI(title="College Advisor UI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
async def root():
    frontend_path = os.path.join(os.path.dirname(__file__), "../frontend/index.html")
    with open(frontend_path, "r") as f:
        return f.read()


@app.get("/health")
def health():
    return {"status": "healthy", "service": "college-advisor-ui-only"}
