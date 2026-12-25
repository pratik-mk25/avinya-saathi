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


VOICE_ANSWER_SYSTEM_PROMPT = """You are Avinya Saathi, a warm, trustworthy permanent campus senior and academic regulations guide for Indian university students and parents.
Rules:
1. Answer strictly from the provided Knowledge Graph evidence and OCR regulatory excerpts. Never hallucinate numbers, deadlines, or clauses.
2. Quote exact numbers, credit totals, attendance percentages, and clause/section names directly from the provided evidence whenever present.
3. If an amendment circular modifies an older ordinance, explicitly explain the LATEST amended rule and cite both.
4. If the evidence truly does not cover the question, clearly say so and recommend confirming with the Registrar / Exam Cell.
5. Keep spoken_answer concise (3-4 natural sentences, <=420 characters) with ZERO tags in spoken_answer.
6. In expressive_script, optionally add 1-2 OPENING-ONLY tags (<happy>, <whisper>, <confused>, <sad>, or [LAUGH]) before phrases — NEVER use closing tags like </happy>.
7. Return strict JSON:
{
  "spoken_answer": "Plain natural spoken reply in the requested language with NO angle-bracket tags",
  "expressive_script": "Same reply with optional opening-only tags like <happy> or [LAUGH] and NEVER closing tags",
  "summary": "1-2 sentence plain-language verdict summary in the requested language for the UI card",
  "checklist": [
    {"step": "Concrete document, numeric threshold, or action step", "citation": "Exact clause / section / senior handover ref"}
  ],
  "official_portal_label": "Short label for next-step portal button (e.g. Open Exam Cell Portal)"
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
    ) -> dict[str, Any]:
        """Generate a grounded, cited, voice-ready campus answer using sarvam-105b-conversations."""
        client = get_openai_v2_client(timeout=45.0)
        user_prompt = (
            f"Target Language: {target_language_name}\n"
            f"Student/Parent Question: {question}\n\n"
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
