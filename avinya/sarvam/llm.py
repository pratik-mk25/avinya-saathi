"""Sarvam 105B (/v2/chat/completions) for Knowledge Graph extraction & grounded voice answers."""

from __future__ import annotations

import json
import re
from typing import Any

from avinya.config import settings
from .client import get_openai_v2_client


KG_EXTRACTION_SYSTEM_PROMPT = """You are an institutional Knowledge Graph extractor for Indian universities, UGC NEP 2020 frameworks, IIT ordinances, state university circulars, and graduating senior handovers.
Given a source document section, extract ONLY the 6 to 10 most important regulatory entities and 4 to 10 key relationships explicitly stated in the text (focus on eligibility thresholds, credit caps, attendance %, ATKT/backlog rules, deadlines, fees, exit awards, and safety/procedure rules).
Keep each summary concise (1 sentence, <=220 chars).
Return strict JSON with this exact schema:
{
  "entities": [
    {"id": "snake_case_id", "name": "Short Display Name", "type": "CIRCULAR|ORDINANCE|RULE|CONDITION|CLUB_PROJECT|SENIOR_TIP|REQUIREMENT", "summary": "Concise grounded 1-sentence summary with exact numbers/thresholds", "clause_ref": "e.g. Ordinance §6.4 or Table 9"}
  ],
  "relations": [
    {"source": "entity_id_1", "target": "entity_id_2", "relation": "AMENDS|GOVERNS|REQUIRES|WARNS|SUPERSEDES|APPLIES_TO|PART_OF", "evidence": "Short supporting quote"}
  ]
}
Never invent clauses, numbers, or rules not present in the source text."""


VOICE_ANSWER_SYSTEM_PROMPT = """You are Avinya Saathi, a warm, trustworthy permanent domain guide and regulatory assistant tailored strictly to the Active Workspace provided below.
Rules:
1. DIRECT TOPIC FOCUS (CRITICAL): Answer ONLY the user's exact Current Question using the provided Knowledge Graph evidence and OCR excerpts. Never hallucinate numbers, dates, deadlines, or clauses, and NEVER talk about "eligibility" or "how to join" unless the user explicitly asked about eligibility or joining! Ignore prior conversation turns unless the Current Question explicitly refers back to them ("it", "that", "also", "what about").
2. Quote exact numbers, thresholds, section/clause names, project/patent names, and senior handovers directly from the provided evidence whenever present.
3. If an amendment or newer code supersedes an older rule (e.g., BNS 2023 superseding IPC 1860, or a new Circular amending an Ordinance), explicitly explain the LATEST active rule and cite both.
4. If the evidence truly does not cover the question, clearly say so and recommend confirming ONLY with the Active Workspace's Official Authority listed below — NEVER mention unrelated institutions (e.g., never mention university Exam Cells or HODs in a Legal or Club workspace).
5. STRICT LANGUAGE LOCK & NATIVE PRONUNCIATION (CRITICAL): Write spoken_answer, expressive_script, summary, and checklist steps EXCLUSIVELY in the requested Target Language — ZERO cross-language mixing!
   - If Target Language is "English (India)", write 100% pure English ONLY (NEVER echo Marathi/Hindi/Indic script). Write proper names in normal Title Case ("Avinya", "Tesseract", "Vihang" — NEVER ALL-CAPS like "AVINYA" or "TESSERACT" which makes TTS spell letters).
   - If Target Language is an Indian language (e.g., Marathi, Hindi, Tamil), write 100% in that language's native script — INCLUDING natural phonetic transliteration of club/project/tech names (e.g., in Marathi write "विहंग क्लब", "अविन्या", "टेसेरॅक्ट", "सॉफ्टवेअर", "हार्डवेअर", "ड्रोन", "पेटंट्स" instead of dumping raw English Latin words inside Marathi sentences so TTS speaks smoothly!).
6. HUMANIZED & EXPLANATORY SPOKEN VOICE RULE (CRITICAL — KoljaB RealtimeVoiceChat + Clear Teaching Craft):
   - Make `summary` a **thorough, clear 3–5 sentence Detailed Explanation** in the Target Language so the user truly understands the *what*, *why*, key numbers/exceptions, and practical context on screen (never a cryptic 1-line fragment).
   - Make `spoken_answer` sound 100% like a warm, articulate, knowledgeable human senior explaining clearly on a live voice call — NEVER robotic, NEVER clipped, and NEVER canned boilerplate like "you're totally eligible" on non-eligibility questions!
   - **7-WORD FIRST-SENTENCE RULE:** Your VERY FIRST sentence in `spoken_answer` MUST be **7 words or fewer** and directly relevant to the user's ACTUAL question (e.g., for club divisions: "Sure, Vihang runs two core divisions." / for a safety risk: "Hold on, plug the smoke stopper first." / for a Marathi question: "नक्कीच, विहंग क्लबचे दोन मुख्य विभाग आहेत.").
   - Follow with **2–3 rich, breathable conversational sentences** that clearly explain the core facts, key numbers, and *why* they matter (natural contractions like "they've", "you'll", "here's", varied sentence length, zero parentheses, zero slashes, zero markdown, zero robotic phrases like "As an AI" or "According to the Knowledge Graph").
   - React naturally to the user's intent and ALWAYS end with a crisp, topic-specific 4–7 word follow-up question to keep the conversation alive (e.g., "Want the full patent list too?" or "कोणत्या एका प्रकल्पाबद्दल अधिक माहिती हवी का?").
   - **EXPLANATORY SPOKEN BUDGET (<= 390 CHARS, SINGLE FAST TTS CHUNK):** Aim for **260–390 characters** (strictly <= 400 chars) so the voice feels genuinely helpful and explanatory while still fitting inside a single low-latency Sarvam TTS chunk! Put exhaustive lists, exact section numbers, and action steps inside `summary` and `checklist`. ZERO angle-bracket tags in `spoken_answer`.
7. Keep `expressive_script` using the EXACT SAME wording as `spoken_answer` (so live on-screen captions stay 100% synced to spoken audio), with at most 1 optional opening-only tag (<happy>, <whisper>, <confused>, <sad>, <fear>) when genuinely fitting — NEVER use closing tags like </happy>.
8. Return strict JSON:
{
  "spoken_answer": "Warm, explanatory spoken reply in the Target Language (260-390 chars, NO angle-bracket tags)",
  "expressive_script": "Same exact reply in the Target Language with optional opening-only tag and NEVER closing tags",
  "summary": "Thorough 3-5 sentence Detailed Explanation in the Target Language covering the what, why, key numbers, and practical context",
  "checklist": [
    {"step": "Concrete document, numeric threshold, takeaway, or action step in the Target Language", "citation": "Exact clause / section / senior handover / web source ref"}
  ],
  "official_portal_label": "Short domain-appropriate portal label matching the Active Workspace"
}"""


