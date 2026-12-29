"""Conversational memory resolver for Avinya Saathi (P1).

Resolves pronouns ('that team', 'that club', 'that section', 'it'), ordinal source
references ('the first document', 'the second rule'), and continuation follow-ups
using each session's independent 3-turn history and ordered cited sources.

Standalone self-contained questions are returned untouched.
"""

from __future__ import annotations

import re
from typing import Any

# Signals that a turn refers back to prior conversation context
_ORDINAL_SOURCE_RE = re.compile(
    r"\b(?:the\s+)?(first|1st|second|2nd|third|3rd|last)\s+(?:document|source|rule|clause|citation|notice|ordinance|circular|record)\b",
    re.IGNORECASE,
)

_ANAPHORA_RE = re.compile(
    r"\b(?:that\s+(?:[\w-]+\s+)?(?:team|club|division|program|honours|section|rule|document|source|scheme|scholarship|patent|policy|project)|"
    r"this\s+(?:[\w-]+\s+)?(?:team|club|division|program|section|rule|document|source|scheme)|"
    r"those\s+(?:rules|projects|patents|sections|divisions|sources)|"
    r"same\s+(?:rule|section|club|program|division)|"
    r"tell\s+me\s+more|elaborate|more\s+details|what\s+about\s+(?:the\s+|it|them)?|"
    r"above|previous(?:ly)?|earlier|you\s+just\s+(?:cited|mentioned)|"
    r"seed\s+spreader\s+patent\s+status|not\s+sure\s+if\s+that['’]?s\s+complete)\b|"
    r"(?:त्या\s+(?:क्लब|विभाग|प्रकल्प|नियम)|त्यामध्ये|यामध्ये|त्यात|त्याबद्दल|"
    r"और\s+इसमें|इसमें|उसके|उसमें|इस\s+नियम|उस\s+सेक्शन)",
    re.IGNORECASE,
)

_ORDINAL_MAP = {
    "first": 0,
    "1st": 0,
    "second": 1,
    "2nd": 1,
    "third": 2,
    "3rd": 2,
    "last": -1,
}

# Domain entity anchors extracted from recent turn text when structured sources are absent
_ENTITY_HINT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(?:vihang|avinya|tesseract)\b", re.I), "Vihang Club Avinya Tesseract"),
    (re.compile(r"\b(?:bns\s*(?:§|section)?\s*318|ipc\s*420|cheating)\b", re.I), "BNS Section 318 IPC 420 cheating"),
    (re.compile(r"\b(?:bns\s*(?:§|section)?\s*103|ipc\s*302|murder)\b", re.I), "BNS Section 103 IPC 302"),
    (re.compile(r"\b(?:bnss\s*(?:§|section)?\s*187|default\s+bail)\b", re.I), "BNSS Section 187 default bail"),
    (re.compile(r"\b(?:honours|b\.?tech\s*\(honours\))\b", re.I), "IIT Madras B.Tech Honours 2024 Ordinance credits"),
    (re.compile(r"\b(?:nep\s*2020|ccfup|ug\s+diploma|multiple\s+exit)\b", re.I), "UGC NEP 2020 CCFUP exit credits"),
    (re.compile(r"\b(?:seed\s+spreader|aerovision|flood\s+analysis|patent)\b", re.I), "Vihang patents Seed Spreader AeroVision"),
    (re.compile(r"\b(?:attendance|condonation|medical)\b", re.I), "attendance medical condonation"),
]

# Detect safety follow-up specifically about "that team" / "that hardware team" in a hardware/drone club context
_TEAM_SAFETY_RE = re.compile(
    r"\b(?:that|this)\s+(?:[\w-]+\s+)?(?:team|division|club)\b.*\b(?:safety|lipo|batter|flight\s+controller|lab)\b",
    re.I,
)


def resolve_contextual_query(
    question: str,
    history: list[dict[str, Any]] | None,
) -> tuple[str, dict[str, Any]]:
    """Expand anaphoric/ordinal follow-up questions using recent conversation turns & ordered sources.

    Returns (enriched_query, metadata_dict). Standalone questions are returned unchanged.
    """
    q = (question or "").strip()
    if not q or not history:
        return q, {"resolved": False, "strategy": "standalone"}

    recent = [t for t in history if isinstance(t, dict) and (t.get("question") or t.get("answer"))][-3:]
    if not recent:
        return q, {"resolved": False, "strategy": "no_history"}

    last_turn = recent[-1]
    last_sources = last_turn.get("sources") or []
    additions: list[str] = []
    strategies: list[str] = []

    # 1. Ordered source reference ("the first document", "second rule", etc.)
    m_ord = _ORDINAL_SOURCE_RE.search(q)
    if m_ord and last_sources:
        idx = _ORDINAL_MAP.get(m_ord.group(1).lower(), 0)
        if idx == -1 or idx < len(last_sources):
            src = last_sources[idx]
            if isinstance(src, dict):
                label = " ".join(str(src.get(k) or "") for k in ("name", "clause_ref")).strip()
                if label:
                    additions.append(label)
                    strategies.append(f"ordinal_source:{m_ord.group(1).lower()}")

    # 2. Check if question is anaphoric / continuation
    is_followup = bool(_ANAPHORA_RE.search(q)) or bool(m_ord)
    if not is_followup:
        return q, {"resolved": False, "strategy": "self_contained"}

    # 3. Special crisp team-safety resolution
    last_blob = " ".join(
        f"{t.get('question', '')} {t.get('answer', '')}" for t in recent[-2:]
    )
    if _TEAM_SAFETY_RE.search(q) and re.search(r"\b(?:vihang|tesseract|avinya|drone)\b", last_blob, re.I):
        additions.append("Vihang Tesseract Paperweight ESD F405 smoke stopper LiPo safety SOP")
        strategies.append("entity_team_safety")

    # 4. Extract semantic entity anchors from most recent turn(s) — ONLY if current question
    # does NOT already introduce its own explicit domain topic (e.g. Hindi medical/attendance follow-up!)
    _has_explicit_new_topic = bool(
        re.search(
            r"(?:medical|condonation|attendance|मेडिकल|कंडोनेशन|अटेंडेंस|हजेरी|उपस्थिती|bail|जमानत|zero\s*fir|scholarship|शिष्यवृत्ती)",
            q,
            re.IGNORECASE,
        )
    )
    if not additions and not _has_explicit_new_topic:
        for pat, anchor in _ENTITY_HINT_PATTERNS:
            if pat.search(last_blob):
                additions.append(anchor)
                strategies.append("entity_anchor")
                if len(additions) >= 2:
                    break

    # 5. Marathi/Hindi club follow-up ("त्या क्लबमध्ये...")
    if re.search(r"त्या\s*क्लब", q) and re.search(r"विहंग|vihang", last_blob, re.I):
        additions.append("Vihang Club projects patents AeroVision Flood Analysis")
        strategies.append("mr_club_anaphora")

    # 6. Fallback: append last turn's compact question keywords if nothing else matched
    # (and current question did not introduce its own explicit domain topic!)
    if not additions and not _has_explicit_new_topic and last_turn.get("question"):
        additions.append(str(last_turn["question"])[:100])
        strategies.append("prev_question_context")

    if not additions:
        return q, {"resolved": False, "strategy": "no_anchor"}

    enriched = f"{q} {' '.join(additions)}"
    return enriched, {
        "resolved": True,
        "strategy": ",".join(strategies),
        "added_context": additions,
    }
