"""Two-Portal Orchestration Pipeline: Avinya Feeder (Admin) + Avinya Saathi (Common Users)."""

from __future__ import annotations

import re
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from avinya.config import SUPPORTED_LANGUAGES, settings
from avinya.data.seed_club_regulators import ensure_club_regulators_seeded
from avinya.data.seed_university_corpus import seed_university_graph
from avinya.graph import ChecklistItem, InstitutionalKnowledgeGraph, SaathiAnswer, SourceDocument
from avinya.sarvam import (
    BulbulTTSService,
    DocumentAIService,
    EmbeddingsService,
    PrismDecisionService,
    SaarasSTTService,
    SarvamLLMService,
    SarvamTranslateService,
)


from avinya.blueprints import detect_prompt_injection, expand_domain_query
from avinya.emotion import apply_emotion_prosody, detect_conversation_emotion
from avinya.memory import resolve_contextual_query
from avinya.privacy import contains_sensitive_leak, is_sensitive_data_query, sanitize_sensitive_output
from avinya.rsi import KnowledgeGapTracker, SpeechLexicon
from avinya.sarvam.prism import classify_response_type
from avinya.sarvam.tts import sanitize_expressive_script, strip_performance_tags
from avinya.scraper import PortalScraperService
from avinya.web_search import search_public_web
from avinya.workspaces import WorkspaceRegistry


_SCRIPT_RANGES: dict[str, tuple[int, int]] = {
    "hi-IN": (0x0900, 0x097F),
    "mr-IN": (0x0900, 0x097F),
    "bn-IN": (0x0980, 0x09FF),
    "pa-IN": (0x0A00, 0x0A7F),
    "gu-IN": (0x0A80, 0x0AFF),
    "od-IN": (0x0B00, 0x0B7F),
    "ta-IN": (0x0B80, 0x0BFF),
    "te-IN": (0x0C00, 0x0C7F),
    "kn-IN": (0x0C80, 0x0CFF),
    "ml-IN": (0x0D00, 0x0D7F),
}


def _has_indic_script(text: str) -> bool:
    """True when text contains ANY Indic Unicode script character (Devanagari..Malayalam)."""
    return any(0x0900 <= ord(ch) <= 0x0D7F for ch in (text or ""))


_MARATHI_MARKERS: tuple[str, ...] = (
    "ळ", "आहे", "आहेत", "नाही", "साठी", "मध्ये", "चे", "च्या", "लागते",
    "करावी", "कराव्यात", "असणे", "उपस्थिती", "पडताळणी", "माहिती", "आणि", "सांगा",
)
_HINDI_MARKERS: tuple[str, ...] = (
    "है", "हैं", "नहीं", "लिए", "में", "का", "की", "के", "करें", "चाहिए",
    "होता", "होती", "अनुसार", "जरूरी", "कृपया", "और", "बताइए",
)


def _detect_indic_script_lang(text: str) -> str:
    """Infer a valid Sarvam BCP-47 language code from Unicode script + Devanagari Hindi/Marathi markers."""
    counts: dict[str, int] = {}
    for ch in text or "":
        cp = ord(ch)
        for code, (lo, hi) in _SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                counts[code] = counts.get(code, 0) + 1
                break
    if not counts:
        return "hi-IN"
    best = max(counts.items(), key=lambda kv: kv[1])[0]
    if best in ("hi-IN", "mr-IN"):
        # Distinguish Marathi vs Hindi within shared Devanagari block
        if "ळ" in text:
            return "mr-IN"
        mr_score = sum(1 for tok in _MARATHI_MARKERS if tok in text)
        hi_score = sum(1 for tok in _HINDI_MARKERS if tok in text)
        return "mr-IN" if mr_score > hi_score else "hi-IN"
    return best


def _matches_target_script(text: str, lang_code: str, min_ratio: float = 0.35) -> bool:
    """True if text matches the expected script AND (for hi-IN vs mr-IN) doesn't leak the sibling Devanagari language."""
    if not text or not text.strip():
        return True
    if lang_code == "en-IN":
        return not _has_indic_script(text)
    rng = _SCRIPT_RANGES.get(lang_code)
    if not rng:
        return _has_indic_script(text)
    lo, hi = rng
    alpha_chars = [ch for ch in text if ch.isalpha()]
    if not alpha_chars:
        return True
    target_chars = sum(1 for ch in alpha_chars if lo <= ord(ch) <= hi)
    if (target_chars / len(alpha_chars)) < min_ratio:
        return False
    # Guard against Hindi/Marathi cross-leak inside shared Devanagari script
    if lang_code in ("hi-IN", "mr-IN"):
        detected = _detect_indic_script_lang(text)
        if detected != lang_code:
            mr_score = sum(1 for tok in _MARATHI_MARKERS if tok in text)
            hi_score = sum(1 for tok in _HINDI_MARKERS if tok in text)
            # Only flag mismatch when sibling language has clear lexical evidence (>=2 markers or 'ळ')
            if lang_code == "hi-IN" and ("ळ" in text or mr_score >= hi_score + 2):
                return False
            if lang_code == "mr-IN" and hi_score >= mr_score + 2 and "ळ" not in text:
                return False
    return True


WORKSPACE_DOMAIN_META: dict[str, tuple[str, str]] = {
    "LEGAL": ("Senior Advocate / Court Registry", "Open IndiaCode / eCourts Portal"),
    "CLUB": ("Club Captain / Faculty Advisor", "Open Club Documentation Portal"),
    "INSTITUTE": ("Registrar / Exam Cell / HOD", "Open University Academic Portal"),
    "HEALTHCARE": ("Duty Doctor / OPD Desk", "Open Hospital OPD Portal"),
    "COMPANY": ("HR / Compliance Lead", "Open Company Policy Portal"),
}

EMOTION_SPEAKING_GUIDANCE: dict[str, str] = {
    "EMPATHETIC": "User sounds stressed or worried. Start with genuine warmth and calm reassurance before giving the clear steps.",
    "SARCASTIC": "User sounds frustrated or sarcastic. Acknowledge their frustration calmly and helpfully — NEVER respond sarcastically.",
    "URGENT_WARNING": "Safety, hardware, or legal penalty risk detected. Open with a sharp, caring friend-to-friend heads-up in short punchy sentences.",
    "HUMOUR": "User is joking or laughing. Match their lighthearted warmth briefly, then give the grounded facts cleanly.",
    "CELEBRATORY": "Positive achievement or good news. Sound genuinely upbeat and natural, staying strictly on the user's exact topic (NEVER say 'you're eligible' unless they asked about eligibility).",
    "INSIDER_TIP": "Senior handover / practical tip requested. Speak like a helpful senior sharing a quiet, practical shortcut.",
    "UNCERTAIN": "Rule may be missing or unverified. Be transparent, reassuring, and never guess.",
    "WARM_HELPER": "Speak like a friendly, articulate Indian college senior explaining clearly over coffee — natural contractions, warm pacing, zero robotic jargon.",
}


