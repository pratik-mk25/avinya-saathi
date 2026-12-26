"""Sarvam Text-to-Speech integration with Indian Academic/Regulatory Speech Normalizer.

Supports Bulbul v4 Flash and Sarvam's latest expressive TTS model (configured via local .env).
Includes a context-aware pre-TTS normalizer that fixes Roman numeral spelling issues
(e.g. 'Sem IV', 'Semester V', 'VII or VIII semester', 'Section III', '§6.4') so TTS speaks
natural ordinals/numbers instead of spelling out letters like 'V-I-I'.
"""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass

from avinya.config import SUPPORTED_LANGUAGES, settings
from .client import SarvamServiceError, get_sarvam_client


PERFORMANCE_TAG_RE = re.compile(r"</?(?:happy|sad|angry|fear|confused|lust|whisper|shout)>|\[[A-Z_]+\]")
CLOSING_TAG_RE = re.compile(r"</(?:happy|sad|angry|fear|confused|lust|whisper|shout)>")
MAX_TTS_CHUNK_CHARS = 480  # Safe margin under 500-char per-request limit (tags included)

ROMAN_TO_INT: dict[str, int] = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
    "XI": 11,
    "XII": 12,
}

ORDINAL_WORDS: dict[int, str] = {
    1: "first",
    2: "second",
    3: "third",
    4: "fourth",
    5: "fifth",
    6: "sixth",
    7: "seventh",
    8: "eighth",
    9: "ninth",
    10: "tenth",
    11: "eleventh",
    12: "twelfth",
}

ROMAN_TOKEN = r"(?:XII|XI|IX|X|VIII|VII|VI|IV|V|III|II|I)"

# Matches: "Semester V", "Sem IV", "Semesters III and IV", "Section II", "Order VII", "Part IV", "Annex III", "Schedule VI"
PREFIXED_ROMAN_RE = re.compile(
    rf"\b(?P<label>Semesters?|Sems?|Sections?|Orders?|Parts?|Annexures?|Annex|Schedules?|Ordinances?|Articles?|Chapters?|Modules?|Units?|Levels?|Years?|Rules?|Clauses?)"
    rf"\s+(?P<r1>{ROMAN_TOKEN})(?:(?P<sep>\s*(?:,|/|and|or|to|-|–)\s*)(?P<r2>{ROMAN_TOKEN}))?\b",
    flags=re.I,
)

# Matches: "VII or VIII semester", "IV semester", "V and VI semesters", "III year"
SUFFIXED_ROMAN_RE = re.compile(
    rf"\b(?P<r1>{ROMAN_TOKEN})(?:(?P<sep>\s*(?:,|/|and|or|to|-|–)\s*)(?P<r2>{ROMAN_TOKEN}))?"
    rf"\s+(?P<label>semesters?|sems?|years?)\b",
    flags=re.I,
)


@dataclass
class TTSResult:
    audio_base64: str
    mime_type: str
    language_code: str
    speaker: str
    expressive_mode: bool
    warnings: list[str]
    normalized_text: str = ""


def strip_performance_tags(text: str) -> str:
    """Remove emotion/sound tags cleanly when synthesizing with standard fast TTS."""
    return re.sub(r"\s+", " ", PERFORMANCE_TAG_RE.sub("", text)).strip()


def sanitize_expressive_script(text: str) -> str:
    """Keep valid opening-only emotion/sound tags and strip invalid XML closing tags."""
    return re.sub(r"\s+", " ", CLOSING_TAG_RE.sub("", text)).strip()


