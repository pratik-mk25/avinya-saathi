"""Typed schemas for Knowledge Graph entities, relations, source documents, and voice responses."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    id: str
    name: str
    type: str = "RULE"  # CIRCULAR | ORDINANCE | RULE | CONDITION | SENIOR_TIP | CLUB_PROJECT | REQUIREMENT
    institution: str = "SSGMCE_SGBAU"  # UGC | IIT_MADRAS | SSGMCE_SGBAU
    summary: str
    clause_ref: str = ""
    source_doc_id: str = ""
    is_amendment: bool = False
    status: str = "ACTIVE"  # ACTIVE | SUPERSEDED | ARCHIVED
    effective_year: Optional[int] = None
    superseded_by: Optional[str] = None
    visibility: str = "PUBLIC"  # PUBLIC | RESTRICTED | SENSITIVE
    visibility_reason: Optional[str] = None


class GraphEdge(BaseModel):
    source: str
    target: str
    relation: str  # AMENDS | GOVERNS | REQUIRES | WARNS | SUPERSEDES | APPLIES_TO | PART_OF
    evidence: str = ""


class SourceDocument(BaseModel):
    id: str
    title: str
    category: str = "ORDINANCE"  # ORDINANCE | CIRCULAR | LAB_SOP | VOICE_HANDOVER
    institution: str = "SSGMCE_SGBAU"  # UGC | IIT_MADRAS | SSGMCE_SGBAU
    language: str = "en-IN"
    content: str
    ingested_via: str = "document_ai_ocr"
    status: str = "ACTIVE"  # ACTIVE | SUPERSEDED | ARCHIVED
    effective_year: Optional[int] = None
    superseded_by: Optional[str] = None
    visibility: str = "PUBLIC"  # PUBLIC | RESTRICTED | SENSITIVE
    visibility_reason: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ChecklistItem(BaseModel):
    step: str
    citation: str
    is_senior_tip: bool = False


class SaathiAnswer(BaseModel):
    question: str
    language_code: str
    verdict: str
    confidence: float
    is_grounded: bool
    grounding_score: float
    summary: str
    spoken_answer: str
    expressive_script: str
    checklist: list[ChecklistItem]
    official_portal_label: str = "Open University Exam / Academic Portal"
    audio_base64: Optional[str] = None
    audio_mime_type: Optional[str] = None
    traversed_nodes: list[dict[str, Any]] = Field(default_factory=list)
    traversed_edges: list[dict[str, Any]] = Field(default_factory=list)
    sarvam_products_used: list[str] = Field(default_factory=list)
    emotion_tone: str = "WARM_HELPER"
    emotion_cues: list[str] = Field(default_factory=list)
    response_type: str = "INFORMATIONAL"  # INFORMATIONAL | RECOMMENDATION | ELIGIBILITY_DECISION | UNKNOWN
    suggested_workspace_id: Optional[str] = None
    suggested_workspace_name: Optional[str] = None
    web_sources: list[dict[str, str]] = Field(default_factory=list)
    used_web_search: bool = False
    latency_ms: int = 0
    live_sarvam_mode: bool = False
