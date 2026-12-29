"""FastAPI entrypoint serving Avinya Saathi (Common Users) and Avinya Feeder (Admin Studio)."""

from __future__ import annotations

from collections import defaultdict, deque
import hmac
import json
from pathlib import Path
import time
from typing import Any, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from avinya.config import SUPPORTED_LANGUAGES, settings
from avinya.pipeline import AvinyaPipeline
from avinya.sarvam.client import SarvamServiceError
from avinya.sarvam.tts import normalize_for_speech
from avinya.scraper import validate_public_url
from avinya.tongue_twister_rsi import (
    clean_phonetic_rhythm,
    load_tongue_twisters,
    run_single_tongue_twister_rsi,
)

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


def require_admin_write(request: Request) -> None:
    """Protect admin mutation & credit-consuming write endpoints in production/Vercel deployments."""
    if not settings.require_admin_auth:
        return
    provided = request.headers.get("x-avinya-admin-key", "").strip()
    expected = settings.admin_passcode.strip()
    if not provided or not expected or not hmac.compare_digest(provided, expected):
        raise HTTPException(
            status_code=401,
            detail=(
                "Admin write access requires a valid X-Avinya-Admin-Key header. "
                "Read-only jury inspection (/jury, /hub, /admin graph view, and voice queries) stays open."
            ),
        )

# Lightweight sliding-window per-IP rate limiter to protect live Sarvam credits on public deployments
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_RATE_LIMITED_PREFIXES = (
    "/api/saathi/",
    "/api/admin/ingest/",
    "/api/admin/scrape",
    "/api/admin/dictate",
    "/api/admin/briefing",
)


@app.middleware("http")
async def credit_guard_rate_limiter(request: Request, call_next):
    path = request.url.path
    client_host = request.client.host if request.client else "unknown"
    if (
        settings.rate_limit_per_min > 0
        and client_host != "testclient"
        and any(path.startswith(prefix) for prefix in _RATE_LIMITED_PREFIXES)
    ):
        forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
        ip_key = forwarded or client_host
        now = time.monotonic()
        bucket = _RATE_BUCKETS[ip_key]
        while bucket and now - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= settings.rate_limit_per_min:
            return JSONResponse(
                status_code=429,
                content={
                    "error": (
                        f"Rate limit exceeded ({settings.rate_limit_per_min} req/min). "
                        "Please wait a few seconds before sending another voice/AI query."
                    )
                },
            )
        bucket.append(now)
    return await call_next(request)


class AdminBriefingRequest(BaseModel):
    workspace_id: str = "ssgmce_shegaon"
    topic: str = "Key academic rules, safety norms, and senior tips for students"
    language_code: str = "en-IN"
    expressive_tts: bool = True


class AskTextRequest(BaseModel):
    question: str
    language_code: str = "en-IN"
    workspace_id: str = "ssgmce_shegaon"
    institution: Optional[str] = None
    include_audio: bool = True
    expressive_tts: bool = True
    history: list[dict[str, Any]] = []
    allow_web_search: bool = False


class FeedbackRequest(BaseModel):
    helpful: bool
    question: str
    workspace_id: str = "ssgmce_shegaon"


class BetaNormalizeRequest(BaseModel):
    text: str
    language_code: str = "en-IN"


class TongueTwisterRSIRequest(BaseModel):
    text: str
    language_code: str = "en-IN"
    expressive: bool = True
    run_live_audio: bool = True


class VoiceAgentToolRequest(BaseModel):
    workspace_id: str = "ssgmce_shegaon"
    question: str
    language_code: str = "en-IN"


class MCPInvokeRequest(BaseModel):
    tool: str
    arguments: dict = {}


_VOICE_AGENT_EVENTS: deque[dict] = deque(maxlen=25)


class AdminTextFeedRequest(BaseModel):
    title: str
    content: str
    category: str = "CIRCULAR"
    institution: str = "SSGMCE_SGBAU"
    language: str = "en-IN"


class AdminScrapeRequest(BaseModel):
    url: str
    title: Optional[str] = None
    category: str = "ORDINANCE"
    institution: str = "SSGMCE_SGBAU"


class CreateWorkspaceRequest(BaseModel):
    name: str
    kind: str = "CLUB"
    tagline: str = ""
    shared_parents: list[str] = []
    portal_urls: list[str] = []


