"""HTTP API and static UI.

Uploaded images are held in memory for the length of the request and never written to disk.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .graph import CORPUS_DIR, analyze
from .llm import SAMPLES_DIR, UnsupportedInFakeMode, get_llm
from .retrieval import Retriever
from .schemas import LANGUAGE_NAMES, ActionPlan

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}
MAX_TEXT_CHARS = 6000

app = FastAPI(title="LetterLens", docs_url=None, redoc_url=None)
_retriever = Retriever.from_dir(CORPUS_DIR)


def _samples() -> list[dict]:
    index = SAMPLES_DIR / "index.json"
    return json.loads(index.read_text(encoding="utf-8")) if index.exists() else []


@app.get("/api/health")
def health() -> dict:
    return {"mode": get_llm().mode, "passages": len(_retriever.passages), "languages": LANGUAGE_NAMES}


@app.get("/api/samples")
def samples() -> list[dict]:
    return _samples()


@app.post("/api/analyze", response_model=ActionPlan)
async def analyze_letter(
    language: str = Form("en"),
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    sample: Optional[str] = Form(None),
) -> ActionPlan:
    if language not in LANGUAGE_NAMES:
        raise HTTPException(422, "Unsupported language.")

    image = media_type = None
    if sample:
        if sample not in {s["id"] for s in _samples()}:
            raise HTTPException(404, "Unknown sample.")
        image, media_type = (SAMPLES_DIR / f"{sample}.png").read_bytes(), "image/png"
    elif file is not None:
        if file.content_type not in IMAGE_TYPES:
            raise HTTPException(415, "Please upload a PNG, JPEG or WebP photo.")
        image = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(image) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "The photo is larger than 8 MB.")
        media_type = file.content_type
    elif text and text.strip():
        text = text.strip()[:MAX_TEXT_CHARS]
    else:
        raise HTTPException(422, "Send a photo, pasted text or a sample id.")

    try:
        return analyze(
            get_llm(), _retriever, language=language, image=image, media_type=media_type,
            text=None if image else text,
        )
    except UnsupportedInFakeMode as error:
        raise HTTPException(503, str(error)) from error


@app.get("/samples/{name}.png")
def sample_image(name: str) -> FileResponse:
    if name not in {s["id"] for s in _samples()}:
        raise HTTPException(404)
    return FileResponse(SAMPLES_DIR / f"{name}.png")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