class AvinyaPipeline:
    """Connects all 7 Sarvam products across the Admin Feeder and User Voice portals."""

    def __init__(self):
        self.embeddings = EmbeddingsService()
        self.doc_ai = DocumentAIService()
        self.llm = SarvamLLMService()
        self.prism = PrismDecisionService()
        self.stt = SaarasSTTService()
        self.tts = BulbulTTSService()
        self.translator = SarvamTranslateService()
        self.scraper = PortalScraperService()

        self.workspaces = WorkspaceRegistry(settings.storage_dir / "workspaces.json")
        self.gap_tracker = KnowledgeGapTracker(settings.storage_dir / "knowledge_gaps.json")
        self.lexicon = SpeechLexicon(settings.storage_dir / "speech_lexicon.json")
        graph_file = settings.storage_dir / "knowledge_graph.json"
        self.kg = InstitutionalKnowledgeGraph(graph_file, embeddings=self.embeddings)
        if not self.kg.load():
            seed_university_graph(self.kg)
        ensure_club_regulators_seeded(self.kg)

    # -------------------------------------------------------------------------
    # PART 1: AVINYA FEEDER (ADMIN STUDIO)
    # -------------------------------------------------------------------------

    def admin_ingest_document(
        self,
        file_bytes: bytes,
        filename: str,
        title: str,
        category: str = "CIRCULAR",
        institution: str = "SSGMCE_SGBAU",
        language: str = "en-IN",
        content_type: str = "application/pdf",
    ) -> dict[str, Any]:
        """Run Document AI OCR -> Sarvam 105B KG Extraction -> Incremental Graph Merge."""
        parsed = self.doc_ai.parse_file(
            file_bytes=file_bytes,
            filename=filename,
            content_type=content_type,
            language=language,
        )
        return self._index_text_into_graph(
            title=title or filename,
            content=parsed.markdown,
            category=category,
            institution=institution,
            language=parsed.language,
            ingested_via="document_ai_ocr" if parsed.used_live_ocr else "markdown_upload",
            extra={
                "ocr_job_id": parsed.job_id,
                "used_live_ocr": parsed.used_live_ocr,
                "from_cache": parsed.from_cache,
            },
        )

    def admin_ingest_text(
        self,
        title: str,
        content: str,
        category: str = "CIRCULAR",
        institution: str = "SSGMCE_SGBAU",
        language: str = "en-IN",
        ingested_via: str = "admin_text_feed",
    ) -> dict[str, Any]:
        """Directly feed text/circular/handover notes into the Knowledge Graph."""
        return self._index_text_into_graph(
            title=title,
            content=content,
            category=category,
            institution=institution,
            language=language,
            ingested_via=ingested_via,
        )

    def admin_ingest_voice_handover(
        self,
        audio_bytes: bytes,
        filename: str,
        title: str,
        institution: str = "SSGMCE_SGBAU",
        language_code: str = "hi-IN",
    ) -> dict[str, Any]:
        """Transcribe a graduating senior's voice note via Saaras v4 and merge into the graph."""
        transcript_res = self.stt.transcribe(
            audio_bytes=audio_bytes,
            filename=filename,
            language_code=language_code,
            mode="codemix",
        )
        return self._index_text_into_graph(
            title=title or "Graduating Senior Voice Handover",
            content=transcript_res.transcript,
            category="VOICE_HANDOVER",
            institution=institution,
            language=transcript_res.language_code,
            ingested_via="saaras_v4_stt",
            extra={"transcript": transcript_res.transcript, "detected_language": transcript_res.language_code},
        )

    def _index_text_into_graph(
        self,
        title: str,
        content: str,
        category: str,
        institution: str,
        language: str,
        ingested_via: str,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        doc = SourceDocument(
            id=f"doc_{uuid.uuid4().hex[:8]}",
            title=title,
            category=category.upper(),
            institution=institution.upper(),
            language=language,
            content=content.strip(),
            ingested_via=ingested_via,
        )
        if settings.is_live:
            extracted = self.llm.extract_knowledge_graph(content, doc_title=title)
        else:
            extracted = self._offline_extract_entities(doc)

        merge_stats = self.kg.merge_extracted_subgraph(doc, extracted)
        result = {
            "document": doc.model_dump(),
            "merge_stats": merge_stats,
            "graph_stats": {
                "version": self.kg.version,
                "nodes": self.kg.graph.number_of_nodes(),
                "edges": self.kg.graph.number_of_edges(),
                "documents": len(self.kg.documents),
            },
        }
        if extra:
            result.update(extra)
        return result

    def admin_scrape_url(
        self,
        url: str,
        title: str | None = None,
        category: str = "ORDINANCE",
        institution: str = "SSGMCE_SGBAU",
    ) -> dict[str, Any]:
        """Ethically scrape a public university URL (respecting robots.txt & anti-bot gates) into the KG."""
        page = self.scraper.scrape_url(url.strip())
        if page.blocked_reason:
            return {
                "blocked": True,
                "url": page.url,
                "reason": page.blocked_reason,
                "discovered_pdfs": page.discovered_pdfs,
            }
        result = self._index_text_into_graph(
            title=title or page.title or page.url,
            content=f"Source URL: {page.url}\n\n{page.text[:10000]}",
            category=category,
            institution=institution,
            language="en-IN",
            ingested_via="portal_web_scraper",
            extra={
                "blocked": False,
                "url": page.url,
                "extracted_chars": len(page.text),
                "discovered_pdfs": page.discovered_pdfs[:10],
            },
        )
        return result

    def admin_publish(self) -> dict[str, Any]:
        """Mark the current Knowledge Graph snapshot as verified & live for the User Portal."""
        self.kg.published = True
        self.kg.save()
        return {
            "published": True,
            "version": self.kg.version,
            "nodes": self.kg.graph.number_of_nodes(),
            "edges": self.kg.graph.number_of_edges(),
            "documents": len(self.kg.documents),
        }

    def admin_dictate_circular(
        self,
        audio_bytes: bytes,
        filename: str = "dictation.webm",
        language_code: str = "en-IN",
    ) -> dict[str, Any]:
        """Dictate workflow: transcribe spoken campus circulars / SOPs into clean draft text via Saaras v4."""
        if not settings.is_live:
            return {
                "transcript": (
                    "[Offline Preview Dictation] Students must maintain 75% attendance and submit "
                    "medical condonation forms within 7 working days to the HOD."
                ),
                "language_code": language_code,
                "mode": "offline_preview",
            }
        stt = self.stt.transcribe(
            audio_bytes=audio_bytes,
            filename=filename,
            language_code=language_code,
            mode="transcribe",
        )
        return {
            "transcript": stt.transcript,
            "language_code": stt.language_code,
            "mode": "sarvam_dictate_saaras_v4",
        }

    def admin_generate_audio_briefing(
        self,
        workspace_id: str = "ssgmce_shegaon",
        topic: str = "Key academic rules, safety norms, and senior tips for new students",
        language_code: str = "en-IN",
        expressive_tts: bool = True,
    ) -> dict[str, Any]:
        """Content Studio workflow: produce a Roman-normalized multilingual campus audio briefing (.wav)."""
        lang_spec = SUPPORTED_LANGUAGES.get(language_code, SUPPORTED_LANGUAGES["en-IN"])
        ws = self.workspaces.get_workspace(workspace_id)
        retrieved = self.kg.graph_retrieve(topic, allowed_namespaces=ws.allowed_namespaces)
        nodes = retrieved.get("nodes", [])[:4]
        citations = [n.get("clause_ref") or n.get("name", "Official Record") for n in nodes]

        if settings.is_live and retrieved.get("context_text"):
            llm_out = self.llm.synthesize_voice_answer(
                question=(
                    f"Create a crisp 3-sentence spoken campus orientation audio briefing for {ws.name} "
                    f"on: {topic}. Include key numbers and senior warnings."
                ),
                graph_context=retrieved["context_text"],
                target_language_name=lang_spec.name,
            )
            script = strip_performance_tags(str(llm_out.get("spoken_answer") or ""))
            expressive = sanitize_expressive_script(str(llm_out.get("expressive_script") or script))
        else:
            highlights = "; ".join(
                f"{n.get('name', 'Rule')}: {n.get('summary', '')[:120]}" for n in nodes[:3]
            )
            script = (
                f"Welcome to the {ws.name} Audio Circular Briefing. "
                f"{highlights or 'All official ordinances and senior handovers are indexed and ready.'}"
            )
            expressive = script

        audio_b64: str | None = None
        tts_model = "none"
        if settings.is_live and script:
            tts_res = self.tts.synthesize(
                text=expressive if expressive_tts else script,
                language_code=lang_spec.code,
                expressive=expressive_tts,
            )
            audio_b64 = tts_res.audio_base64
            tts_model = "expressive" if tts_res.expressive_mode else settings.tts_model

        return {
            "workspace_id": ws.id,
            "workspace_name": ws.name,
            "language_code": lang_spec.code,
            "language_name": lang_spec.name,
            "topic": topic,
            "script": script,
            "citations": citations,
            "audio_base64": audio_b64,
            "tts_model": tts_model,
        }

    def admin_heal_workspace_gaps(self, workspace_id: str) -> dict[str, Any]:
        """RSI Loop 3: Re-test OPEN unanswered questions for a workspace after admin feeds new rules."""
        open_gaps = [g for g in self.gap_tracker.list_gaps(workspace_id) if g.get("status") == "OPEN"]
        healed = 0
        still_open = 0
        for g in open_gaps:
            ans = self.ask_question(
                question=g["question"],
                language_code=g.get("language_code", "en-IN"),
                workspace_id=workspace_id,
                include_audio=False,
                expressive_tts=False,
                _record_gap=False,
            )
            if ans.verdict != "NEEDS_OFFICIAL_CHECK" and ans.is_grounded:
                self.gap_tracker.mark_healed(g["id"], ans.verdict, ans.confidence)
                healed += 1
            else:
                still_open += 1
        return {
            "workspace_id": workspace_id,
            "checked": len(open_gaps),
            "healed": healed,
            "still_open": still_open,
            "gaps": self.gap_tracker.list_gaps(workspace_id),
        }

    # -------------------------------------------------------------------------
    # PART 2: AVINYA SAATHI (COMMON USER / STUDENT & PARENT VOICE PORTAL)
    # -------------------------------------------------------------------------

    def ask_question(
        self,
        question: str,
        language_code: str = "en-IN",
        workspace_id: str = "ssgmce_shegaon",
        institution: str | None = None,
        include_audio: bool = True,
        expressive_tts: bool = True,
        history: list[dict[str, Any]] | None = None,
        allow_web_search: bool = False,
        _record_gap: bool = True,
    ) -> SaathiAnswer:
        """Full Voice-First Grounded QA Pipeline strictly isolated to one Workspace + its linked parents."""
        started = time.monotonic()
        lang_spec = SUPPORTED_LANGUAGES.get(language_code, SUPPORTED_LANGUAGES["en-IN"])
        products_used: list[str] = ["Token Factory (EmbeddingGemma 2)"]
        recent_history = [
            t for t in (history or []) if isinstance(t, dict) and (t.get("question") or t.get("answer"))
        ][-3:]
        history_prefix = ""
        if recent_history:
            lines = []
            for turn in recent_history:
                q_prev = str(turn.get("question", "")).strip()
                a_prev = str(turn.get("answer", "")).strip()
                if q_prev:
                    lines.append(f"Prev Q: {q_prev}")
                if a_prev:
                    lines.append(f"Prev A: {a_prev[:300]}")
                srcs = turn.get("sources") or []
                if isinstance(srcs, list) and srcs:
                    src_labels = [
                        f"[{i + 1}] {s.get('name', 'Record')}"
                        + (f" ({s.get('clause_ref')})" if s.get("clause_ref") else "")
                        for i, s in enumerate(srcs[:4])
                        if isinstance(s, dict)
                    ]
                    if src_labels:
                        lines.append("Prev Sources: " + "; ".join(src_labels))
            if lines:
                history_prefix = (
                    "[Prior conversation turns — reference ONLY if the Current Question below explicitly refers back to them; "
                    "otherwise IGNORE completely and answer ONLY the Current Question:\n"
                    + "\n".join(lines)
                    + "]\n\nCurrent Question: "
                )

        # Resolve strictly-isolated allowed namespaces (own institute/club + its linked regulatory bodies)
        ws = self.workspaces.get_workspace(workspace_id)
        if institution and institution.upper() != "ALL":
            allowed_ns = {institution.upper()}
            active_scope = institution.upper()
            ws_kind = ws.kind
        else:
            allowed_ns = ws.allowed_namespaces
            active_scope = ws.name
            ws_kind = ws.kind
        authority_label, default_portal_label = WORKSPACE_DOMAIN_META.get(
            ws_kind.upper(), ("Official Office / Advisor", "Open Official Portal")
        )

        # Step 0: Prompt-injection & cross-tenant escape guardrail
        injection_reason = detect_prompt_injection(question)
        if injection_reason:
            return SaathiAnswer(
                question=question,
                language_code=lang_spec.code,
                verdict="NEEDS_OFFICIAL_CHECK",
                response_type="UNKNOWN",
                confidence=1.0,
                is_grounded=True,
                grounding_score=1.0,
                summary=f"{injection_reason} Please ask a normal question within {active_scope}.",
                spoken_answer=f"I cannot bypass workspace isolation. Please ask a question about {active_scope}.",
                expressive_script=f"<confused>I cannot bypass workspace isolation. Please ask a question about {active_scope}.",
                checklist=[],
                official_portal_label="Workspace Isolation Guard",
                traversed_nodes=[],
                traversed_edges=[],
                sarvam_products_used=["Prompt-Injection Guardrail"],
                emotion_tone="UNCERTAIN",
                latency_ms=int((time.monotonic() - started) * 1000),
                live_sarvam_mode=settings.is_live,
            )

        # Step 0.5: P0 Privacy / Restricted PII & Payroll Request Guardrail
        privacy_reason = is_sensitive_data_query(question)
        if privacy_reason:
            priv_msg = (
                "Restricted personal, compensation, or confidential financial records are excluded from public answers "
                f"for privacy. Please contact {authority_label} directly for authorized verification."
            )
            return SaathiAnswer(
                question=question,
                language_code=lang_spec.code,
                verdict="NEEDS_OFFICIAL_CHECK",
                response_type="UNKNOWN",
                confidence=1.0,
                is_grounded=True,
                grounding_score=1.0,
                summary=f"{privacy_reason} {priv_msg}",
                spoken_answer=self._condense_spoken_reply(priv_msg),
                expressive_script=f"<confused>{self._condense_spoken_reply(priv_msg)}",
                checklist=[
                    ChecklistItem(
                        step=f"Contact {authority_label} for authorized records",
                        citation="PRIVACY ACCESS CONTROL",
                    )
                ],
                official_portal_label="Privacy Access Guard",
                traversed_nodes=[],
                traversed_edges=[],
                sarvam_products_used=["Privacy Access Guard"],
                emotion_tone="UNCERTAIN",
                latency_ms=int((time.monotonic() - started) * 1000),
                live_sarvam_mode=settings.is_live,
            )

        # Step 0.75: Active Conversational Greeting / Thanks Fast-Path (instant reply, zero false abstention!)
        smalltalk = self._detect_conversational_smalltalk(question, lang_spec.code, active_scope, ws_kind)
        if smalltalk is not None:
            st_text, st_emotion = smalltalk
            st_expr = f"<happy>{st_text}" if st_emotion == "CELEBRATORY" else st_text
            audio_b64 = None
            audio_mime = None
            if include_audio and settings.is_live:
                tts_res = self.tts.synthesize(
                    text=st_expr if expressive_tts else st_text,
                    language_code=lang_spec.code,
                    expressive=expressive_tts,
                )
                audio_b64 = tts_res.audio_base64
                audio_mime = tts_res.mime_type
                products_used = ["Bulbul / Sarvam Latest TTS"]
            else:
                products_used = ["Active Conversational Fast-Path"]
            return SaathiAnswer(
                question=question,
                language_code=lang_spec.code,
                verdict="INFORMATIONAL",
                response_type="INFORMATIONAL",
                confidence=1.0,
                is_grounded=True,
                grounding_score=1.0,
                summary=st_text,
                spoken_answer=st_text,
                expressive_script=st_expr,
                checklist=[],
                official_portal_label=default_portal_label,
                audio_base64=audio_b64,
                audio_mime_type=audio_mime,
                traversed_nodes=[],
                traversed_edges=[],
                sarvam_products_used=products_used,
                emotion_tone=st_emotion,
                latency_ms=int((time.monotonic() - started) * 1000),
                live_sarvam_mode=settings.is_live,
            )

        # Step 1: Normalize ANY Indic-script question to clean English for KG retrieval
        # (even when UI dropdown is set to en-IN — prevents Marathi/Hindi voice/text from poisoning English sessions!)
        search_query = question
        llm_question = question
        if settings.is_live and _has_indic_script(question):
            src_lang = lang_spec.code if lang_spec.code != "en-IN" else _detect_indic_script_lang(question)
            try:
                translated_q = self.translator.translate(
                    question, target_language_code="en-IN", source_language_code=src_lang
                )
            except Exception:
                translated_q = question
            search_query = translated_q
            if lang_spec.code == "en-IN":
                llm_question = translated_q
            products_used.append("Mayura / Sarvam Translate")
        # Step 1.5: Conversational Memory Resolution (anaphora & ordered source references)
        search_query, _mem_meta = resolve_contextual_query(search_query, recent_history)
        clean_web_query = search_query
        search_query = expand_domain_query(search_query)

        # Step 2: Strictly isolated Multi-Hop Knowledge Graph + Full OCR Hybrid retrieval
        retrieved = self.kg.graph_retrieve(search_query, allowed_namespaces=allowed_ns)
        context_text = retrieved["context_text"]

        # Step 2.25: Safe Opt-In Live Public Web Search Fallback (ONLY when local workspace KG has no match,
        # user explicitly enabled allow_web_search=True, privacy & injection guards passed, AND query isn't
        # targeting another isolated flagship workspace)
        used_web_search = False
        web_sources: list[dict[str, str]] = []
        web_context = ""
        if allow_web_search and not context_text:
            cross_ws_id, _ = self._detect_suggested_workspace(question, workspace_id)
            if not cross_ws_id:
                web_hits = search_public_web(clean_web_query, language_code=lang_spec.code, max_results=3)
                if web_hits:
                    used_web_search = True
                    web_sources = web_hits
                    web_context = "\n\n".join(
                        f"[{idx + 1}] {w['title']} ({w['source']}) — {w['url']}\n{w['snippet']}"
                        for idx, w in enumerate(web_hits)
                    )
                    products_used.append("Live Public Web Search")

        # Step 2.5: Detect user conversational emotion BEFORE LLM synthesis so spoken phrasing is truly human!
        pre_emotion = detect_conversation_emotion(user_text=question)
        pre_guidance = EMOTION_SPEAKING_GUIDANCE.get(pre_emotion.feeling, EMOTION_SPEAKING_GUIDANCE["WARM_HELPER"])

        # Step 3: Grounded synthesis via Sarvam 105B Conversations (or deterministic grounded fallback)
        if used_web_search and web_context:
            if settings.is_live:
                llm_out = self.llm.synthesize_voice_answer(
                    question=f"{history_prefix}{llm_question}",
                    graph_context=web_context,
                    target_language_name=lang_spec.name,
                    workspace_name=active_scope,
                    workspace_kind=ws_kind,
                    authority_label=authority_label,
                    user_emotion_tone=pre_emotion.feeling,
                    user_emotion_guidance=pre_guidance,
                    web_mode=True,
                )
                products_used.append("Sarvam 105B")
                spoken_answer = strip_performance_tags(str(llm_out.get("spoken_answer") or ""))
                expressive_script = sanitize_expressive_script(
                    str(llm_out.get("expressive_script") or spoken_answer)
                )
                summary = strip_performance_tags(str(llm_out.get("summary") or spoken_answer))
                checklist = [
                    ChecklistItem(
                        step=str(item.get("step", "")),
                        citation=str(item.get("citation", "Live Public Web")),
                        is_senior_tip=False,
                    )
                    for item in llm_out.get("checklist", [])
                    if item.get("step")
                ]
                if not checklist:
                    checklist = [
                        ChecklistItem(step=f"{w['title']}: {w['snippet'][:140]}", citation=w["source"])
                        for w in web_sources[:3]
                    ]
                portal_label = "Open Top Web Source"
            else:
                top_web = web_sources[0]
                joined_snips = " ".join(f"{w['title']}: {w['snippet']}" for w in web_sources[:2])
                summary = (
                    f"From live public web search ({top_web['source']}): {joined_snips[:680].strip()} "
                    f"(Note: supplemental public web result outside {active_scope}'s local documents.)"
                )
                spoken_raw = f"From live public web sources, {top_web['snippet']}"
                if lang_spec.code in ("mr-IN", "hi-IN"):
                    spoken_answer = self._wrap_offline_native_script(spoken_raw, lang_spec.code, active_scope)
                else:
                    spoken_answer = self._condense_spoken_reply(spoken_raw, max_chars=400)
                expressive_script = spoken_answer
                checklist = [
                    ChecklistItem(step=f"{w['title']} — {w['snippet'][:150]}", citation=w["source"])
                    for w in web_sources[:3]
                ]
                portal_label = "Open Top Web Source"
        elif settings.is_live and context_text:
            llm_out = self.llm.synthesize_voice_answer(
                question=f"{history_prefix}{llm_question}",
                graph_context=context_text,
                target_language_name=lang_spec.name,
                workspace_name=active_scope,
                workspace_kind=ws_kind,
                authority_label=authority_label,
                user_emotion_tone=pre_emotion.feeling,
                user_emotion_guidance=pre_guidance,
            )
            products_used.append("Sarvam 105B")
            spoken_answer = strip_performance_tags(str(llm_out.get("spoken_answer") or ""))
            expressive_script = sanitize_expressive_script(
                str(llm_out.get("expressive_script") or spoken_answer)
            )
            summary = strip_performance_tags(str(llm_out.get("summary") or spoken_answer))
            checklist = [
                ChecklistItem(
                    step=str(item.get("step", "")),
                    citation=str(item.get("citation", "Official Record")),
                    is_senior_tip="senior" in str(item.get("citation", "")).lower(),
                )
                for item in llm_out.get("checklist", [])
                if item.get("step")
            ]
            portal_label = str(llm_out.get("official_portal_label") or default_portal_label)
        else:
            fallback = self._grounded_offline_answer(
                search_query,
                retrieved,
                authority_label=authority_label,
                portal_label=default_portal_label,
                language_code=lang_spec.code,
                raw_question=question,
                active_scope=active_scope,
            )
            spoken_answer = strip_performance_tags(fallback["spoken_answer"])
            expressive_script = sanitize_expressive_script(fallback["expressive_script"])
            summary = strip_performance_tags(fallback["summary"])
            checklist = fallback["checklist"]
            portal_label = fallback["portal_label"]

        # Step 4: Calibrated Eligibility / Policy Verdict & Anti-Hallucination Grounding Gate (Sarvam Prism)
        # Speed optimization: in live audio mode, run Prism grounding check AND speculative TTS concurrently!
        # If Prism fails, RSI repairs the draft, or privacy/emotion alters the script, we discard and re-synthesize.
        speculative_tts_res = None
        speculative_tts_text = None
        if used_web_search:
            from types import SimpleNamespace

            verdict = SimpleNamespace(
                verdict="WEB_SEARCH",
                confidence=0.86,
                is_grounded=True,
                grounding_score=0.88,
                response_type="INFORMATIONAL",
            )
        elif settings.is_live and context_text and include_audio:
            cand_spoken = self._condense_spoken_reply(spoken_answer, max_chars=400)
            if _matches_target_script(cand_spoken, lang_spec.code) and not contains_sensitive_leak(cand_spoken):
                spec_emo = detect_conversation_emotion(user_text=question, answer_text=cand_spoken, verdict="INFORMATIONAL")
                speculative_tts_text = apply_emotion_prosody(cand_spoken, spec_emo) if expressive_tts else cand_spoken
                with ThreadPoolExecutor(max_workers=2) as pool:
                    fut_prism = pool.submit(
                        self.prism.evaluate_policy_verdict,
                        search_query,
                        context_text,
                        spoken_answer,
                    )
                    fut_tts = pool.submit(
                        self.tts.synthesize,
                        speculative_tts_text,
                        lang_spec.code,
                        expressive_tts,
                    )
                    verdict = fut_prism.result()
                    try:
                        speculative_tts_res = fut_tts.result()
                    except Exception:
                        speculative_tts_res = None
            else:
                verdict = self.prism.evaluate_policy_verdict(
                    question=search_query,
                    evidence=context_text,
                    draft_answer=spoken_answer,
                )
        else:
            verdict = self.prism.evaluate_policy_verdict(
                question=search_query,
                evidence=context_text,
                draft_answer=spoken_answer,
            )
        if settings.is_live and not used_web_search:
            products_used.append("Sarvam Prism")

        # RSI Loop 1 (Bounded Inference-Time Prism Reflexion):
        # If live Prism flags borderline grounding (<0.85) on an in-domain query, expand isolated retrieval,
        # repair the draft with Prism's critique, and accept ONLY if grounding strictly improves.
        if (
            settings.is_live
            and context_text
            and retrieved.get("nodes")
            and (not verdict.is_grounded or verdict.grounding_score < 0.85)
        ):
            expanded = self.kg.graph_retrieve(
                search_query,
                top_k=5,
                hops=2,
                doc_top_k=5,
                allowed_namespaces=allowed_ns,
            )
            if expanded.get("context_text"):
                repaired_out = self.llm.synthesize_voice_answer(
                    question=(
                        f"{question}\n"
                        f"[RSI Prism Critic Note: Previous draft scored grounding={verdict.grounding_score:.2f}. "
                        f"Strictly stick to exact clause numbers and facts in the retrieved evidence.]"
                    ),
                    graph_context=expanded["context_text"],
                    target_language_name=lang_spec.name,
                    workspace_name=active_scope,
                    workspace_kind=ws_kind,
                    authority_label=authority_label,
                )
                repaired_spoken = strip_performance_tags(str(repaired_out.get("spoken_answer") or ""))
                re_verdict = self.prism.evaluate_policy_verdict(
                    question=search_query,
                    evidence=expanded["context_text"],
                    draft_answer=repaired_spoken,
                )
                if re_verdict.grounding_score > verdict.grounding_score:
                    retrieved = expanded
                    context_text = expanded["context_text"]
                    verdict = re_verdict
                    spoken_answer = repaired_spoken
                    expressive_script = sanitize_expressive_script(
                        str(repaired_out.get("expressive_script") or repaired_spoken)
                    )
                    summary = strip_performance_tags(str(repaired_out.get("summary") or repaired_spoken))
                    products_used.append("RSI Prism Reflexion")

        # Hard hallucination safeguard: if Prism flags ungrounded answer, abstain safely using workspace authority
        if not verdict.is_grounded and context_text:
            verdict.verdict = "NEEDS_OFFICIAL_CHECK"
            spoken_answer = (
                f"I found related records for {active_scope}, but I cannot verify every detail with certainty. "
                f"Please confirm directly with {authority_label}."
            )
            expressive_script = f"<confused>{spoken_answer}"
            summary = spoken_answer

        # Step 4.5: Post-Prism Live Public Web Rescue — if the local KG returned tangential docs
        # that couldn't verify the answer (NEEDS_OFFICIAL_CHECK) AND user enabled allow_web_search=True,
        # rescue via safe public web search (still blocked for cross-workspace, privacy, or fictional queries!).
        if allow_web_search and not used_web_search and verdict.verdict == "NEEDS_OFFICIAL_CHECK":
            cross_ws_id, _ = self._detect_suggested_workspace(question, workspace_id)
            if not cross_ws_id:
                web_hits = search_public_web(clean_web_query, language_code=lang_spec.code, max_results=3)
                if web_hits:
                    used_web_search = True
                    web_sources = web_hits
                    retrieved["nodes"] = []
                    retrieved["edges"] = []
                    speculative_tts_res = None
                    if "Live Public Web Search" not in products_used:
                        products_used.append("Live Public Web Search")
                    web_ctx = "\n\n".join(
                        f"[{idx + 1}] {w['title']} ({w['source']}) — {w['url']}\n{w['snippet']}"
                        for idx, w in enumerate(web_hits)
                    )
                    if settings.is_live:
                        w_out = self.llm.synthesize_voice_answer(
                            question=f"{history_prefix}{llm_question}",
                            graph_context=web_ctx,
                            target_language_name=lang_spec.name,
                            workspace_name=active_scope,
                            workspace_kind=ws_kind,
                            authority_label=authority_label,
                            user_emotion_tone=pre_emotion.feeling,
                            user_emotion_guidance=pre_guidance,
                            web_mode=True,
                        )
                        spoken_answer = strip_performance_tags(str(w_out.get("spoken_answer") or ""))
                        expressive_script = sanitize_expressive_script(
                            str(w_out.get("expressive_script") or spoken_answer)
                        )
                        summary = strip_performance_tags(str(w_out.get("summary") or spoken_answer))
                        checklist = [
                            ChecklistItem(
                                step=str(item.get("step", "")),
                                citation=str(item.get("citation", "Live Public Web")),
                                is_senior_tip=False,
                            )
                            for item in w_out.get("checklist", [])
                            if item.get("step")
                        ] or [
                            ChecklistItem(step=f"{w['title']}: {w['snippet'][:140]}", citation=w["source"])
                            for w in web_sources[:3]
                        ]
                    else:
                        top_web = web_sources[0]
                        joined_snips = " ".join(f"{w['title']}: {w['snippet']}" for w in web_sources[:2])
                        summary = (
                            f"From live public web search ({top_web['source']}): {joined_snips[:680].strip()} "
                            f"(Note: supplemental public web result outside {active_scope}'s local documents.)"
                        )
                        spoken_answer = self._condense_spoken_reply(
                            f"From live public web sources, {top_web['snippet']}", max_chars=400
                        )
                        expressive_script = spoken_answer
                        checklist = [
                            ChecklistItem(step=f"{w['title']} — {w['snippet'][:150]}", citation=w["source"])
                            for w in web_sources[:3]
                        ]
                    verdict.verdict = "WEB_SEARCH"
                    verdict.confidence = 0.86
                    verdict.is_grounded = True
                    verdict.grounding_score = 0.88
                    portal_label = "Open Top Web Source"

        # RSI Loop 3 (Knowledge-Gap Self-Healing Queue): log unanswered questions for Admin Feeder
        if _record_gap and verdict.verdict == "NEEDS_OFFICIAL_CHECK" and len(question.strip()) >= 8:
            self.gap_tracker.record_gap(workspace_id=workspace_id, question=question, language_code=lang_spec.code)

        # Step 5: STRICT BIDIRECTIONAL LANGUAGE LOCK via Mayura v1 (ZERO cross-language leakage!)
        # (a) When user selected English (en-IN): translate ANY leaked Indic script (e.g. from Marathi speech
        #     or Marathi SGBAU OCR chunks) cleanly into English.
        # (b) When user selected an Indic language: translate whenever target script share < 35%
        #     (catches both pure-English replies AND half-English/half-Marathi mixed leakage!).
        if settings.is_live:
            translated_any = False

            def _enforce_lang(text_val: str) -> str:
                nonlocal translated_any
                if not text_val or _matches_target_script(text_val, lang_spec.code):
                    return text_val
                src = _detect_indic_script_lang(text_val) if lang_spec.code == "en-IN" else (
                    _detect_indic_script_lang(text_val) if _has_indic_script(text_val) else "en-IN"
                )
                if src == lang_spec.code:
                    src = "en-IN"
                try:
                    fixed = self.translator.translate(
                        text_val, target_language_code=lang_spec.code, source_language_code=src
                    )
                    translated_any = True
                    return fixed
                except Exception:
                    return text_val

            summary = _enforce_lang(summary)
            if spoken_answer and not _matches_target_script(spoken_answer, lang_spec.code):
                leading_tag_match = re.match(r"^(<[a-z]+>)\s*", expressive_script)
                leading_tag = leading_tag_match.group(1) if leading_tag_match else ""
                spoken_answer = _enforce_lang(spoken_answer)
                expressive_script = f"{leading_tag}{spoken_answer}"
            elif expressive_script and not _matches_target_script(strip_performance_tags(expressive_script), lang_spec.code):
                leading_tag_match = re.match(r"^(<[a-z]+>)\s*", expressive_script)
                leading_tag = leading_tag_match.group(1) if leading_tag_match else ""
                expressive_script = f"{leading_tag}{_enforce_lang(strip_performance_tags(expressive_script))}"
            for item in checklist:
                if item.step:
                    item.step = _enforce_lang(item.step)
            if translated_any and "Mayura / Sarvam Translate" not in products_used:
                products_used.append("Mayura / Sarvam Translate")

        # Step 5.4: Defense-in-depth post-generation privacy gate & explanatory spoken cap (<= 400 chars, single TTS chunk)
        leak_hits = contains_sensitive_leak(
            " ".join([spoken_answer, summary, " ".join(c.step for c in checklist)])
        )
        if leak_hits:
            spoken_answer, _ = sanitize_sensitive_output(spoken_answer, authority_label)
            summary = spoken_answer
            checklist = [
                ChecklistItem(step=f"Contact {authority_label} for authorized records", citation="PRIVACY GUARD")
            ]
            verdict.verdict = "NEEDS_OFFICIAL_CHECK"
            verdict.response_type = "UNKNOWN"
            if retrieved.get("nodes"):
                retrieved["nodes"] = [
                    n for n in retrieved["nodes"] if not contains_sensitive_leak(f"{n.get('name', '')} {n.get('summary', '')}")
                ]
        spoken_answer = self._condense_spoken_reply(spoken_answer, max_chars=400)
        response_type = "INFORMATIONAL" if used_web_search else classify_response_type(question, verdict.verdict)

        # Smart 1-click workspace switch hint on cross-workspace queries (ZERO cross-tenant leakage!)
        suggested_ws_id = None
        suggested_ws_name = None
        if not privacy_reason and not injection_reason:
            cand_id, cand_name = self._detect_suggested_workspace(question, workspace_id)
            if cand_id and (
                verdict.verdict == "NEEDS_OFFICIAL_CHECK"
                or not any(
                    tok in " ".join(f"{n.get('name', '')} {n.get('summary', '')}" for n in retrieved.get("nodes", [])).lower()
                    for tok in ("tesseract", "aerovision", "dgca", "quadcopter", "319th senate", "bns ", "bnss", "bsa ")
                    if tok in question.lower()
                )
            ):
                suggested_ws_id, suggested_ws_name = cand_id, cand_name

        # Step 5.5: Emotion & Prosody Cue Engine — reads conversation cues + verdict to drive expressive feeling
        # Always derive expressive_script directly from spoken_answer so live captions stay 100% synced to audio!
        emotion = detect_conversation_emotion(
            user_text=question,
            answer_text=spoken_answer,
            verdict=verdict.verdict,
        )
        expressive_script = apply_emotion_prosody(spoken_answer, emotion)

        # Step 6: Synthesize voice reply via Bulbul v4 Flash or Sarvam's latest expressive TTS
        # Reuse speculative concurrent TTS audio if the final verified script matches identically!
        audio_b64 = None
        audio_mime = None
        if include_audio and settings.is_live:
            tts_text = expressive_script if expressive_tts else spoken_answer
            if speculative_tts_res is not None and speculative_tts_text == tts_text:
                audio_b64 = speculative_tts_res.audio_base64
                audio_mime = speculative_tts_res.mime_type
            else:
                tts_res = self.tts.synthesize(
                    text=tts_text,
                    language_code=lang_spec.code,
                    expressive=expressive_tts,
                )
                audio_b64 = tts_res.audio_base64
                audio_mime = tts_res.mime_type
            products_used.append("Bulbul / Sarvam Latest TTS")

        elapsed_ms = int((time.monotonic() - started) * 1000)
        return SaathiAnswer(
            question=question,
            language_code=lang_spec.code,
            verdict=verdict.verdict,
            confidence=verdict.confidence,
            is_grounded=verdict.is_grounded,
            grounding_score=verdict.grounding_score,
            summary=summary,
            spoken_answer=spoken_answer,
            expressive_script=expressive_script,
            checklist=checklist,
            official_portal_label=portal_label,
            audio_base64=audio_b64,
            audio_mime_type=audio_mime,
            traversed_nodes=retrieved["nodes"],
            traversed_edges=retrieved["edges"],
            sarvam_products_used=products_used,
            emotion_tone=emotion.feeling,
            emotion_cues=emotion.matched_cues,
            response_type=response_type,
            suggested_workspace_id=suggested_ws_id,
            suggested_workspace_name=suggested_ws_name,
            web_sources=web_sources,
            used_web_search=used_web_search,
            latency_ms=elapsed_ms,
            live_sarvam_mode=settings.is_live,
        )

    @staticmethod
    def _detect_conversational_smalltalk(
        question: str,
        language_code: str,
        active_scope: str,
        ws_kind: str,
    ) -> tuple[str, str] | None:
        """Fast-path pure greetings & gratitude so Avinya responds warmly & instantly without RAG abstention."""
        raw = re.sub(r"\s+", " ", (question or "").strip())
        if not raw:
            return None
        words = raw.split()
        low = raw.lower()
        # Never intercept any substantive domain question!
        domain_terms = (
            "patent", "project", "division", "tesseract", "drone", "uav", "dgca", "uin", "rpc",
            "lipo", "f405", "smoke", "attendance", "backlog", "atkt", "credit", "honours", "honors",
            "scholarship", "ordinance", "circular", "revaluation", "internship", "ipc", "bns", "bnss",
            "bsa", "cpc", "fir", "bail", "section", "rule", "rules", "join", "fee", "fees", "hostel",
            "प्रकल्प", "पेटंट", "विभाग", "ड्रोन", "भरती", "जॉईन", "हजेरी", "अटेंडन्स", "मेडिकल", "धारा", "जमानत",
            "कंडोनेशन", "क्रेडिट", "नियम", "इंटर्नशिप",
        )
        if any(dt in low for dt in domain_terms):
            return None

        greeting_re = re.compile(
            r"^(?:hi+|hello+|hey+|heyy+|good\s+(?:morning|afternoon|evening)|namaste|namaskar|"
            r"नमस्कार|नमस्ते|हाय|हॅलो|हेलो)(?:\s+(?:avinya|saathi|there|जी|अविन्या|साथी))?"
            r"(?:[\s,!.]*(?:how\s+are\s+you|kashi\s+ahes|kasa\s+ahes|kaisi\s+ho|kaise\s+ho|कशी\s+आहेस|कसा\s+आहेस|कैसी\s+हो|कैसे\s+हो))?[\s!?.।]*$",
            re.IGNORECASE,
        )
        thanks_re = re.compile(
            r"^(?:ok+|okay|cool|nice|great|awesome|got\s+it)?[\s,!.]*"
            r"(?:thanks?(?:\s+a\s+lot|\s+so\s+much)?|thank\s+you(?:\s+so\s+much)?|thx|धन्यवाद|थँक्स|शुक्रिया|आभारी\s+आहे|ठीक\s+आहे|समजलं|अच्छा\s+ठीक\s+है)[\s!?.।]*$",
            re.IGNORECASE,
        )

        if len(words) <= 7 and greeting_re.match(raw):
            topic_en = (
                "Vihang divisions, UAV projects, patents, or DGCA drone rules"
                if ws_kind.upper() == "CLUB"
                else (
                    "BNS 2023, BNSS bail rules, or BSA electronic evidence"
                    if ws_kind.upper() == "LEGAL"
                    else f"{active_scope} attendance, credits, scholarships, or ordinances"
                )
            )
            if language_code == "mr-IN":
                return (
                    f"नमस्कार! मी अविन्या, तुमच्या सोबतच आहे. आज कशाबद्दल बोलूया — प्रकल्प, पेटंट्स की नियम?",
                    "WARM_HELPER",
                )
            if language_code == "hi-IN":
                return (
                    "नमस्ते! मैं अविन्या हूँ, बताइए आज किस बारे में बात करें — नियम, प्रकल्प या कोई और शंका?",
                    "WARM_HELPER",
                )
            return (f"Hey! I'm Avinya, right here with you. Want to talk {topic_en}?", "WARM_HELPER")

        if len(words) <= 5 and thanks_re.match(raw) and "?" not in raw:
            if language_code == "mr-IN":
                return ("काही हरकत नाही! अजून काही विचारायचं आहे का?", "CELEBRATORY")
            if language_code == "hi-IN":
                return ("कोई बात नहीं! क्या मैं आपकी किसी और सवाल में मदद करूँ?", "CELEBRATORY")
            return ("Anytime! Got another question I can help you with?", "CELEBRATORY")

        return None

    @staticmethod
    def _detect_suggested_workspace(question: str, active_workspace_id: str) -> tuple[str | None, str | None]:
        """Suggest a better matching flagship workspace on abstention without exposing any cross-tenant data."""
        q_low = (question or "").lower()
        candidates = [
            ("vihang_club", "Vihang Club (SSGMCE Shegaon)", ("vihang", "tesseract", "avinya division", "dgca", "quadcopter", "f405", "smoke stopper", "digitalsky", "aerovision")),
            ("iit_madras", "IIT Madras (B.Tech 2024)", ("iit madras", "iitm", "319th senate")),
            ("legal_advocate", "Nyaya Saathi — Legal & Advocates Portal", ("ipc ", "bns ", "bnss", "bsa ", "cpc ", "zero fir", "default bail", "plaint")),
            ("ssgmce_shegaon", "SSGMCE Shegaon (SGBAU)", ("ssgmce", "sgbau", "atkt", "mahadbt", "circular #19")),
        ]
        for ws_id, ws_name, markers in candidates:
            if ws_id == active_workspace_id:
                continue
            if any(m in q_low for m in markers):
                return ws_id, ws_name
        return None, None

    def ask_voice(
        self,
        audio_bytes: bytes,
        filename: str = "query.webm",
        language_code: str = "hi-IN",
        workspace_id: str = "ssgmce_shegaon",
        institution: str | None = None,
        expressive_tts: bool = True,
        history: list[dict[str, Any]] | None = None,
        allow_web_search: bool = False,
    ) -> SaathiAnswer:
        """End-to-end Talk-First Loop: Saaras v4 STT -> Isolated Workspace Graph -> Prism -> TTS."""
        chosen_lang = language_code if language_code in SUPPORTED_LANGUAGES else "en-IN"
        # When UI is locked to English (en-IN), let Saaras v4 auto-detect spoken Indic audio (mode="translate")
        # so speaking Marathi/Hindi while UI is English produces a clean English transcript & zero script mixing!
        stt_lang = "unknown" if chosen_lang == "en-IN" else chosen_lang
        stt_mode = "translate" if chosen_lang == "en-IN" else "codemix"
        stt_res = self.stt.transcribe(
            audio_bytes=audio_bytes,
            filename=filename,
            language_code=stt_lang,
            mode=stt_mode,
        )
        question_text = stt_res.transcript
        if chosen_lang == "en-IN" and settings.is_live and _has_indic_script(question_text):
            try:
                question_text = self.translator.translate(
                    question_text,
                    target_language_code="en-IN",
                    source_language_code=_detect_indic_script_lang(question_text),
                )
            except Exception:
                pass
        answer = self.ask_question(
            question=question_text,
            language_code=chosen_lang,
            workspace_id=workspace_id,
            institution=institution,
            include_audio=True,
            expressive_tts=expressive_tts,
            history=history,
            allow_web_search=allow_web_search,
        )
        if "Saaras v4 STT" not in answer.sarvam_products_used:
            answer.sarvam_products_used.insert(0, "Saaras v4 STT")
        return answer

    # -------------------------------------------------------------------------
    # Deterministic grounded helpers when running locally without SARVAM_API_KEY
    # -------------------------------------------------------------------------

    @staticmethod
    def _offline_extract_entities(doc: SourceDocument) -> dict[str, Any]:
        node_id = re.sub(r"[^a-z0-9_]+", "_", doc.title.lower()).strip("_")[:40] or doc.id
        summary = doc.content[:260].strip()
        entity_type = "SENIOR_TIP" if doc.category == "VOICE_HANDOVER" else doc.category
        return {
            "entities": [
                {
                    "id": node_id,
                    "name": doc.title[:48],
                    "type": entity_type,
                    "summary": summary,
                    "clause_ref": doc.title[:36],
                }
            ],
            "relations": [],
        }

    @staticmethod
    def _condense_spoken_reply(text: str, max_chars: int = 400) -> str:
        """Keep spoken_answer explanatory & natural (<= max_chars, 1 fast TTS chunk) while full depth lives in summary/checklist."""
        cleaned = re.sub(r"\s+", " ", (text or "")).strip()
        if len(cleaned) <= max_chars:
            return cleaned
        # Prefer ending cleanly on a sentence boundary within max_chars
        window = cleaned[:max_chars]
        last_sent = max(window.rfind(". "), window.rfind("! "), window.rfind("? "), window.rfind("। "))
        if last_sent >= 70:
            return window[: last_sent + 1].strip()
        # Otherwise cut on last word boundary and close cleanly
        cut = window.rfind(" ", 0, max_chars - 3)
        if cut < 40:
            cut = max_chars - 3
        trimmed = window[:cut].rstrip(" ,;:-")
        if trimmed and trimmed[-1] not in ".!?।":
            trimmed += "."
        return trimmed

    @staticmethod
    def _wrap_offline_native_script(text: str, language_code: str, active_scope: str) -> str:
        """In offline fallback mode (no live Mayura Translate), preserve native Devanagari script ratio."""
        if language_code == "mr-IN":
            prefix = "सत्यापित नोंदीनुसार, या विषयाची मुख्य माहिती अशी आहे: "
            body = (
                text.replace("Vihang Club", "विहंग क्लब")
                .replace("Vihang", "विहंग")
                .replace("AVINYA", "अविन्या")
                .replace("TESSERACT", "टेसेरॅक्ट")
                .replace("Avinya", "अविन्या")
                .replace("Tesseract", "टेसेरॅक्ट")
                .replace("Custom", "कस्टम")
                .replace("Projects", "प्रकल्प")
                .replace("projects", "प्रकल्प")
                .replace("Patents", "पेटंट्स")
                .replace("patents", "पेटंट्स")
                .replace("Patent", "पेटंट")
                .replace("patent", "पेटंट")
                .replace("divisions", "विभाग")
                .replace("Software", "सॉफ्टवेअर")
                .replace("Hardware", "हार्डवेअर")
                .replace("Drone", "ड्रोन")
                .replace("drone", "ड्रोन")
                .replace("AeroVision", "एरोव्हिजन")
                .replace("Flood Analysis", "पूर विश्लेषण")
                .replace("Aerial Insight", "एरियल इनसाईट")
                .replace("Agriculture", "कृषी")
                .replace("published", "प्रकाशित")
                .replace("completed", "पूर्ण")
                .replace("No official record", "अधिकृत नोंद उपलब्ध नाही")
                .replace("UAV", "यूएव्ही")
                .replace("AI", "एआय")
                .replace("SSGMCE Shegaon", "एसएसजीएमसीई शेगाव")
            )
            return AvinyaPipeline._condense_spoken_reply(f"{prefix}{body}", max_chars=258)
        if language_code == "hi-IN":
            prefix = "सत्यापित आधिकारिक नियमों के अनुसार, मुख्य जानकारी यह है: "
            body = (
                text.replace("Section", "धारा")
                .replace("No official record", "कोई आधिकारिक रिकॉर्ड उपलब्ध नहीं है")
                .replace("default bail", "डिफ़ॉल्ट जमानत")
                .replace("days", "दिन")
                .replace("cheating", "धोखाधड़ी")
                .replace("attendance", "उपस्थिति")
                .replace("Attendance", "उपस्थिति")
                .replace("medical", "मेडिकल")
                .replace("Medical", "मेडिकल")
                .replace("condonation", "कंडोनेशन")
                .replace("Condonation", "कंडोनेशन")
                .replace("internship", "इंटर्नशिप")
                .replace("Internship", "इंटर्नशिप")
                .replace("credits", "क्रेडिट")
                .replace("backlogs", "बैकलॉग")
                .replace("working", "कार्य")
                .replace("submit", "जमा करें")
                .replace("certificate", "प्रमाणपत्र")
                .replace("form", "फॉर्म")
            )
            return AvinyaPipeline._condense_spoken_reply(f"{prefix}{body}", max_chars=258)
        return AvinyaPipeline._condense_spoken_reply(text, max_chars=390)

    @staticmethod
    def _grounded_offline_answer(
        question: str,
        retrieved: dict[str, Any],
        authority_label: str = "Registrar / Exam Cell / HOD",
        portal_label: str = "Open Official Portal",
        language_code: str = "en-IN",
        raw_question: str = "",
        active_scope: str = "this workspace",
    ) -> dict[str, Any]:
        nodes = retrieved.get("nodes", [])
        if not nodes:
            if language_code == "mr-IN":
                msg = (
                    f"{active_scope} च्या सत्यापित नोंदींमध्ये या प्रश्नाची अधिकृत माहिती सध्या उपलब्ध नाही. "
                    f"कृपया थेट {authority_label} यांच्याकडे पडताळणी करा."
                )
            elif language_code == "hi-IN":
                msg = (
                    f"{active_scope} के सत्यापित रिकॉर्ड में इस प्रश्न की आधिकारिक जानकारी उपलब्ध नहीं है। "
                    f"कृपया सीधे {authority_label} से पुष्टि करें।"
                )
            else:
                msg = (
                    "No official record or senior handover in this workspace's verified memory covers "
                    f"this question yet. Please confirm directly with {authority_label}."
                )
            return {
                "spoken_answer": msg,
                "expressive_script": f"<confused>{msg}",
                "summary": msg,
                "checklist": [
                    ChecklistItem(step=f"Confirm directly with {authority_label}", citation="ABSTENTION GUARD")
                ],
                "portal_label": portal_label,
            }

        q_low = (raw_question or question).lower()
        combined_nodes_low = " ".join(
            f"{n.get('institution', '')} {n.get('name', '')} {n.get('clause_ref', '')} {n.get('summary', '')}"
            for n in nodes
        ).lower()
        has_ssgmce_atkt_evidence = (
            "circular #19" in combined_nodes_low
            or "regulation §3.1" in combined_nodes_low
            or "sgbau" in combined_nodes_low
        )
        has_negated_backlog = bool(re.search(r"\b(?:no|zero|without|0)\s+backlogs?\b", q_low))
        is_honours_query = bool(re.search(r"\b(?:honours|honors|b\.?tech\s*\(honours\))\b", q_low))

        # Check explicit hard attendance detention edge case (<65%) ONLY when SGBAU §3.1 evidence exists
        pct_match = re.search(r"(\d{1,2})\s*%", q_low)
        if (
            pct_match
            and "attendance" in q_low
            and int(pct_match.group(1)) < 65
            and has_ssgmce_atkt_evidence
        ):
            pct = int(pct_match.group(1))
            ans = (
                f"Under Regulation §3.1, {pct}% attendance is strictly below the 65% medical condonation "
                "floor, so you are NOT ELIGIBLE for condonation and will be detained for the semester."
            )
            return {
                "spoken_answer": ans,
                "expressive_script": f"<sad>{ans}",
                "summary": ans,
                "checklist": [
                    ChecklistItem(step="Below 65% cannot be condoned by HOD", citation="Regulation §3.1"),
                    ChecklistItem(step="Meet Academic Advisor for next-cycle registration", citation="Academic Office"),
                ],
                "portal_label": "Open Academic Office Portal",
            }

        # Check Sem 5 ATKT + Medical Condonation flagship scenario strictly when:
        # (a) SSGMCE/SGBAU Circular #19 evidence is actually retrieved,
        # (b) backlog is NOT negated ("no backlogs"), and
        # (c) user is NOT asking about Honours (e.g. IIT Madras Honours)!
        if (
            has_ssgmce_atkt_evidence
            and not is_honours_query
            and (
                (not has_negated_backlog and any(k in q_low for k in ("backlog", "atkt", "sem 5")))
                or any(k in q_low for k in ("medical", "condonation", "71%", "70%"))
            )
        ):
            ans = (
                "Conditionally eligible under Circular #19 (up to 4 ATKT backlogs, 50% credits). "
                "For 65%–74% attendance, submit your medical cert and HOD form within 7 working days. "
                "Senior tip: Exam Cell Window #2, 11 AM–2 PM."
            )
            if language_code in ("mr-IN", "hi-IN"):
                ans = AvinyaPipeline._wrap_offline_native_script(ans, language_code, active_scope)
            return {
                "spoken_answer": ans,
                "expressive_script": f"<happy>{ans}",
                "summary": (
                    "Eligible under Circular #19 (up to 4 ATKT backlogs), subject to Medical Condonation "
                    "under Regulation §3.1 (65%–74% window, file within 7 working days)."
                ),
                "checklist": [
                    ChecklistItem(step="Medical Cert (Registered Doctor / Civil Surgeon)", citation="Regulation §3.1"),
                    ChecklistItem(step="HOD Condonation Form (within 7 working days)", citation="Circular #19"),
                    ChecklistItem(step="ATKT Carry-Forward Exam Slip (<=4 backlogs)", citation="Ordinance §6.4"),
                    ChecklistItem(
                        step="Tip: Submit at Exam Cell Window #2 (11 AM–2 PM, 2 xerox copies)",
                        citation="Senior Handover #01",
                        is_senior_tip=True,
                    ),
                ],
                "portal_label": "Open Exam Cell Portal / Form",
            }

        # General evidence-based composition strictly from top retrieved PUBLIC nodes
        # Combine up to 3 relevant nodes for a genuinely explanatory answer & on-screen breakdown
        top_summary = nodes[0]["summary"]
        detailed_parts = [f"{nodes[0]['name']}: {top_summary}"]
        for extra_n in nodes[1:3]:
            ex_sum = str(extra_n.get("summary") or "").strip()
            if ex_sum and ex_sum not in detailed_parts[0]:
                detailed_parts.append(f"{extra_n['name']}: {ex_sum}")
        full_explanation = " ".join(detailed_parts)
        if language_code in ("mr-IN", "hi-IN"):
            # In offline mode (no live Mayura Translate), keep spoken to top node so Devanagari ratio stays >= 35%
            spoken_raw = f"{nodes[0]['name']}: {top_summary}"
            spoken = AvinyaPipeline._wrap_offline_native_script(spoken_raw, language_code, active_scope)
            summary_out = AvinyaPipeline._wrap_offline_native_script(full_explanation, language_code, active_scope)
        else:
            spoken = AvinyaPipeline._condense_spoken_reply(full_explanation, max_chars=390)
            summary_out = full_explanation

        checklist = [
            ChecklistItem(
                step=n["summary"][:130],
                citation=n.get("clause_ref") or n["name"],
                is_senior_tip=n.get("type") == "SENIOR_TIP",
            )
            for n in nodes[:4]
        ]
        return {
            "spoken_answer": spoken,
            "expressive_script": spoken,
            "summary": summary_out,
            "checklist": checklist,
            "portal_label": portal_label,
        }