class DocumentStatusRequest(BaseModel):
    status: str  # ACTIVE | SUPERSEDED | ARCHIVED
    superseded_by: Optional[str] = None


class SpawnBlueprintRequest(BaseModel):
    blueprint_id: str = "tech_club"
    name: str
    tagline: str = ""
    extra_parents: list[str] = []


# -----------------------------------------------------------------------------
# HTML Portals (Part 2: Common User Portal at /, Part 1: Admin Feeder at /admin)
# -----------------------------------------------------------------------------


@app.get("/jury", response_class=HTMLResponse)
async def jury_evidence_dashboard(request: Request):
    bench_dir = BASE_DIR / "static" / "benchmarks"
    v01_path = bench_dir / "v01_beta_tts_results.json"
    if not v01_path.exists():
        v01_path = Path("evals/v01_beta_tts_results.json")
    v01_large_path = bench_dir / "v01_large_100_results.json"
    if not v01_large_path.exists():
        v01_large_path = Path("evals/v01_large_100_results.json")
    v02_path = bench_dir / "v02_emotion_results.json"
    if not v02_path.exists():
        v02_path = Path("evals/v02_emotion_results.json")
    rem_path = bench_dir / "eval_remediation_results.json"
    if not rem_path.exists():
        rem_path = Path("evals/eval_remediation_results.json")
    v01_data = json.loads(v01_path.read_text(encoding="utf-8")) if v01_path.exists() else None
    v01_large_data = json.loads(v01_large_path.read_text(encoding="utf-8")) if v01_large_path.exists() else None
    v02_data = json.loads(v02_path.read_text(encoding="utf-8")) if v02_path.exists() else None
    rem_data = json.loads(rem_path.read_text(encoding="utf-8")) if rem_path.exists() else None

    audio_proofs = []
    if v01_data:
        for row in v01_data.get("cases", []):
            if row.get("before_audio_url") and row.get("after_audio_url"):
                audio_proofs.append(row)

    return templates.TemplateResponse(
        request=request,
        name="jury.html",
        context={
            "is_live": settings.is_live,
            "v01": v01_data,
            "v01_large": v01_large_data,
            "v02": v02_data,
            "remediation": rem_data,
            "tt_bench": _load_tongue_twister_benchmark(),
            "intel_after": _load_intelligence_json("intelligence_swarm_after.json"),
            "intel_live": _load_intelligence_json("intelligence_swarm_live_bounded.json"),
            "audio_proofs": audio_proofs,
            "graph_stats": {
                "nodes": pipeline.kg.graph.number_of_nodes(),
                "edges": pipeline.kg.graph.number_of_edges(),
                "documents": len(pipeline.kg.documents),
            },
            "admin_auth_enforced": settings.require_admin_auth,
        },
    )


def _load_intelligence_json(filename: str) -> Optional[dict]:
    for base in (BASE_DIR / "static" / "benchmarks", BASE_DIR.parent / "evals"):
        path = base / filename
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
    return None


@app.get("/intelligence-lab", response_class=HTMLResponse)
async def intelligence_lab_page(request: Request):
    baseline = _load_intelligence_json("intelligence_swarm_baseline.json")
    after = _load_intelligence_json("intelligence_swarm_after.json")
    bounded_live = _load_intelligence_json("intelligence_swarm_live_bounded.json")
    return templates.TemplateResponse(
        request=request,
        name="intelligence_lab.html",
        context={
            "is_live": settings.is_live,
            "has_baseline": baseline is not None,
            "has_after": after is not None,
            "has_live": bounded_live is not None,
        },
    )


@app.get("/api/intelligence-lab/data")
async def intelligence_lab_data():
    baseline = _load_intelligence_json("intelligence_swarm_baseline.json")
    after = _load_intelligence_json("intelligence_swarm_after.json")
    bounded_live = _load_intelligence_json("intelligence_swarm_live_bounded.json")

    regressions: list[dict] = []
    if baseline and after:
        base_map = {
            (p["id"], t["turn_index"]): t
            for p in baseline.get("personas", [])
            for t in p.get("turns", [])
        }
        for p in after.get("personas", []):
            for t in p.get("turns", []):
                bt = base_map.get((p["id"], t["turn_index"]))
                if bt and bt.get("passed") and not t.get("passed"):
                    regressions.append({
                        "persona_id": p["id"],
                        "turn_index": t["turn_index"],
                        "failures": t.get("failures", []),
                    })

    return {
        "baseline": baseline,
        "after": after,
        "bounded_live": bounded_live,
        "regression_count": len(regressions),
        "regressions": regressions,
    }


