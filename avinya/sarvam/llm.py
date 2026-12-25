"""Sarvam 105B (/v2/chat/completions) for Knowledge Graph extraction & grounded voice answers."""

from __future__ import annotations

import json
import re
from typing import Any

from avinya.config import settings
from .client import get_openai_v2_client


KG_EXTRACTION_SYSTEM_PROMPT = """You are an institutional Knowledge Graph extractor for Indian universities, academic ordinances, circulars, and graduating senior handovers.
Given a source document or senior voice handover, extract ONLY facts explicitly stated in the text.
Return strict JSON with this exact schema:
{
  "entities": [
    {"id": "snake_case_id", "name": "Short Display Name", "type": "CIRCULAR|ORDINANCE|RULE|CONDITION|CLUB_PROJECT|SENIOR_TIP|REQUIREMENT", "summary": "Concise grounded summary", "clause_ref": "e.g. Ordinance §6.4 or Circular #19"}
  ],
  "relations": [
    {"source": "entity_id_1", "target": "entity_id_2", "relation": "AMENDS|GOVERNS|REQUIRES|WARNS|SUPERSEDES|APPLIES_TO|PART_OF", "evidence": "Exact short supporting quote"}
  ]
}
Never invent clauses, numbers, or rules not present in the source text."""


VOICE_ANSWER_SYSTEM_PROMPT = """You are Avinya Saathi, a warm, trustworthy permanent campus senior and academic regulations guide for Indian university students and parents.
Rules:
1. Answer strictly from the provided Knowledge Graph evidence and citations. Never hallucinate numbers, deadlines, or clauses.
2. If an amendment circular modifies an older ordinance, explicitly explain the LATEST amended rule and cite both.
3. If the evidence does not cover the question, clearly say you do not have that official circular yet and recommend checking with the Registrar / Exam Cell.
4. Keep the spoken answer concise (3-5 natural sentences) so it sounds clear and human when read aloud.
5. Return strict JSON:
{
  "spoken_answer": "Clear, natural spoken reply in the requested language",
  "expressive_script": "Same reply annotated with at most 2 subtle performance tags like <happy>, <whisper>, <confused> if helpful for expressive delivery",
  "summary": "1-2 sentence plain-language verdict summary for the UI card",
  "checklist": [
    {"step": "Concrete document or action step", "citation": "Exact clause / circular / senior handover ref"}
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
                    "content": f"Document Title: {doc_title}\n\nSource Text:\n{text[:12000]}",
                },
            ],
            temperature=0.1,
            max_tokens=2048,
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
            max_tokens=1200,
        )
        content = completion.choices[0].message.content or "{}"
        return _extract_json_block(content)