def normalize_for_speech(text: str, language_code: str = "en-IN") -> str:
    """Convert regulatory Roman numerals & symbols into natural spoken form before TTS.

    Prevents TTS models from spelling out Roman numerals letter-by-letter ('I-V', 'V-I-I'):
    - 'Sem IV' / 'Semester V' -> 'Semester fourth' / 'Semester fifth' (English) or 'Semester 4' / 'Semester 5' (Indic)
    - 'VII or VIII semester' -> 'seventh or eighth semester' (English) or '7 or 8 semester' (Indic)
    - 'Section III' / 'Part II' / '§6.4' -> 'Section 3' / 'Part 2' / 'Section 6.4'
    - '≥75%' / '<=4' -> '75 percent or more' / 'up to 4'
    """
    use_english_ordinals = language_code == "en-IN"

    def _fmt_roman(token: str, as_ordinal: bool) -> str:
        num = ROMAN_TO_INT.get(token.upper())
        if num is None:
            return token
        if as_ordinal and use_english_ordinals:
            return ORDINAL_WORDS[num]
        return str(num)

    def _replace_prefixed(match: re.Match[str]) -> str:
        label = match.group("label")
        r1 = match.group("r1")
        sep = match.group("sep") or ""
        r2 = match.group("r2")
        is_sem_or_year = label.lower().startswith(("sem", "year"))
        expanded_label = "Semester" if label.lower() == "sem" else ("Semesters" if label.lower() == "sems" else label)
        v1 = _fmt_roman(r1, as_ordinal=is_sem_or_year)
        if r2:
            v2 = _fmt_roman(r2, as_ordinal=is_sem_or_year)
            return f"{expanded_label} {v1}{sep}{v2}"
        return f"{expanded_label} {v1}"

    def _replace_suffixed(match: re.Match[str]) -> str:
        r1 = match.group("r1")
        sep = match.group("sep") or ""
        r2 = match.group("r2")
        label = match.group("label")
        expanded_label = "semester" if label.lower() == "sem" else ("semesters" if label.lower() == "sems" else label)
        v1 = _fmt_roman(r1, as_ordinal=True)
        if r2:
            v2 = _fmt_roman(r2, as_ordinal=True)
            return f"{v1}{sep}{v2} {expanded_label}"
        return f"{v1} {expanded_label}"

    out = PREFIXED_ROMAN_RE.sub(_replace_prefixed, text)
    out = SUFFIXED_ROMAN_RE.sub(_replace_suffixed, out)

    # Expand legal/regulatory shorthand symbols into speakable phrasing
    out = re.sub(r"§\s*(\d+(?:\.\d+)*)", r"Section \1", out)
    out = re.sub(r"(?:>=|≥)\s*(\d+(?:\.\d+)?)\s*%", r"at least \1 percent", out)
    out = re.sub(r"(?:<=|≤)\s*(\d+(?:\.\d+)?)", r"up to \1", out)
    out = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*[Ll]\b", r"\1 lakh rupees", out)

    # Apply RSI-verified pronunciation lexicon (e.g., BNS, BNSS, CPC, SGBAU, AIS-156)
    try:
        from avinya.rsi import SpeechLexicon

        out = SpeechLexicon().apply(out)
    except Exception:
        pass

    out = re.sub(r"\s+", " ", out).strip()
    return out


def chunk_for_tts(text: str, max_chars: int = MAX_TTS_CHUNK_CHARS) -> list[str]:
    """Split text cleanly on sentence boundaries so every chunk stays within <=500 chars."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    sentences = re.split(r"(?<=[.!?।])\s+", cleaned)
    chunks: list[str] = []
    current = ""
    for sent in sentences:
        if len(sent) > max_chars:
            if current:
                chunks.append(current.strip())
                current = ""
            words = sent.split()
            buf = ""
            for word in words:
                candidate = f"{buf} {word}".strip()
                if len(candidate) <= max_chars:
                    buf = candidate
                else:
                    if buf:
                        chunks.append(buf)
                    buf = word[:max_chars]
            if buf:
                chunks.append(buf)
        elif len(f"{current} {sent}".strip()) <= max_chars:
            current = f"{current} {sent}".strip()
        else:
            if current:
                chunks.append(current.strip())
            current = sent
    if current:
        chunks.append(current.strip())
    return chunks


class BulbulTTSService:
    """Generates natural Indian-language speech using Bulbul v4 Flash or Sarvam's latest TTS model.

    Note: The expressive model ID is supplied exclusively via the SARVAM_EXPRESSIVE_TTS_MODEL
    environment variable and is never hardcoded in public source files.
    """

    def synthesize(
        self,
        text: str,
        language_code: str = "en-IN",
        expressive: bool = False,
        speaker: str | None = None,
        normalize_speech: bool = True,
    ) -> TTSResult:
        if not settings.is_live:
            raise SarvamServiceError(
                "SARVAM_API_KEY is required for live Sarvam Text-to-Speech.",
                status_code=403,
            )

        lang_spec = SUPPORTED_LANGUAGES.get(language_code, SUPPORTED_LANGUAGES["en-IN"])
        chosen_speaker = speaker or lang_spec.tts_speaker

        use_expressive = expressive and settings.uses_expressive_tts
        model_id = settings.expressive_tts_model if use_expressive else settings.tts_model
        prepared_text = sanitize_expressive_script(text) if use_expressive else strip_performance_tags(text)
        if normalize_speech:
            prepared_text = normalize_for_speech(prepared_text, language_code=lang_spec.code)

        chunks = chunk_for_tts(prepared_text)
        if not chunks:
            raise SarvamServiceError("Cannot synthesize empty text.")

        client = get_sarvam_client(timeout=90.0)
        warnings: list[str] = []

        response = client.text_to_speech.convert(
            text=chunks[0],
            language_code=lang_spec.code,
            model=model_id,
            speaker=chosen_speaker,
        )
        audios = getattr(response, "audios", None) or []
        if not audios:
            raise SarvamServiceError("Sarvam TTS returned no audio payload.")

        resp_warnings = getattr(response, "warnings", None)
        if resp_warnings:
            warnings.extend(str(w) for w in resp_warnings)

        base64.b64decode(audios[0])
        return TTSResult(
            audio_base64=audios[0],
            mime_type="audio/wav",
            language_code=lang_spec.code,
            speaker=chosen_speaker,
            expressive_mode=use_expressive,
            warnings=warnings,
            normalized_text=chunks[0],
        )