def _load_tongue_twister_benchmark() -> Optional[dict]:
    bench_path = BASE_DIR / "static" / "benchmarks" / "tongue_twister_11lang_results.json"
    if not bench_path.exists():
        return None
    try:
        return json.loads(bench_path.read_text(encoding="utf-8"))
    except Exception:
        return None


@app.get("/beta-lab", response_class=HTMLResponse)
async def beta_testers_lab(request: Request):
    try:
        dataset = load_tongue_twisters()
    except Exception:
        dataset = []
    return templates.TemplateResponse(
        request=request,
        name="beta_lab.html",
        context={
            "is_live": settings.is_live,
            "languages": list(SUPPORTED_LANGUAGES.values()),
            "tongue_twisters": dataset,
            "tongue_twister_benchmark": _load_tongue_twister_benchmark(),
        },
    )


@app.get("/api/beta/tongue-twisters")
async def beta_tongue_twisters():
    return {
        "dataset": load_tongue_twisters(),
        "benchmark": _load_tongue_twister_benchmark(),
    }


@app.post("/api/beta/tongue-twister-rsi")
async def beta_tongue_twister_rsi(req: TongueTwisterRSIRequest):
    text = (req.text or "").strip()
    if not text:
        return JSONResponse(status_code=400, content={"error": "Text cannot be empty."})

    if req.run_live_audio and settings.is_live:
        try:
            result = run_single_tongue_twister_rsi(
                text,
                language_code=req.language_code,
                expressive=req.expressive,
            )
            return {"live_audio": True, **result}
        except SarvamServiceError as exc:
            return JSONResponse(
                status_code=exc.status_code or 502,
                content={"error": str(exc)},
            )
        except (ValueError, KeyError) as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        except Exception as exc:
            return JSONResponse(
                status_code=502,
                content={"error": f"Live tongue-twister RSI run failed: {exc}"},
            )

    clean_out = clean_phonetic_rhythm(text, language_code=req.language_code)
    return {
        "live_audio": False,
        "language_code": req.language_code,
        "raw_text": text,
        **clean_out,
    }


@app.post("/api/beta-lab/normalize")
async def beta_lab_normalize(payload: BetaNormalizeRequest):
    return {
        "raw": payload.text,
        "normalized": normalize_for_speech(payload.text, language_code=payload.language_code),
        "language_code": payload.language_code,
    }


@app.post("/api/voice-agent/tool")
async def voice_agent_tool(payload: VoiceAgentToolRequest):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    answer = pipeline.ask_question(
        question=payload.question.strip(),
        language_code=payload.language_code,
        workspace_id=payload.workspace_id,
        include_audio=False,
        expressive_tts=False,
    )
    citations = [
        (n.get("clause_ref") or n.get("name") or "Official Record")
        for n in answer.traversed_nodes[:5]
    ]
    event = {
        "workspace_id": payload.workspace_id,
        "question": answer.question,
        "spoken_text": answer.spoken_answer,
        "verdict": answer.verdict,
        "confidence": answer.confidence,
        "citations": citations,
        "latency_ms": answer.latency_ms,
        "ts": round(time.time(), 2),
    }
    _VOICE_AGENT_EVENTS.append(event)
    return event


@app.get("/api/voice-agent/stream")
async def voice_agent_stream():
    def event_gen():
        if _VOICE_AGENT_EVENTS:
            for ev in list(_VOICE_AGENT_EVENTS)[-5:]:
                yield f"event: tool_call\ndata: {json.dumps(ev)}\n\n"
        else:
            yield f"event: heartbeat\ndata: {json.dumps({'status': 'ready', 'events': 0})}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.get("/api/mcp/tools")
