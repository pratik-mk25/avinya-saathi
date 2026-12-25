"""FastAPI entrypoint serving Avinya Saathi (Common Users) and Avinya Feeder (Admin Studio)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from avinya.config import SUPPORTED_LANGUAGES, settings
from avinya.pipeline import AvinyaPipeline
from avinya.sarvam.client import SarvamServiceError

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Avinya — Voice-First University Permanent Member",
    description=(
        "Two-portal Indian university regulatory & institutional memory platform powered by "
        "Sarvam AI (Document AI OCR, Sarvam 105B, Token Factory EmbeddingGemma 2, Sarvam Prism, "
        "Saaras v4, Bulbul / Expressive TTS, and Mayura Translate across 10 Indian languages)."
    ),
    version="0.1.0",
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

pipeline = AvinyaPipeline()


class AskTextRequest(BaseModel):
    question: str
    language_code: str = "en-IN"
    include_audio: bool = True
    expressive_tts: bool = True


class AdminTextFeedRequest(BaseModel):
    title: str
    content: str
    category: str = "CIRCULAR"
    language: str = "en-IN"


# -----------------------------------------------------------------------------
# HTML Portals (Part 2: Common User Portal at /, Part 1: Admin Feeder at /admin)
# -----------------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse)
async def user_portal(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="saathi.html",
        context={
            "languages": list(SUPPORTED_LANGUAGES.values()),
            "is_live": settings.is_live,
            "graph_stats": {
                "nodes": pipeline.kg.graph.number_of_nodes(),
                "edges": pipeline.kg.graph.number_of_edges(),
                "documents": len(pipeline.kg.documents),
            },
        },
    )


@app.get("/admin", response_class=HTMLResponse)
async def admin_feeder_portal(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="feeder.html",
        context={
            "languages": list(SUPPORTED_LANGUAGES.values()),
            "is_live": settings.is_live,
            "snapshot": pipeline.kg.snapshot(),
        },
    )


# -----------------------------------------------------------------------------
# Health & Metadata APIs
# -----------------------------------------------------------------------------


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "live_sarvam_mode": settings.is_live,
        "supported_languages": len(SUPPORTED_LANGUAGES),
        "graph_nodes": pipeline.kg.graph.number_of_nodes(),
        "graph_edges": pipeline.kg.graph.number_of_edges(),
        "documents": len(pipeline.kg.documents),
    }


@app.get("/api/languages")
async def list_languages():
    return {
        "count": len(SUPPORTED_LANGUAGES),
        "languages": [
            {
                "code": lang.code,
                "name": lang.name,
                "native_name": lang.native_name,
            }
            for lang in SUPPORTED_LANGUAGES.values()
        ],
    }


# -----------------------------------------------------------------------------
# PART 2 APIs: AVINYA SAATHI (COMMON USERS — STUDENTS & PARENTS)
# -----------------------------------------------------------------------------


@app.post("/api/saathi/ask")
async def saathi_ask_text(payload: AskTextRequest):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    try:
        answer = pipeline.ask_question(
            question=payload.question.strip(),
            language_code=payload.language_code,
            include_audio=payload.include_audio,
            expressive_tts=payload.expressive_tts,
        )
        return answer.model_dump()
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/saathi/voice")
async def saathi_ask_voice(
    audio: UploadFile = File(...),
    language_code: str = Form("hi-IN"),
    expressive_tts: bool = Form(True),
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")
    try:
        answer = pipeline.ask_voice(
            audio_bytes=audio_bytes,
            filename=audio.filename or "voice.webm",
            language_code=language_code,
            expressive_tts=expressive_tts,
        )
        return answer.model_dump()
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


# -----------------------------------------------------------------------------
# PART 1 APIs: AVINYA FEEDER (ADMIN STUDIO — REGISTRAR / FACULTY / CLUB LEADS)
# -----------------------------------------------------------------------------


@app.get("/api/admin/graph")
async def admin_get_graph():
    return pipeline.kg.snapshot()


@app.post("/api/admin/ingest/document")
async def admin_ingest_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    category: str = Form("CIRCULAR"),
    language: str = Form("en-IN"),
):
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded document is empty.")
    try:
        result = pipeline.admin_ingest_document(
            file_bytes=raw_bytes,
            filename=file.filename or "upload.pdf",
            title=title or file.filename or "Uploaded Ordinance",
            category=category,
            language=language,
            content_type=file.content_type or "application/pdf",
        )
        return result
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/ingest/text")
async def admin_ingest_text(payload: AdminTextFeedRequest):
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Circular or handover content cannot be empty.")
    try:
        return pipeline.admin_ingest_text(
            title=payload.title.strip() or "University Circular",
            content=payload.content.strip(),
            category=payload.category,
            language=payload.language,
        )
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/ingest/voice")
async def admin_ingest_voice(
    audio: UploadFile = File(...),
    title: str = Form("Graduating Senior Voice Handover"),
    language_code: str = Form("hi-IN"),
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Voice handover audio is empty.")
    try:
        return pipeline.admin_ingest_voice_handover(
            audio_bytes=audio_bytes,
            filename=audio.filename or "handover.webm",
            title=title,
            language_code=language_code,
        )
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/publish")
async def admin_publish():
    return pipeline.admin_publish()
