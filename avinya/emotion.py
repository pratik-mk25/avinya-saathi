"""Phrase-First Emotion, Idiom, Sarcasm & Blended Prosody Engine for Humanized Voice Replies.

Solves real conversational edge cases that naive single-word lexicons get wrong:
1. Idiom & Context Overrides (phrase-first, checked BEFORE single words):
   - "died of laughter" / "dead laughing" / "killed it" -> HUMOUR (<happy> [LAUGH]), NOT <sad>/<fear>!
   - "that drone is sick" / "insane performance" -> CELEBRATORY (<happy>), NOT <sad>!
2. Sarcasm Detection:
   - "great, another error" / "just what i needed" / "thanks for nothing" -> SARCASTIC (<confused>)!
3. Blended Primary + Secondary Emotion Scoring across 495+ multilingual cues (EN/HI/Hinglish/MR).
4. Strictly emits Sarvam-safe opening-only tags (never invalid XML closing tags like </happy>).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from avinya.config import settings
from avinya.sarvam.tts import sanitize_expressive_script


@dataclass(frozen=True)
class EmotionProfile:
    feeling: str                  # HUMOUR | SARCASTIC | URGENT_WARNING | INSIDER_TIP | EMPATHETIC | CELEBRATORY | UNCERTAIN | WARM_HELPER
    opening_tag: str              # Opening-only Sarvam expressive tag (<happy>, <whisper>, <fear>, <sad>, <confused>)
    reason: str
    matched_cues: list[str]
    secondary_feeling: str | None = None
    inline_cue: str = ""          # Optional inline paralinguistic marker e.g. "[LAUGH]"


# Phrase-first Idiom, Humour, Litotes & Sarcasm Override Rules (ALWAYS evaluated BEFORE single-word lexicons!)
_PHRASE_OVERRIDES: list[tuple[str, str, str, str, list[str]]] = [
    (
        "HUMOUR",
        "<happy>",
        "[LAUGH]",
        "Humorous idiom detected (positive figurative meaning overrides literal negative words).",
        [
            "died of laughter", "dying of laughter", "dead laughing", "laughing to death",
            "laughing so hard", "killed me", "killing me", "i'm dead", "im dead",
            "cracked me up", "hilarious", "funny as hell", "good laugh",
            "so funny", "lmao", "rofl", "haha", "hehe", "has has ke",
            "hasun hasun pot dukhla", "hasun hasun", "हंस हंस के",
            "हंसी से लोटपोट", "हसून हसून",
        ],
    ),
    (
        "SARCASTIC",
        "<confused>",
        "",
        "Sarcasm/frustration detected — Avinya recognizes the irony and responds calmly/empathetically (not sarcastically).",
        [
            "great, another", "great another", "just what i needed", "thanks for nothing",
            "love it when", "just love it", "oh great", "oh wonderful", "how wonderful",
            "postponed again", "yeah right", "sure that worked", "totally working",
            "brilliant mistake", "congrats on failing", "what a surprise", "of course it broke",
            "wah kya baat", "bahut badhiya error", "मस्त बंद पड़ा",
        ],
    ),
    (
        "CELEBRATORY",
        "<happy>",
        "",
        "Positive slang, litotes, or Indic celebratory idiom detected (overrides literal negative word).",
        [
            "killed it", "crushed it", "nailed it", "smashed it", "blew my mind",
            "mind blown", "so sick", "is sick", "looks sick", "sounds sick", "that's sick",
            "sick drone", "insanely good", "crazy good", "next level",
            "dead serious about winning", "on fire", "pure fire", "is fire", "straight fire",
            "not bad at all", "wasn't bad at all", "wasnt bad at all", "wasn't bad",
            "maza aa gaya", "mazaa aa gaya", "bahut accha laga", "मज़ा आ गया",
            "beast mode", "jhakaas", "kadak", "zabardast", "बवाल", "कडक", "झकास",
        ],
    ),
]


# Negation-scope patterns that explicitly neutralize literal hazard cues (e.g. "no danger here — LiPo already discharged")
_NEGATED_HAZARD_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bno\s+(?:danger|risk|hazard|fire|threat|emergency)\b", re.IGNORECASE),
    re.compile(r"\bnot\s+(?:dangerous|risky|hazardous|a\s+fire|unsafe)\b", re.IGNORECASE),
    re.compile(r"\b(?:already\s+discharged|safely\s+stored|safe\s+storage)\b", re.IGNORECASE),
]


def _scrub_negated_hazards(blob: str) -> str:
    """Suppress hazard words when explicitly negated or marked safely discharged/stored."""
    if not any(pat.search(blob) for pat in _NEGATED_HAZARD_PATTERNS):
        return blob
    scrubbed = blob
    for pat in _NEGATED_HAZARD_PATTERNS:
        scrubbed = pat.sub(" ", scrubbed)
    # Remove literal hardware noun 'lipo'/'esd'/'fire'/'danger' when speaker explicitly confirmed safe/discharged state
    scrubbed = re.sub(r"\b(?:lipo|danger|fire|hazard|risk|esd)\b", " ", scrubbed, flags=re.IGNORECASE)
    return scrubbed


_CUE_RULES: list[tuple[str, str, str, list[str]]] = [
    (
        "URGENT_WARNING",
        "<fear>",
        "Safety, failure, or legal risk cue detected — speaking carefully and urgently.",
        [
            "danger", "burn", "burned", "fire", "short circuit", "explode", "lipo", "esd",
            "smoke stopper", "reversed xt60", "strictly prohibited", "no-fly", "red zone",
            "illegal", "arrest", "penalty", "rejected", "detained", "debarred", "fraud",
            "urgent", "warning", "never plug", "do not", "must not", "khatra", "सावधान",
        ],
    ),
    (
        "INSIDER_TIP",
        "<whisper>",
        "Senior handover / insider practical tip detected — speaking softly like a mentor.",
        [
            "senior tip", "senior handover", "pro tip", "insider", "window #2", "window 2",
            "shortcut", "trick", "secret", "hack", "remember to", "before submitting",
            "chambers handover", "before ti", "binder", "xerox", "buddy", "सीनियर",
        ],
    ),
    (
        "CELEBRATORY",
        "<happy>",
        "Positive outcome, award, or eligibility cue detected — speaking warmly and brightly.",
        [
            "eligible", "approved", "congratulations", "congrats", "good news", "great news",
            "won", "win", "1st prize", "first prize", "patent", "published", "placed", "exempt",
            "scholarship", "honours", "award", "welcome", "happy", "thanks", "thank you",
            "bhari aahe", "भारी आहे", "बधाई", "शुभकामना",
        ],
    ),
    (
        "EMPATHETIC",
        "<sad>",
        "Stressful, unfavorable, or difficult situation detected — speaking gently and calmly.",
        [
            "not eligible", "ineligible", "failed", "backlog", "hospital", "medical",
            "missed deadline", "expired", "stuck", "worried", "scared", "lost", "accident",
            "sorry", "unfortunately", "tension", "problem", "died", "passed away",
            "kaam tamam ho gaya", "samajh nahi aaya", "vaat lagli", "tough break", "jalyamule",
            "वाट लागली", "काम तमाम", "नहीं मिला", "चिंता",
        ],
    ),
    (
        "UNCERTAIN",
        "<confused>",
        "Missing or unverified rule detected — speaking transparently without guessing.",
        [
            "cannot verify", "not covered", "no mention", "not found", "unsure",
            "confirm directly", "please check", "no official", "मंगल ग्रह",
        ],
    ),
]


def _load_cue_rules() -> list[tuple[str, str, str, list[str]]]:
    """Merge built-in _CUE_RULES with storage/emotion_lexicon.json (deduplicated, order preserved)."""
    lex_path = Path(settings.storage_dir) / "emotion_lexicon.json"
    if not lex_path.exists():
        return list(_CUE_RULES)
    try:
        raw = json.loads(lex_path.read_text(encoding="utf-8"))
    except Exception:
        return list(_CUE_RULES)

    merged: list[tuple[str, str, str, list[str]]] = []
    for feeling, tag, reason, base_cues in _CUE_RULES:
        ext = raw.get(feeling, {}).get("cues", []) if isinstance(raw.get(feeling), dict) else []
        seen: set[str] = set()
        combined: list[str] = []
        for c in [*base_cues, *ext]:
            norm = str(c).strip().lower()
            if norm and norm not in seen:
                seen.add(norm)
                combined.append(norm)
        merged.append((feeling, tag, reason, combined))
    return merged


_ACTIVE_RULES = _load_cue_rules()


def get_lexicon_stats() -> dict[str, int]:
    """Return active cue counts per feeling + phrase overrides total."""
    stats = {feeling: len(cues) for feeling, _, _, cues in _ACTIVE_RULES}
    stats["PHRASE_OVERRIDES"] = sum(len(phrases) for _, _, _, _, phrases in _PHRASE_OVERRIDES)
    stats["TOTAL_ACTIVE"] = sum(stats.values())
    return stats


def detect_conversation_emotion(
    user_text: str,
    answer_text: str = "",
    verdict: str = "",
) -> EmotionProfile:
    """Detect primary + optional secondary conversational feeling with idiom/sarcasm overrides."""
    blob = f"{user_text} {answer_text}".lower()
    v_up = (verdict or "").upper()

    # 1. Phrase-first Idiom, Humour & Sarcasm overrides ALWAYS win over single words
    for feeling, tag, inline_cue, reason, phrases in _PHRASE_OVERRIDES:
        for phr in phrases:
            if phr in blob:
                return EmotionProfile(
                    feeling=feeling,
                    opening_tag=tag,
                    inline_cue=inline_cue,
                    reason=reason,
                    matched_cues=[phr],
                )

    # 2. Explicit Prism verdict boundaries
    if v_up == "NEEDS_OFFICIAL_CHECK":
        return EmotionProfile(
            feeling="UNCERTAIN",
            opening_tag="<confused>",
            reason="Abstention verdict — transparent calm tone.",
            matched_cues=["NEEDS_OFFICIAL_CHECK"],
        )
    if v_up == "NOT_ELIGIBLE":
        return EmotionProfile(
            feeling="EMPATHETIC",
            opening_tag="<sad>",
            reason="Ineligible verdict — gentle empathetic tone.",
            matched_cues=["NOT_ELIGIBLE"],
        )

    # 3. Multi-cue scoring across ALL 5 feelings (with negation-scope hazard scrubbing!)
    scoring_blob = _scrub_negated_hazards(blob)
    matches_by_feeling: list[tuple[int, str, str, str, list[str]]] = []
    for priority_idx, (feeling, tag, reason, cues) in enumerate(_ACTIVE_RULES):
        matched = [c for c in cues if re.search(rf"(?<!\w){re.escape(c)}(?!\w)", scoring_blob)]
        if matched:
            # Slight priority tie-breaker favors safety & insider tips
            matches_by_feeling.append((priority_idx, feeling, tag, reason, matched[:6]))

    if matches_by_feeling:
        # Sort by match count desc, then safety/insider/celebratory priority asc
        matches_by_feeling.sort(key=lambda item: (-len(item[4]), item[0]))
        _, p_feel, p_tag, p_reason, p_cues = matches_by_feeling[0]
        secondary = matches_by_feeling[1][1] if len(matches_by_feeling) > 1 else None
        return EmotionProfile(
            feeling=p_feel,
            opening_tag=p_tag,
            reason=p_reason,
            matched_cues=p_cues[:4],
            secondary_feeling=secondary,
        )

    return EmotionProfile(
        feeling="WARM_HELPER",
        opening_tag="<happy>",
        reason="Default friendly mentor tone.",
        matched_cues=[],
    )


def apply_emotion_prosody(script: str, profile: EmotionProfile) -> str:
    """Apply the detected opening-only Sarvam emotion tag + optional inline paralinguistic cue."""
    cleaned = sanitize_expressive_script(script or "").strip()
    if not cleaned:
        return cleaned
    cleaned = re.sub(r"^(?:<(?:happy|sad|angry|fear|confused|whisper|shout)>\s*)+", "", cleaned).strip()
    prefix = f"{profile.opening_tag}{profile.inline_cue + ' ' if profile.inline_cue else ''}"
    return f"{prefix}{cleaned}"