async def mcp_list_tools():
    return {
        "protocol": "mcp/1.0",
        "server": "avinya-cowork",
        "tools": [
            {
                "name": "avinya_query_rules",
                "description": "Query an isolated Avinya workspace's Knowledge Graph and linked regulators.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "workspace_id": {"type": "string", "default": "ssgmce_shegaon"},
                        "question": {"type": "string"},
                        "language_code": {"type": "string", "default": "en-IN"},
                    },
                    "required": ["question"],
                },
            },
            {
                "name": "avinya_list_workspaces",
                "description": "List all isolated workspaces and linked regulatory parents.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "avinya_normalize_speech",
                "description": "Apply Avinya's acoustic TN/G2P speech normalizer for Indian English & Indic TTS.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "language_code": {"type": "string", "default": "en-IN"},
                    },
                    "required": ["text"],
                },
            },
            {
                "name": "avinya_flag_gap",
                "description": "Queue an unanswered or outdated question into the RSI Self-Healing Queue.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "workspace_id": {"type": "string", "default": "ssgmce_shegaon"},
                        "question": {"type": "string"},
                    },
                    "required": ["question"],
                },
            },
        ],
    }


@app.post("/api/mcp/invoke")
async def mcp_invoke_tool(payload: MCPInvokeRequest):
    args = payload.arguments or {}
    if payload.tool == "avinya_query_rules":
        question = str(args.get("question", "")).strip()
        if not question:
            raise HTTPException(status_code=400, detail="Missing required argument: question")
        ans = pipeline.ask_question(
            question=question,
            workspace_id=str(args.get("workspace_id", "ssgmce_shegaon")),
            language_code=str(args.get("language_code", "en-IN")),
            include_audio=False,
        )
        return {"tool": payload.tool, "result": ans.model_dump(exclude={"audio_base64"})}
    if payload.tool == "avinya_list_workspaces":
        return {"tool": payload.tool, "result": pipeline.workspaces.to_dict()}
    if payload.tool == "avinya_normalize_speech":
        text = str(args.get("text", ""))
        lang = str(args.get("language_code", "en-IN"))
        return {
            "tool": payload.tool,
            "result": {
                "raw": text,
                "normalized": normalize_for_speech(text, language_code=lang),
                "language_code": lang,
            },
        }
    if payload.tool == "avinya_flag_gap":
        ws_id = str(args.get("workspace_id", "ssgmce_shegaon"))
        question = str(args.get("question", "")).strip()
        if not question:
            raise HTTPException(status_code=400, detail="Missing required argument: question")
        gap = pipeline.gap_tracker.record_gap(ws_id, question)
        return {"tool": payload.tool, "result": {"status": "queued", "gap": gap}}
    raise HTTPException(status_code=400, detail=f"Unknown MCP tool: {payload.tool}")


@app.get("/hub", response_class=HTMLResponse)
async def pipeline_showcase_hub(request: Request):
    regulators = pipeline.workspaces.regulators
    flagship_order = [
        ("vihang_club", "PRODUCT 01 · AVINYA CHAT BOT (DRONE CLUB)"),
        ("iit_madras", "PRODUCT 02 · UNIVERSITY CHAT BOT"),
        ("legal_advocate", "PRODUCT 03 · LEGAL & ADVOCATES BOT"),
    ]
    flagship_map = dict(flagship_order)
    ordered_ids = [wid for wid, _ in flagship_order if wid in pipeline.workspaces.workspaces]
    for wid in pipeline.workspaces.workspaces:
        if wid not in ordered_ids:
            ordered_ids.append(wid)

    workspace_cards = []
    for wid in ordered_ids:
        ws = pipeline.workspaces.workspaces[wid]
        own_snap = pipeline.kg.snapshot(allowed_namespaces={ws.own_namespace.upper()})
        total_snap = pipeline.kg.snapshot(allowed_namespaces=ws.allowed_namespaces)
        workspace_cards.append(
            {
                "id": ws.id,
                "name": ws.name,
                "kind": ws.kind,
                "tagline": ws.tagline,
                "flagship_label": flagship_map.get(ws.id, ""),
                "own_nodes": own_snap["node_count"],
                "total_nodes": total_snap["node_count"],
                "parent_names": [regulators[p].name if p in regulators else p for p in ws.shared_parents],
            }
        )
    return templates.TemplateResponse(
        request=request,
        name="hub.html",
        context={"workspace_cards": workspace_cards},
    )


