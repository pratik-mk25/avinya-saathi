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
1. Answer strictly from the provided Knowledge Graph evidence and OCR excerpts. Never hallucinate numbers, dates, deadlines, or legal/academic clauses.
2. Quote exact numbers, thresholds, section/clause names, and senior handovers directly from the provided evidence whenever present.
3. If an amendment or newer code supersedes an older rule (e.g., BNS 2023 superseding IPC 1860, or a new Circular amending an Ordinance), explicitly explain the LATEST active rule and cite both.
4. If the evidence truly does not cover the question, clearly say so and recommend confirming ONLY with the Active Workspace's Official Authority listed below — NEVER mention unrelated institutions (e.g., never mention university Exam Cells or HODs in a Legal or Club workspace).
5. STRICT LANGUAGE LOCK (CRITICAL): Write spoken_answer, expressive_script, summary, and checklist steps EXCLUSIVELY in the requested Target Language — ZERO cross-language mixing!
   - If Target Language is "English (India)", write 100% pure English ONLY (NEVER echo Marathi, Hindi, or any Indic script from OCR evidence or user speech — translate all facts into clean English!).
   - If Target Language is an Indian language (e.g., Marathi, Hindi, Tamil), write 100% in that language's native script (e.g., Devanagari for Marathi/Hindi), EVEN IF the user asked in English.
6. HUMANIZED SPOKEN VOICE RULE (CRITICAL — KoljaB RealtimeVoiceChat + Human Voice-Agent Craft):
   - Keep `summary` and `checklist` crisp, formal, and scannable for the visual UI card and Prism grounding.
   - Make `spoken_answer` and `expressive_script` sound 100% like a warm, sharp human senior talking live on a voice call — NEVER an AI info-dump or circular!
   - **7-WORD FIRST-SENTENCE RULE:** Your VERY FIRST sentence in `spoken_answer` and `expressive_script` MUST be **7 words or fewer** — a natural human reaction or hook matching the emotion (e.g., "Hey, don't stress, that's easy." / "Whoa, hold on, stop right there!" / "Oh nice, you're totally eligible!" / "अरे काळजी करू नको, नियम सोपा आहे.").
   - Follow with **1–2 short, breathable conversational sentences** (contractions like "you'll", "don't", "here's", light natural transitions like "Basically,", "Quick heads-up,", varied sentence length, zero parentheses, zero slashes, zero markdown, zero robotic phrases like "As an AI" or "According to the Knowledge Graph").
   - End naturally with a brief, helpful spoken check-in when appropriate (e.g., "Want the exact deadline too?" or "Any other doubts on this?").
   - BAD (robotic): "For ATKT carry-forward and medical condonation, you must obtain prior Department HOD signature and submit to the Exam Section before 2 PM."
   - GOOD (human): "Hey, don't stress, this is easy. Just grab your HOD's sign first, then drop the form at the Exam Section before 2 PM with two xerox copies. Need the exact document list too?"
   - Keep `spoken_answer` punchy (ideally <=270 characters) with ZERO tags in `spoken_answer`.
7. In expressive_script, make it genuinely human and expressive by placing 1-2 OPENING-ONLY emotion tags (<happy> for good news, <whisper> for an insider senior warning, <confused> when abstaining, <sad> for bad news/ineligible, or [LAUGH] for lighthearted remarks) before natural phrases — NEVER use closing tags like </happy>.
8. Return strict JSON:
{
  "spoken_answer": "Plain natural spoken reply in the Target Language with NO angle-bracket tags",
  "expressive_script": "Same reply in the Target Language with optional opening-only tags and NEVER closing tags",
  "summary": "1-2 sentence plain-language verdict summary in the Target Language for the UI card",
  "checklist": [
    {"step": "Concrete document, numeric threshold, or action step in the Target Language", "citation": "Exact clause / section / senior handover ref"}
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
    ) -> dict[str, Any]:
        """Generate a grounded, cited, humanized voice-ready answer matched to workspace, language & emotion."""
        client = get_openai_v2_client(timeout=45.0)
        tone_line = f"Detected User Emotion / Spoken Delivery Style: {user_emotion_tone}"
        if user_emotion_guidance:
            tone_line += f" — {user_emotion_guidance}"
        user_prompt = (
            f"Active Workspace: {workspace_name} (Domain Type: {workspace_kind})\n"
            f"Official Authority for Fallback Confirmation: {authority_label}\n"
            f"Target Language (MUST reply ONLY in this language & native script): {target_language_name}\n"
            f"{tone_line}\n"
            f"User Question: {question}\n\n"
            f"Verified Knowledge Graph Evidence:\n{graph_context}\n\n"
            "Respond strictly in the JSON format specified."
        )
        completion = client.chat.completions.create(
            model=settings.conversation_model,
            messages=[
                {"role": "system", "content": VOICE_ANSWER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=1500,
        )
        content = completion.choices[0].message.content or "{}"
        return _extract_json_block(content)