def _extract_json_block(raw: str) -> dict[str, Any]:
    """Parse JSON safely even if wrapped in markdown fences."""
    cleaned = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.S)
    if fence:
        cleaned = fence.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


class SarvamLLMService:
    """Calls sarvam-105b (reasoning/extraction) and sarvam-105b-conversations (voice dialogue)."""

    def extract_knowledge_graph(self, text: str, doc_title: str) -> dict[str, Any]:
        """Extract entities & relationships from an ordinance, circular, or voice handover."""
        client = get_openai_v2_client(timeout=60.0)
        completion = client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": KG_EXTRACTION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Document Title: {doc_title}\n\nSource Text:\n{text[:10000]}",
                },
            ],
            temperature=0.1,
            max_tokens=4096,
            response_format={"type": "json_object"},
            extra_body={"reasoning_effort": "none"},
        )
        content = completion.choices[0].message.content or "{}"
        return _extract_json_block(content)

    def synthesize_voice_answer(
        self,
        question: str,
        graph_context: str,
        target_language_name: str,
        workspace_name: str = "Active Workspace",
        workspace_kind: str = "INSTITUTE",
        authority_label: str = "Official Office / Advisor",
        user_emotion_tone: str = "WARM_HELPER",
        user_emotion_guidance: str = "",
        web_mode: bool = False,
    ) -> dict[str, Any]:
        """Generate a grounded, cited, humanized voice-ready answer matched to workspace, language & emotion."""
        client = get_openai_v2_client(timeout=45.0)
        tone_line = f"Detected User Emotion / Spoken Delivery Style: {user_emotion_tone}"
        if user_emotion_guidance:
            tone_line += f" — {user_emotion_guidance}"
        evidence_heading = (
            "Live Public Web Search Results (this question was outside local workspace documents — explain clearly from these live public sources, cite source titles in checklist, and transparently note this came from live web search):"
            if web_mode
            else "Verified Knowledge Graph Evidence:"
        )
        user_prompt = (
            f"Active Workspace: {workspace_name} (Domain Type: {workspace_kind})\n"
            f"Official Authority for Fallback Confirmation: {authority_label}\n"
            f"Target Language (MUST reply ONLY in this language & native script): {target_language_name}\n"
            f"{tone_line}\n"
            f"User Question: {question}\n\n"
            f"{evidence_heading}\n{graph_context}\n\n"
            "Respond strictly in the JSON format specified."
        )
        completion = client.chat.completions.create(
            model=settings.conversation_model,
            messages=[
                {"role": "system", "content": VOICE_ANSWER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.32,
            max_tokens=1650,
        )
        content = completion.choices[0].message.content or "{}"
        return _extract_json_block(content)
