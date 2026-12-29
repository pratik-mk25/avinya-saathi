"""6-Stage Contextual Emotion, Literal-Hazard, Pragmatics & Blended Prosody Engine (EVAL-02).

Priority order (eliminating phrase-hijacking bugs caught by our 75-case independent audit):
1. Contextual Literal Safety / Hazard Detection (e.g. "battery is on fire", "equipment is not safe" -> URGENT_WARNING)
   — checked BEFORE any slang override, while respecting explicit hazard negation ("no danger here — already discharged").
2. Authoritative Prism Verdict Boundaries (NEEDS_OFFICIAL_CHECK -> UNCERTAIN, NOT_ELIGIBLE -> EMPATHETIC).
3. Literal vs. Figurative Disambiguation:
   - Medical/illness context ("roommate is sick with a fever", "I'm feeling sick") -> EMPATHETIC, NEVER slang CELEBRATORY!
   - Positive slang ("PID tune is sick", "frame is pure fire") -> CELEBRATORY only in non-hazard / non-medical context.
   - Sarcasm ("oh wonderful, ... postponed again") -> SARCASTIC only when paired with a negative/complaint signal,
     NEVER hijacking genuine good news ("Oh wonderful, my scholarship was approved!").
4. Negation & Discourse Polarity Flips:
   - "not happy", "not satisfied", "not good", "unhappy" -> EMPATHETIC (overrides literal "happy"/"good").
   - "not bad at all", "wasn't bad" -> CELEBRATORY.
5. Phrase-First Idiom & Humour Overrides ("died of laughter", "hasun hasun pot dukhla", "maza aa gaya").
6. Multi-Cue Blended Primary + Secondary Scoring across 550+ multilingual cues (EN/HI/Hinglish/MR).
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


# Stage 1: Explicit negated-hazard patterns (e.g. "no danger here — LiPo already discharged")
_NEGATED_HAZARD_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bno\s+(?:danger|risk|hazard|fire|threat|emergency)\b", re.IGNORECASE),
    re.compile(r"\bnot\s+(?:dangerous|risky|hazardous|a\s+fire|unsafe)\b", re.IGNORECASE),
    re.compile(r"\b(?:already\s+discharged|safely\s+stored|safe\s+storage)\b", re.IGNORECASE),
]

# Stage 1: Literal physical/equipment safety hazard patterns (ALWAYS beat slang like "on fire")
_LITERAL_UNSAFE_RE = re.compile(
    r"\b(?:not\s+safe|unsafe|do\s+not\s+operate|dangerous\s+to\s+(?:use|operate|touch|plug)|"
    r"short\s+circuit|smoke\s+coming|sparks?\s+from|catching\s+fire|caught\s+fire|is\s+burning|"
    r"thermal\s+runaway|electrocution|gas\s+leak|chemical\s+spill)\b",
    re.IGNORECASE,
)
_HAZARD_SUBJECT_RE = re.compile(
    r"\b(?:battery|batteries|lipo|li-ion|cell|pack|esc|motor|wire|wiring|cable|charger|"
    r"board|pcb|circuit|equipment|machine|lab|building|room|workshop|socket|power\s+supply)\b",
    re.IGNORECASE,
)
_LITERAL_FIRE_EVENT_RE = re.compile(r"\b(?:on\s+fire|fire|smoking|overheating|melting|explod(?:e|ing|ed))\b", re.IGNORECASE)

# Stage 3A: Literal medical/illness context (beats positive slang "is sick"!)
_LITERAL_MEDICAL_RE = re.compile(
    r"\b(?:fever|flu|cold|cough|vomit(?:ing)?|nausea|headache|doctor|clinic|hospital|medicine|"
    r"medical|infection|virus|bedrest|bed\s+rest|unwell|illness|ill|roommate|mother|father|mom|dad|"
    r"sister|brother|parent|i\s+am\s+sick|i['’]m\s+sick|feeling\s+sick|fell\s+sick|got\s+sick|been\s+sick)\b",
    re.IGNORECASE,
)

# Stage 3B: Explicit sarcasm phrases that are unconditionally ironic vs. context-dependent praise
_UNCONDITIONAL_SARCASM: list[str] = [
    "great, another", "great another", "just what i needed", "thanks for nothing",
    "yeah right", "sure that worked", "brilliant mistake", "congrats on failing",
    "of course it broke", "bahut badhiya error", "मस्त बंद पड़ा",
]
_CONTEXTUAL_SARCASM_PRAISE: list[str] = [
    "oh wonderful", "how wonderful", "oh great", "just love it", "love it when",
    "what a surprise", "totally working", "wah kya baat",
]
_NEGATIVE_COMPLAINT_RE = re.compile(
    r"\b(?:crash(?:ed)?|postponed|delayed|again|error|bug|fail(?:ed|ing)?|broken|broke|"
    r"stuck|missing|cancelled|canceled|rejected|down|hang(?:ing)?|frozen|wrong|headache|"
    r"late|lost|nothing|worst|annoying|frustrat(?:ed|ing)|problem|issue|mess)\b",
    re.IGNORECASE,
)

# Stage 4: General negated-positive patterns -> EMPATHETIC (not CELEBRATORY!)
_NEGATED_POSITIVE_RE = re.compile(
    r"\b(?:not\s+(?:happy|glad|pleased|satisfied|excited|confident|good|great|working|eligible|approved|helpful)|"
    r"isn['’]t\s+(?:working|good|great|helpful|fair)|"
    r"wasn['’]t\s+(?:happy|good|helpful|fair)|"
    r"unhappy|dissatisfied|disappointed|not\s+at\s+all\s+happy)\b",
    re.IGNORECASE,
)

# Stage 5: Phrase-first Idiom, Humour & Slang Overrides (evaluated AFTER Stages 1-4!)
_HUMOUR_PHRASES: list[str] = [
    "died of laughter", "dying of laughter", "dead laughing", "laughing to death",
    "laughing so hard", "killed me", "killing me", "i'm dead", "im dead",
    "cracked me up", "hilarious", "funny as hell", "good laugh",
    "so funny", "lmao", "rofl", "haha", "hehe", "has has ke",
    "hasun hasun pot dukhla", "hasun hasun", "हंस हंस के",
    "हंसी से लोटपोट", "हसून हसून",
]

_POSITIVE_SLANG_AND_LITOTES: list[str] = [
    "killed it", "crushed it", "nailed it", "smashed it", "blew my mind",
    "mind blown", "insanely good", "crazy good", "next level",
    "dead serious about winning", "pure fire", "is fire", "straight fire",
    "not bad at all", "wasn't bad at all", "wasnt bad at all", "wasn't bad",
    "maza aa gaya", "mazaa aa gaya", "bahut accha laga", "मज़ा आ गया",
    "beast mode", "jhakaas", "kadak", "zabardast", "बवाल", "कडक", "झकास",
]
_SICK_SLANG_PHRASES: list[str] = ["so sick", "is sick", "looks sick", "sounds sick", "that's sick", "sick drone"]
_SICK_SLANG_TECH_CONTEXT_RE = re.compile(
    r"\b(?:drone|quadcopter|frame|tune|pid|flight|build|setup|demo|pitch|track|design|ui|app|code|rails|performance|motor|bot)\b",
    re.IGNORECASE,
)


def _scrub_negated_hazards(blob: str) -> str:
    """Suppress hazard words when explicitly negated or marked safely discharged/stored."""
    if not any(pat.search(blob) for pat in _NEGATED_HAZARD_PATTERNS):
        return blob
    scrubbed = blob
    for pat in _NEGATED_HAZARD_PATTERNS:
        scrubbed = pat.sub(" ", scrubbed)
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
            "urgent", "warning", "never plug", "do not", "must not", "unsafe", "khatra", "सावधान",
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
            "internship offer", "offer letter", "selected", "accepted",
            "bhari aahe", "भारी आहे", "बधाई", "शुभकामना",
        ],
    ),
    (
        "EMPATHETIC",
        "<sad>",
        "Stressful, unfavorable, or difficult situation detected — speaking gently and calmly.",
        [
            "not eligible", "ineligible", "failed", "backlog", "hospital", "hospitalized", "medical", "sick", "fever",
            "missed deadline", "expired", "stuck", "worried", "scared", "lost", "accident",
            "sorry", "unfortunately", "tension", "problem", "died", "passed away",
            "disappointed", "heartbroken", "overwhelmed", "frustrated", "stressed", "upset",
            "tried everything", "nothing works", "detained",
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
            "not sure if", "unsure whether", "is that complete",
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
    stats["PHRASE_OVERRIDES"] = (
        len(_HUMOUR_PHRASES)
        + len(_POSITIVE_SLANG_AND_LITOTES)
        + len(_SICK_SLANG_PHRASES)
        + len(_UNCONDITIONAL_SARCASM)
        + len(_CONTEXTUAL_SARCASM_PRAISE)
    )
    stats["TOTAL_ACTIVE"] = sum(stats.values())
    return stats


def detect_conversation_emotion(
    user_text: str,
    answer_text: str = "",
    verdict: str = "",
) -> EmotionProfile:
    """6-stage contextual emotion detector prioritizing safety, verdicts, literal meaning & negation."""
    user_low = (user_text or "").lower()
    blob = f"{user_text} {answer_text}".lower()
    v_up = (verdict or "").upper()
    has_negated_hazard = any(pat.search(blob) for pat in _NEGATED_HAZARD_PATTERNS)

    # STAGE 1: Contextual Literal Safety / Hazard Detection (beats slang like "battery is on fire"!)
    if not has_negated_hazard:
        m_unsafe = _LITERAL_UNSAFE_RE.search(blob)
        if m_unsafe:
            return EmotionProfile(
                feeling="URGENT_WARNING",
                opening_tag="<fear>",
                reason="Literal safety or equipment hazard detected — prioritizing urgent warning.",
                matched_cues=[m_unsafe.group(0).lower()],
            )
        if _HAZARD_SUBJECT_RE.search(blob) and _LITERAL_FIRE_EVENT_RE.search(blob):
            return EmotionProfile(
                feeling="URGENT_WARNING",
                opening_tag="<fear>",
                reason="Literal physical/hardware fire or overheating event detected (not positive slang).",
                matched_cues=[_HAZARD_SUBJECT_RE.search(blob).group(0).lower(), _LITERAL_FIRE_EVENT_RE.search(blob).group(0).lower()],
            )

    # STAGE 2: Authoritative Prism Verdict Boundaries (preserve empathy when user expresses acute distress!)
    _distress_cue_re = re.compile(
        r"\b(?:worried|heartbroken|scared|terrified|devastated|hospitalized|panicking|depressed|crying)\b",
        re.IGNORECASE,
    )
    if v_up == "NEEDS_OFFICIAL_CHECK":
        if _distress_cue_re.search(user_low):
            return EmotionProfile(
                feeling="EMPATHETIC",
                opening_tag="<sad>",
                reason="Acute user distress detected on unverified/missing rule — responding empathetically.",
                matched_cues=[_distress_cue_re.search(user_low).group(0).lower(), "NEEDS_OFFICIAL_CHECK"],
                secondary_feeling="UNCERTAIN",
            )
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

    # STAGE 3A: Literal Medical / Illness Disambiguation BEFORE "is sick" slang
    if "sick" in blob and _LITERAL_MEDICAL_RE.search(blob):
        return EmotionProfile(
            feeling="EMPATHETIC",
            opening_tag="<sad>",
            reason="Literal illness/medical context detected ('sick' is not positive slang here).",
            matched_cues=["sick", _LITERAL_MEDICAL_RE.search(blob).group(0).lower()],
        )

    # STAGE 3B: Contextual Sarcasm Detection (NEVER misfires on genuine good news like "Oh wonderful, approved!")
    for phr in _UNCONDITIONAL_SARCASM:
        if phr in blob:
            return EmotionProfile(
                feeling="SARCASTIC",
                opening_tag="<confused>",
                reason="Sarcasm/frustration detected — Avinya recognizes the irony and responds calmly/empathetically.",
                matched_cues=[phr],
            )
    for phr in _CONTEXTUAL_SARCASM_PRAISE:
        if phr in blob and _NEGATIVE_COMPLAINT_RE.search(blob):
            return EmotionProfile(
                feeling="SARCASTIC",
                opening_tag="<confused>",
                reason="Contextual ironic praise paired with a complaint — Avinya responds calmly/empathetically.",
                matched_cues=[phr, _NEGATIVE_COMPLAINT_RE.search(blob).group(0).lower()],
            )

    # STAGE 4: General Negated-Positive Polarity Flip ("not happy", "not satisfied", "unhappy")
    m_neg_pos = _NEGATED_POSITIVE_RE.search(user_low) or _NEGATED_POSITIVE_RE.search(blob)
    if m_neg_pos:
        return EmotionProfile(
            feeling="EMPATHETIC",
            opening_tag="<sad>",
            reason="Negated positive sentiment detected — responding with warm empathy instead of celebration.",
            matched_cues=[m_neg_pos.group(0).lower()],
        )

    # STAGE 5: Phrase-First Humour & Verified Figurative Slang / Litotes
    for phr in _HUMOUR_PHRASES:
        if phr in blob:
            return EmotionProfile(
                feeling="HUMOUR",
                opening_tag="<happy>",
                inline_cue="[LAUGH]",
                reason="Humorous idiom detected (positive figurative meaning overrides literal negative words).",
                matched_cues=[phr],
            )

    for phr in _POSITIVE_SLANG_AND_LITOTES:
        if phr in blob:
            return EmotionProfile(
                feeling="CELEBRATORY",
                opening_tag="<happy>",
                reason="Positive slang, litotes, or Indic celebratory idiom detected.",
                matched_cues=[phr],
            )

    for phr in _SICK_SLANG_PHRASES:
        if phr in blob and _SICK_SLANG_TECH_CONTEXT_RE.search(blob):
            return EmotionProfile(
                feeling="CELEBRATORY",
                opening_tag="<happy>",
                reason="Positive technical slang ('sick' in drone/build context) detected.",
                matched_cues=[phr],
            )

    # STAGE 6: Multi-Cue Blended Scoring (with negation-scope hazard scrubbing)
    scoring_blob = _scrub_negated_hazards(blob)
    matches_by_feeling: list[tuple[int, str, str, str, list[str]]] = []
    for priority_idx, (feeling, tag, reason, cues) in enumerate(_ACTIVE_RULES):
        matched = [c for c in cues if re.search(rf"(?<!\w){re.escape(c)}(?!\w)", scoring_blob)]
        if matched:
            matches_by_feeling.append((priority_idx, feeling, tag, reason, matched[:6]))

    if matches_by_feeling:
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
        opening_tag="",
        reason="Default calm, natural mentor tone.",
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