@app.get("/", response_class=HTMLResponse)
async def user_portal(request: Request, workspace: str = "ssgmce_shegaon"):
    active_ws = pipeline.workspaces.get_workspace(workspace)
    return templates.TemplateResponse(
        request=request,
        name="saathi.html",
        context={
            "languages": list(SUPPORTED_LANGUAGES.values()),
            "workspaces": [w.model_dump() for w in pipeline.workspaces.workspaces.values()],
            "active_workspace_id": active_ws.id,
            "regulators": {r.id: r.model_dump() for r in pipeline.workspaces.regulators.values()},
            "is_live": settings.is_live,
            "graph_stats": {
                "nodes": pipeline.kg.graph.number_of_nodes(),
                "edges": pipeline.kg.graph.number_of_edges(),
                "documents": len(pipeline.kg.documents),
            },
        },
    )


@app.get("/admin", response_class=HTMLResponse)
async def admin_feeder_portal(request: Request, workspace: str = "ssgmce_shegaon"):
    active_ws = pipeline.workspaces.get_workspace(workspace)
    return templates.TemplateResponse(
        request=request,
        name="feeder.html",
        context={
            "languages": list(SUPPORTED_LANGUAGES.values()),
            "workspaces": [w.model_dump() for w in pipeline.workspaces.workspaces.values()],
            "active_workspace_id": active_ws.id,
            "regulators": [r.model_dump() for r in pipeline.workspaces.regulators.values()],
            "is_live": settings.is_live,
            "snapshot": pipeline.kg.snapshot(allowed_namespaces=active_ws.allowed_namespaces),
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


@app.get("/api/workspaces")
async def list_workspaces():
    return pipeline.workspaces.to_dict()


@app.get("/api/blueprints")
async def get_blueprints():
    from avinya.blueprints import list_blueprints

    return {"blueprints": list_blueprints()}


@app.post("/api/admin/blueprints/spawn", dependencies=[Depends(require_admin_write)])
async def spawn_from_blueprint(payload: SpawnBlueprintRequest):
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Organization or product name is required.")
    ws = pipeline.workspaces.spawn_from_blueprint(
        blueprint_id=payload.blueprint_id,
        name=payload.name,
        tagline=payload.tagline,
        extra_parents=payload.extra_parents,
    )
    return ws.model_dump()


@app.post("/api/admin/workspaces", dependencies=[Depends(require_admin_write)])
async def create_workspace(payload: CreateWorkspaceRequest):
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Workspace name is required.")
    ws = pipeline.workspaces.create_workspace(
        name=payload.name,
        kind=payload.kind,
        tagline=payload.tagline,
        shared_parents=payload.shared_parents,
        portal_urls=payload.portal_urls,
    )
    return ws.model_dump()


@app.post("/api/saathi/ask")
async def saathi_ask_text(payload: AskTextRequest):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    try:
        answer = pipeline.ask_question(
            question=payload.question.strip(),
            language_code=payload.language_code,
            workspace_id=payload.workspace_id,
            institution=payload.institution,
            include_audio=payload.include_audio,
            expressive_tts=payload.expressive_tts,
            history=payload.history,
            allow_web_search=payload.allow_web_search,
        )
        return answer.model_dump()
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/saathi/feedback")
async def saathi_feedback(payload: FeedbackRequest):
    if not payload.helpful and payload.question.strip():
        pipeline.gap_tracker.record_gap(payload.workspace_id, payload.question.strip())
    return {
        "status": "recorded",
        "helpful": payload.helpful,
        "queued_for_rsi": not payload.helpful,
    }


@app.post("/api/saathi/voice")
async def saathi_ask_voice(
    audio: UploadFile = File(...),
    language_code: str = Form("hi-IN"),
    workspace_id: str = Form("ssgmce_shegaon"),
    institution: Optional[str] = Form(None),
    expressive_tts: bool = Form(True),
    history_json: str = Form("[]"),
    allow_web_search: bool = Form(False),
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")
    try:
        parsed_history = json.loads(history_json) if history_json else []
        if not isinstance(parsed_history, list):
            parsed_history = []
    except Exception:
        parsed_history = []
    try:
        answer = pipeline.ask_voice(
            audio_bytes=audio_bytes,
            filename=audio.filename or "voice.webm",
            language_code=language_code,
            workspace_id=workspace_id,
            institution=institution,
            expressive_tts=expressive_tts,
            history=parsed_history,
            allow_web_search=allow_web_search,
        )
        return answer.model_dump()
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


# -----------------------------------------------------------------------------
# PART 1 APIs: AVINYA FEEDER (ADMIN STUDIO — REGISTRAR / FACULTY / CLUB LEADS)
# -----------------------------------------------------------------------------


@app.get("/api/admin/graph")
async def admin_get_graph(workspace_id: Optional[str] = None):
    if workspace_id:
        allowed = pipeline.workspaces.resolve_allowed_namespaces(workspace_id, include_shared_parents=True)
        ws = pipeline.workspaces.get_workspace(workspace_id)
        snap = pipeline.kg.snapshot(allowed_namespaces=allowed)
        snap["workspace"] = ws.model_dump()
        return snap
    return pipeline.kg.snapshot()


@app.post("/api/admin/ingest/document", dependencies=[Depends(require_admin_write)])
async def admin_ingest_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    category: str = Form("CIRCULAR"),
    institution: str = Form("SSGMCE_SGBAU"),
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
            institution=institution,
            language=language,
            content_type=file.content_type or "application/pdf",
        )
        return result
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/ingest/text", dependencies=[Depends(require_admin_write)])
async def admin_ingest_text(payload: AdminTextFeedRequest):
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Circular or handover content cannot be empty.")
    try:
        return pipeline.admin_ingest_text(
            title=payload.title.strip() or "University Circular",
            content=payload.content.strip(),
            category=payload.category,
            institution=payload.institution,
            language=payload.language,
        )
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/ingest/voice", dependencies=[Depends(require_admin_write)])
async def admin_ingest_voice(
    audio: UploadFile = File(...),
    title: str = Form("Graduating Senior Voice Handover"),
    institution: str = Form("SSGMCE_SGBAU"),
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
            institution=institution,
            language_code=language_code,
        )
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/scrape", dependencies=[Depends(require_admin_write)])
async def admin_scrape_portal(payload: AdminScrapeRequest):
    ssrf_err = validate_public_url(payload.url)
    if ssrf_err:
        raise HTTPException(status_code=400, detail=ssrf_err)
    try:
        return pipeline.admin_scrape_url(
            url=payload.url.strip(),
            title=payload.title,
            category=payload.category,
            institution=payload.institution,
        )
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/dictate", dependencies=[Depends(require_admin_write)])
async def admin_dictate_circular(
    audio: UploadFile = File(...),
    language_code: str = Form("en-IN"),
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Dictation audio is empty.")
    try:
        return pipeline.admin_dictate_circular(
            audio_bytes=audio_bytes,
            filename=audio.filename or "dictation.webm",
            language_code=language_code,
        )
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.post("/api/admin/briefing", dependencies=[Depends(require_admin_write)])
async def admin_audio_briefing(payload: AdminBriefingRequest):
    try:
        return pipeline.admin_generate_audio_briefing(
            workspace_id=payload.workspace_id,
            topic=payload.topic.strip() or "Key campus rules and senior warnings",
            language_code=payload.language_code,
            expressive_tts=payload.expressive_tts,
        )
    except SarvamServiceError as exc:
        return JSONResponse(status_code=exc.status_code or 502, content={"error": str(exc)})


@app.get("/api/admin/gaps")
async def admin_list_gaps(workspace_id: Optional[str] = None):
    return {"gaps": pipeline.gap_tracker.list_gaps(workspace_id)}


@app.post("/api/admin/gaps/heal", dependencies=[Depends(require_admin_write)])
async def admin_heal_gaps(workspace_id: str = "ssgmce_shegaon"):
    return pipeline.admin_heal_workspace_gaps(workspace_id)


@app.get("/api/admin/rsi/status")
async def admin_rsi_status():
    return {
        "speech_lexicon_rules": len(pipeline.lexicon.rules),
        "speech_lexicon_promotions": len(pipeline.lexicon.history),
        "open_knowledge_gaps": sum(1 for g in pipeline.gap_tracker.gaps if g.get("status") == "OPEN"),
        "self_healed_gaps": sum(1 for g in pipeline.gap_tracker.gaps if g.get("status") == "SELF_HEALED"),
    }


@app.post("/api/admin/documents/{doc_id}/status", dependencies=[Depends(require_admin_write)])
async def admin_update_document_status(doc_id: str, payload: DocumentStatusRequest):
    try:
        return pipeline.kg.set_document_status(
            doc_id=doc_id,
            status=payload.status,
            superseded_by=payload.superseded_by,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/admin/publish", dependencies=[Depends(require_admin_write)])
async def admin_publish():
    return pipeline.admin_publish()
